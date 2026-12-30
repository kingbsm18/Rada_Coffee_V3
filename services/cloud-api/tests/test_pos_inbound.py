"""POS webhook and polling ingestion against real PostgreSQL 16."""

import asyncio
import copy
import hashlib
import hmac
import json
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from conftest import TEST_URL
from pydantic import SecretStr
from sqlalchemy import text

from rada_cloud.config import Settings
from rada_cloud.db.session import tenant_session
from rada_cloud.main import create_app
from rada_cloud.pos_inbound import (
    extract_items,
    poll_once,
    resolve_secret,
    signature_is_valid,
)

needs_db = pytest.mark.skipif(not TEST_URL, reason="RADA_TEST_DATABASE_URL is not configured")
RECORD = json.loads((Path(__file__).parent / "fixtures" / "square_order_format.json").read_text())
PROFILE = {
    "fields": {
        "ticket_id": "id",
        "created_at": "created_at",
        "updated_at": "updated_at",
        "status": "state",
        "lines": "line_items",
    },
    "line_fields": {
        "line_id": "uid",
        "product_name": "name",
        "quantity": "quantity",
        "unit_price": "base_price_money.amount",
    },
    "timezone": "UTC",
    "currency_decimals": 2,
    "money_representation": "MINOR",
    "status_mapping": {"COMPLETED": "CLOSED"},
}


def order(number: int) -> dict:
    return copy.deepcopy(RECORD) | {"id": f"order-{number}"}


def sign(secret: str, body: bytes) -> str:
    return "sha256=" + hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def test_signature_and_secret_helpers(monkeypatch) -> None:
    body = b'{"a":1}'
    assert signature_is_valid(sign("s3cret", body), "s3cret", body)
    assert not signature_is_valid(sign("other", body), "s3cret", body)
    assert not signature_is_valid("sha1=abc", "s3cret", body)
    assert not signature_is_valid("", "s3cret", body)
    monkeypatch.setenv("RADA_SECRET_X", "v")
    monkeypatch.setenv("DATABASE_PASSWORD", "must-not-leak")
    assert resolve_secret("env:RADA_SECRET_X") == "v"
    assert resolve_secret("env:DATABASE_PASSWORD") is None
    assert resolve_secret("file:/etc/passwd") is None
    assert resolve_secret(None) is None


def test_extract_items_paths() -> None:
    body = json.dumps({"data": {"orders": [{"id": "1"}, {"id": "2"}]}}).encode()
    assert json.loads(extract_items(body, "data.orders")) == [{"id": "1"}, {"id": "2"}]
    assert json.loads(extract_items(b'{"o": {"id": "1"}}', "o")) == [{"id": "1"}]
    assert extract_items(b"[1]", None) == b"[1]"
    with pytest.raises(Exception, match="No records"):
        extract_items(body, "data.missing")


class World:
    """Two tenants, each with one integration, mapping profile and webhook endpoint."""

    def __init__(self, admin_engine, app_engine, monkeypatch) -> None:
        self.app_engine = app_engine
        self.t = {}
        for key in ("a", "b"):
            tenant, site, integration = uuid4(), uuid4(), uuid4()
            secret = f"secret-{key}-{uuid4().hex}"
            monkeypatch.setenv(f"RADA_SECRET_HOOK_{key.upper()}", secret)
            with admin_engine.begin() as c:
                c.execute(
                    text(
                        "INSERT INTO org.tenant (tenant_id, name, status) VALUES (:t,:n,'ACTIVE')"
                    ),
                    {"t": tenant, "n": key},
                )
                c.execute(
                    text(
                        "INSERT INTO org.establishment (id, tenant_id, name, timezone, status) "
                        "VALUES (:s,:t,:n,'UTC','OPEN')"
                    ),
                    {"s": site, "t": tenant, "n": key},
                )
            with tenant_session(app_engine, tenant) as db:
                db.execute(
                    text(
                        "INSERT INTO source.integration (id, tenant_id, establishment_id, "
                        "provider_code, capabilities) VALUES (:i,:t,:s,'generic','{}')"
                    ),
                    {"i": integration, "t": tenant, "s": site},
                )
                db.execute(
                    text(
                        "INSERT INTO source.mapping_profile (id, tenant_id, integration_id, "
                        "version, profile) VALUES (:id,:t,:i,1,CAST(:p AS jsonb))"
                    ),
                    {"id": uuid4(), "t": tenant, "i": integration, "p": json.dumps(PROFILE)},
                )
                db.execute(
                    text(
                        "INSERT INTO source.webhook_endpoint (id, tenant_id, establishment_id, "
                        "integration_id, secret_ref) VALUES (:id,:t,:s,:i,:r)"
                    ),
                    {
                        "id": uuid4(),
                        "t": tenant,
                        "s": site,
                        "i": integration,
                        "r": f"env:RADA_SECRET_HOOK_{key.upper()}",
                    },
                )
            self.t[key] = {
                "tenant": tenant,
                "site": site,
                "integration": integration,
                "secret": secret,
            }
        self.app = create_app(
            Settings(
                environment="production",
                database_url=SecretStr(app_engine.url.render_as_string(hide_password=False)),
            )
        )

    def post(self, key: str, body: bytes, *, secret=None, ctype="application/json", target=None):
        t = self.t[key]
        path = f"/api/v1/pos/webhooks/{(target or t['integration'])}"

        async def call():
            async with self.app.router.lifespan_context(self.app):
                transport = httpx.ASGITransport(app=self.app)
                async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
                    headers = {
                        "content-type": ctype,
                        "x-rada-signature": sign(secret or t["secret"], body),
                    }
                    return await client.post(path, content=body, headers=headers)

        return asyncio.run(call())

    def count(self, key: str, table: str = "source.pos_ticket") -> int:
        with tenant_session(self.app_engine, self.t[key]["tenant"]) as db:
            return db.scalar(text(f"SELECT count(*) FROM {table}"))


@pytest.fixture
def world(postgres, monkeypatch) -> World:
    admin_engine, app_engine, _ = postgres
    return World(admin_engine, app_engine, monkeypatch)


@needs_db
def test_signed_webhook_lands_and_normalizes_then_replay_is_noop(world: World) -> None:
    body = json.dumps(order(1)).encode()
    first = world.post("a", body)
    assert first.status_code == 200, first.text
    assert first.json()["accepted"] == 1
    assert world.count("a") == 1
    replay = world.post("a", body)
    assert replay.status_code == 200 and replay.json()["duplicate"] == 1
    assert world.count("a") == 1
    assert world.count("a", "source.raw_landing") >= 2  # raw payload is always retained
    assert world.count("b") == 0


@needs_db
def test_bad_signature_unknown_integration_and_cross_tenant_secret_are_identical_401(
    world: World,
) -> None:
    body = json.dumps(order(2)).encode()
    bad = world.post("a", body, secret="wrong")
    unknown = world.post("a", body, target=uuid4())
    cross = world.post("a", body, secret=world.t["b"]["secret"])  # tenant B's secret on A's URL
    for response in (bad, unknown, cross):
        assert response.status_code == 401
        assert response.json()["error"]["code"] == "UNAUTHENTICATED"
    assert world.count("a") == 0 and world.count("b") == 0


@needs_db
def test_webhook_rejects_non_json_content_type_and_keeps_malformed_raw(world: World) -> None:
    body = json.dumps(order(3)).encode()
    assert world.post("a", body, ctype="text/plain").status_code == 415
    malformed = world.post("a", b"{not json")
    assert malformed.status_code == 200 and malformed.json()["rejected"] == 1
    assert world.count("a") == 0
    assert world.count("a", "source.raw_landing") >= 1


@needs_db
def test_webhook_tables_hide_secrets_and_other_tenants(world: World) -> None:
    with world.app_engine.begin() as c:  # runtime role, no tenant context
        assert c.scalar(text("SELECT count(*) FROM source.webhook_endpoint")) == 0
        assert c.scalar(text("SELECT count(*) FROM source.poll_source")) == 0
    with tenant_session(world.app_engine, world.t["b"]["tenant"]) as db:
        rows = db.execute(text("SELECT secret_ref FROM source.webhook_endpoint")).all()
    assert [r.secret_ref for r in rows] == ["env:RADA_SECRET_HOOK_B"]  # a reference, never a secret


class Provider:
    """A tiny paged provider API served through httpx's mock transport."""

    def __init__(self, pages: list[dict]) -> None:
        self.pages, self.requests = pages, []

    def handler(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        if request.headers.get("authorization") != "Bearer poll-token":
            return httpx.Response(401)
        cursor = request.url.params.get("after")
        index = 0 if cursor is None else int(cursor)
        return httpx.Response(200, json=self.pages[index])


@needs_db
def test_poller_follows_cursor_dedupes_and_records_errors(world: World, monkeypatch) -> None:
    monkeypatch.setenv("RADA_SECRET_POLL_A", "poll-token")
    a = world.t["a"]
    with tenant_session(world.app_engine, a["tenant"]) as db:
        db.execute(
            text(
                "INSERT INTO source.poll_source (id, tenant_id, establishment_id, integration_id, "
                "url, auth_secret_ref, items_path, cursor_param, cursor_path, interval_seconds) "
                "VALUES (:id,:t,:s,:i,'http://provider.test/orders','env:RADA_SECRET_POLL_A',"
                "'orders','after','next',15)"
            ),
            {"id": uuid4(), "t": a["tenant"], "s": a["site"], "i": a["integration"]},
        )
    provider = Provider(
        [
            {"orders": [order(10), order(11)], "next": "1"},
            {"orders": [order(12)], "next": None},
        ]
    )
    with httpx.Client(transport=httpx.MockTransport(provider.handler)) as client:
        totals = poll_once(world.app_engine, client, allow_insecure=True)
        assert totals == {"sources": 1, "pages": 2, "errors": 0}
        assert world.count("a") == 3
        assert provider.requests[1].url.params["after"] == "1"
        assert poll_once(world.app_engine, client, allow_insecure=True)["sources"] == 0  # not due
        with tenant_session(world.app_engine, a["tenant"]) as db:
            db.execute(
                text("UPDATE source.poll_source SET last_polled_at = now() - interval '1 hour'")
            )
        poll_once(world.app_engine, client, allow_insecure=True)
        assert world.count("a") == 3  # replayed pages create nothing new
    assert world.count("b") == 0

    monkeypatch.setenv("RADA_SECRET_POLL_A", "revoked-token")  # provider now answers 401
    with tenant_session(world.app_engine, a["tenant"]) as db:
        db.execute(text("UPDATE source.poll_source SET last_polled_at = now() - interval '1 hour'"))
    with httpx.Client(transport=httpx.MockTransport(provider.handler)) as client:
        assert poll_once(world.app_engine, client, allow_insecure=True)["errors"] == 1
    with tenant_session(world.app_engine, a["tenant"]) as db:
        status = db.scalar(text("SELECT last_status FROM source.poll_source"))
    assert status.startswith("ERROR") and "401" in status
    assert world.count("a") == 3


def test_poll_url_guard_blocks_non_https_and_private_addresses() -> None:
    from rada_cloud.pos_inbound import check_poll_url

    for url in ("http://example.com/x", "https://127.0.0.1/x", "https://10.0.0.5/x", "ftp://a/b"):
        with pytest.raises(ValueError):
            check_poll_url(url, allow_insecure=False)
    check_poll_url("http://127.0.0.1/x", allow_insecure=True)
