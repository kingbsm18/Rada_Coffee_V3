"""Edge device authentication and CV event ingestion (TD12 /api/edge/v1/events).

Everything here is provisional where the spec marks it PROPOSED: the bearer-token mechanism,
the batch envelope, rejection reason codes and the batch limits are documented in the README.
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, Request
from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator
from sqlalchemy import Engine, text
from starlette.concurrency import run_in_threadpool

from rada_cloud.db.session import tenant_session
from rada_cloud.errors import AppError

SUPPORTED_SCHEMA_VERSION = "rada.cv.events/v1"  # exact value PROPOSED (spec §8.3)
MAX_BODY_BYTES = 1024 * 1024  # PROPOSED (P27/TD30)
MAX_BATCH_EVENTS = 500  # PROPOSED (P27/TD30)
_UTC_TIME = re.compile(
    r"^\d{4}-\d{2}-\d{2}T(?:[01]\d|2[0-3]):[0-5]\d:[0-5]\d(?:\.\d+)?(?:Z|\+00:00)$"
)


def digest_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class DevicePrincipal:
    credential_id: UUID
    tenant_id: UUID
    establishment_id: UUID
    box_id: UUID


class CvEvent(BaseModel):
    """TD17 event fields exactly; no extra fields, category or received_at."""

    model_config = ConfigDict(extra="forbid")

    schema_version: str = Field(min_length=1)
    event_id: UUID
    event_type: Literal["HANDOVER_DETECTED"]
    tenant_id: UUID
    establishment_id: UUID
    box_id: UUID
    camera_id: UUID
    cv_class: str = Field(min_length=1)
    confidence: float = Field(ge=0, le=1)
    quantity: int = Field(ge=1)
    detected_at: datetime
    model_version: str = Field(min_length=1)
    evidence: str | None = None

    @field_validator("confidence", mode="before")
    @classmethod
    def _number_only(cls, value: Any) -> Any:
        if isinstance(value, bool) or not isinstance(value, int | float):
            raise ValueError("confidence must be a JSON number")
        return float(value)

    @field_validator("quantity", mode="before")
    @classmethod
    def _integer_only(cls, value: Any) -> Any:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValueError("quantity must be a JSON integer")
        return value

    @field_validator("detected_at", mode="before")
    @classmethod
    def _utc_timestamp(cls, value: Any) -> Any:
        if not isinstance(value, str) or not _UTC_TIME.fullmatch(value):
            raise ValueError("detected_at must be an ISO 8601 UTC timestamp")
        return value


def device_principal(request: Request) -> DevicePrincipal:
    """Authenticate the device from its bearer token; failures are always the same 401."""
    scheme, _, token = request.headers.get("authorization", "").partition(" ")
    if scheme.lower() != "bearer" or not 20 <= len(token) <= 200:
        raise AppError("UNAUTHENTICATED", "Authentication required", 401)
    engine: Engine | None = request.app.state.database_engine
    if engine is None:
        raise AppError("TEMPORARY_UNAVAILABLE", "Ingestion is unavailable", 503)
    with engine.connect() as connection:
        row = connection.execute(
            text(
                "SELECT credential_id, tenant_id, establishment_id, box_id "
                "FROM device.authenticate_credential(:secret_ref)"
            ),
            {"secret_ref": digest_token(token)},
        ).first()
    if row is None:
        raise AppError("UNAUTHENTICATED", "Authentication required", 401)
    return DevicePrincipal(row.credential_id, row.tenant_id, row.establishment_id, row.box_id)


def _reject(index: int, event_id: UUID | None, reason: str) -> dict[str, Any]:
    return {
        "index": index,
        "event_id": str(event_id) if event_id else None,
        "outcome": "rejected",
        "reason": reason,
    }


def _event_id(raw: Any) -> UUID | None:
    if not isinstance(raw, dict):
        return None
    try:
        return UUID(str(raw.get("event_id")))
    except (ValueError, TypeError):
        return None


def parse_envelope(body: bytes) -> tuple[UUID | None, list[Any]]:
    try:
        envelope = json.loads(body)
    except (ValueError, UnicodeDecodeError):
        envelope = None
    invalid = AppError(
        "VALIDATION_FAILED",
        "Request body is invalid",
        422,
        [{"field": "body", "code": "invalid_envelope"}],
    )
    if not isinstance(envelope, dict) or not isinstance(envelope.get("events"), list):
        raise invalid
    batch_id: UUID | None = None
    if envelope.get("batch_id") is not None:
        try:
            batch_id = UUID(str(envelope["batch_id"]))
        except ValueError:
            raise invalid from None
    if not envelope["events"]:
        raise invalid
    if len(envelope["events"]) > MAX_BATCH_EVENTS:
        raise AppError("BATCH_TOO_LARGE", "Batch contains too many events", 413)
    return batch_id, envelope["events"]


def ingest_batch(
    engine: Engine, principal: DevicePrincipal, batch_id: UUID | None, events: list[Any]
) -> dict[str, Any]:
    """Validate, persist and receipt a batch. Returns only after the commit."""
    results: list[dict[str, Any]] = []
    with tenant_session(engine, principal.tenant_id) as db:
        cameras = set(
            db.scalars(
                text("SELECT id FROM device.camera WHERE box_id = :box_id"),
                {"box_id": principal.box_id},
            )
        )
        receipts: list[dict[str, Any]] = []
        for index, raw in enumerate(events):
            event_id = _event_id(raw)
            reason = None
            event: CvEvent | None = None
            if isinstance(raw, dict) and raw.get("schema_version") != SUPPORTED_SCHEMA_VERSION:
                reason = "UNSUPPORTED_SCHEMA_VERSION"
            else:
                try:
                    event = CvEvent.model_validate(raw)
                except ValidationError:
                    reason = "SCHEMA_INVALID"
            if event is not None:
                if (
                    event.tenant_id != principal.tenant_id
                    or event.establishment_id != principal.establishment_id
                    or event.box_id != principal.box_id
                ):
                    reason = "IDENTITY_MISMATCH"
                elif event.camera_id not in cameras:
                    reason = "UNKNOWN_CAMERA"
            if reason is not None or event is None:
                outcome = "rejected"
                results.append(_reject(index, event_id, reason or "SCHEMA_INVALID"))
            else:
                inserted = db.execute(
                    text(
                        "INSERT INTO source.cv_observation (id, tenant_id, establishment_id, "
                        "box_id, camera_id, schema_version, event_id, event_type, cv_class, "
                        "confidence, quantity, detected_at, model_version, evidence) VALUES "
                        "(:id, :tenant_id, :establishment_id, :box_id, :camera_id, "
                        ":schema_version, :event_id, :event_type, :cv_class, :confidence, "
                        ":quantity, :detected_at, :model_version, :evidence) "
                        "ON CONFLICT (tenant_id, box_id, event_id) DO NOTHING RETURNING id"
                    ),
                    {"id": uuid4(), **event.model_dump()},
                ).first()
                outcome = "accepted" if inserted is not None else "duplicate"
                results.append(
                    {"index": index, "event_id": str(event.event_id), "outcome": outcome}
                )
            if event_id is not None:
                receipts.append(
                    {
                        "id": uuid4(),
                        "tenant_id": principal.tenant_id,
                        "establishment_id": principal.establishment_id,
                        "box_id": principal.box_id,
                        "event_id": event_id,
                        "batch_id": batch_id,
                        "disposition": outcome,
                    }
                )
        if receipts:
            db.execute(
                text(
                    "INSERT INTO ops.sync_delivery (id, tenant_id, establishment_id, box_id, "
                    "event_id, batch_id, disposition) VALUES (:id, :tenant_id, "
                    ":establishment_id, :box_id, :event_id, :batch_id, :disposition)"
                ),
                receipts,
            )
    return {"batch_id": str(batch_id) if batch_id else None, "results": results}


def install_edge_routes(app: FastAPI) -> None:
    authenticated_device = Depends(device_principal)

    @app.post("/api/edge/v1/events")
    async def upload_events(
        request: Request, principal: DevicePrincipal = authenticated_device
    ) -> dict[str, Any]:
        chunks: list[bytes] = []
        size = 0
        async for chunk in request.stream():
            size += len(chunk)
            if size > MAX_BODY_BYTES:
                raise AppError("PAYLOAD_TOO_LARGE", "Request body is too large", 413)
            chunks.append(chunk)
        batch_id, events = parse_envelope(b"".join(chunks))
        engine: Engine = request.app.state.database_engine
        return await run_in_threadpool(ingest_batch, engine, principal, batch_id, events)
