"""Inbound POS data: signed webhooks and cursor-based polling.

Both paths hand records to the same landing and normalization pipeline as file import, so
there is one source of truth for idempotency, mapping profiles and completeness grading.
Provisional where the spec marks POS details PROPOSED (see the README).
"""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
import json
import os
import socket
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlparse
from uuid import UUID

import httpx
from fastapi import FastAPI, Request
from sqlalchemy import Engine, text
from starlette.concurrency import run_in_threadpool

from rada_cloud.db.session import tenant_session
from rada_cloud.errors import AppError
from rada_cloud.pos import _path, import_file

MAX_WEBHOOK_BYTES = 5 * 1024 * 1024
MAX_POLL_BYTES = 5 * 1024 * 1024
MAX_PAGES_PER_RUN = 20
SECRET_PREFIX = "RADA_SECRET_"
SIGNATURE_HEADER = "x-rada-signature"


def resolve_secret(ref: str | None) -> str | None:
    """Resolve `env:RADA_SECRET_<NAME>`; other environment variables are never readable."""
    kind, _, name = (ref or "").partition(":")
    if kind != "env" or not name.startswith(SECRET_PREFIX):
        return None
    return os.environ.get(name) or None


def signature_is_valid(header: str, secret: str, body: bytes) -> bool:
    scheme, _, supplied = header.partition("=")
    if scheme != "sha256":
        return False
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, supplied.lower())


def extract_items(body: bytes, items_path: str | None) -> bytes:
    """Return the JSON array of records to land; unchanged bytes when no path is configured."""
    if not items_path:
        return body
    try:
        loaded = json.loads(body)
    except ValueError as exc:
        raise AppError("VALIDATION_FAILED", "Body is not valid JSON", 422) from exc
    items = _path(loaded, items_path) if isinstance(loaded, dict) else None
    if isinstance(items, dict):
        items = [items]
    if not isinstance(items, list):
        raise AppError("VALIDATION_FAILED", "No records found at the configured path", 422)
    return json.dumps(items, default=str).encode()


@dataclass(frozen=True)
class WebhookTarget:
    tenant_id: UUID
    establishment_id: UUID
    secret_ref: str
    items_path: str | None


def webhook_target(engine: Engine, integration_id: UUID) -> WebhookTarget | None:
    with engine.connect() as connection:
        row = connection.execute(
            text("SELECT * FROM source.webhook_target(:integration_id)"),
            {"integration_id": integration_id},
        ).first()
    return None if row is None else WebhookTarget(*row)


def land_webhook(
    engine: Engine, target: WebhookTarget, integration_id: UUID, body: bytes
) -> dict[str, Any]:
    data = extract_items(body, target.items_path)
    with tenant_session(engine, target.tenant_id) as db:
        return import_file(
            db,
            tenant_id=target.tenant_id,
            integration_id=integration_id,
            filename="webhook",
            content_type="application/json",
            data=data,
            source="webhook",
        )


def install_pos_inbound_routes(app: FastAPI) -> None:
    @app.post("/api/v1/pos/webhooks/{integration_id}")
    async def receive_pos_webhook(integration_id: UUID, request: Request) -> dict[str, Any]:
        engine: Engine | None = request.app.state.database_engine
        if engine is None:
            raise AppError("TEMPORARY_UNAVAILABLE", "Ingestion is unavailable", 503)
        size, chunks = 0, []
        async for chunk in request.stream():
            size += len(chunk)
            if size > MAX_WEBHOOK_BYTES:
                raise AppError("PAYLOAD_TOO_LARGE", "Request body is too large", 413)
            chunks.append(chunk)
        body = b"".join(chunks)
        target = await run_in_threadpool(webhook_target, engine, integration_id)
        secret = resolve_secret(target.secret_ref) if target else None
        header = request.headers.get(SIGNATURE_HEADER, "")
        # Unknown integration, revoked endpoint, missing secret and bad signature look identical.
        if target is None or secret is None or not signature_is_valid(header, secret, body):
            raise AppError("UNAUTHENTICATED", "Authentication required", 401)
        if request.headers.get("content-type", "").split(";")[0].strip() != "application/json":
            raise AppError("UNSUPPORTED_MEDIA_TYPE", "Only JSON bodies are accepted", 415)
        return await run_in_threadpool(land_webhook, engine, target, integration_id, body)


# ---------------------------------------------------------------- polling


def check_poll_url(url: str, *, allow_insecure: bool) -> None:
    """Operator-configured URLs only; in production require https and public addresses."""
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("poll URL must be http(s)")
    if allow_insecure:
        return
    if parsed.scheme != "https":
        raise ValueError("poll URL must use https")
    for info in socket.getaddrinfo(parsed.hostname, parsed.port or 443, type=socket.SOCK_STREAM):
        address = ipaddress.ip_address(info[4][0])
        if not address.is_global:
            raise ValueError("poll URL resolves to a non-public address")


def _fetch(client: httpx.Client, url: str, params: dict[str, str], token: str | None) -> bytes:
    headers = {"authorization": f"Bearer {token}"} if token else {}
    with client.stream("GET", url, params=params, headers=headers, timeout=15.0) as response:
        if response.status_code != 200:
            raise ValueError(f"HTTP {response.status_code}")
        size, chunks = 0, []
        for chunk in response.iter_bytes():
            size += len(chunk)
            if size > MAX_POLL_BYTES:
                raise ValueError("response too large")
            chunks.append(chunk)
    return b"".join(chunks)


def poll_once(
    engine: Engine, client: httpx.Client, *, allow_insecure: bool = False
) -> dict[str, int]:
    """Poll every enabled source that is due. Returns counters for the run."""
    totals = {"sources": 0, "pages": 0, "errors": 0}
    with engine.connect() as connection:
        sources = connection.execute(
            text("SELECT id, tenant_id FROM source.list_poll_sources()")
        ).all()
    for source_id, tenant_id in sources:
        with tenant_session(engine, tenant_id) as db:
            source = (
                db.execute(
                    text("SELECT * FROM source.poll_source WHERE id = :id"), {"id": source_id}
                )
                .mappings()
                .first()
            )
        if source is None:
            continue
        due = source["last_polled_at"]
        if (
            due is not None
            and (datetime.now(UTC) - due).total_seconds() < source["interval_seconds"]
        ):
            continue
        totals["sources"] += 1
        cursor = source["cursor_value"]
        status = "OK"
        try:
            check_poll_url(source["url"], allow_insecure=allow_insecure)
            token = resolve_secret(source["auth_secret_ref"]) if source["auth_secret_ref"] else None
            if source["auth_secret_ref"] and token is None:
                raise ValueError("poll credential is not available")
            for _ in range(MAX_PAGES_PER_RUN):
                params = (
                    {source["cursor_param"]: cursor} if cursor and source["cursor_param"] else {}
                )
                body = _fetch(client, source["url"], params, token)
                next_cursor = cursor
                if source["cursor_path"]:
                    found = _path(json.loads(body), source["cursor_path"])
                    next_cursor = None if found in (None, "") else str(found)
                data = extract_items(body, source["items_path"])
                with tenant_session(engine, tenant_id) as db:
                    import_file(
                        db,
                        tenant_id=tenant_id,
                        integration_id=source["integration_id"],
                        filename="poll",
                        content_type="application/json",
                        data=data,
                        source="poll",
                    )
                    db.execute(
                        text("UPDATE source.poll_source SET cursor_value = :c WHERE id = :id"),
                        {"c": next_cursor, "id": source_id},
                    )
                totals["pages"] += 1
                if next_cursor is None or next_cursor == cursor:
                    break
                cursor = next_cursor
        except (ValueError, httpx.HTTPError, AppError, OSError) as exc:
            status = f"ERROR: {type(exc).__name__}: {str(exc)[:120]}"
            totals["errors"] += 1
        with tenant_session(engine, tenant_id) as db:
            db.execute(
                text(
                    "UPDATE source.poll_source SET last_polled_at = now(), last_status = :s "
                    "WHERE id = :id"
                ),
                {"s": status, "id": source_id},
            )
    return totals


def run_poller(engine: Engine, *, allow_insecure: bool, loop: bool) -> None:
    with httpx.Client(follow_redirects=False) as client:
        while True:
            poll_once(engine, client, allow_insecure=allow_insecure)
            if not loop:
                return
            time.sleep(5)
