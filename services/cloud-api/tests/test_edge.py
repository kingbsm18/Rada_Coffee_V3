"""Edge device authentication and CV ingestion against real PostgreSQL 16."""

import asyncio
import json
from pathlib import Path
from uuid import uuid4

import httpx
import pytest
from conftest import TEST_URL
from jsonschema import Draft202012Validator
from pydantic import SecretStr, ValidationError
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from rada_cloud.config import Settings
from rada_cloud.db.session import tenant_session
from rada_cloud.devices import provision_box, revoke_box
from rada_cloud.edge import MAX_BATCH_EVENTS, CvEvent
from rada_cloud.main import create_app

CONTRACTS = Path(__file__).resolve().parents[3] / "packages" / "contracts"
VERSION = "rada.cv.events/v1"
needs_db = pytest.mark.skipif(not TEST_URL, reason="RADA_TEST_DATABASE_URL is not configured")


def load(name: str) -> dict:
    return json.loads((CONTRACTS / name).read_text())


def test_contract_fixtures_agree_with_schema_and_model() -> None:
    """The shared JSON Schema and the Cloud model accept and reject the same fixtures."""
    validator = Draft202012Validator(load("schemas/cv-events.v1.schema.json"))
    valid, invalid = load("fixtures/cv-events.valid.json"), load("fixtures/cv-events.invalid.json")
    assert not list(validator.iter_errors(valid))
    CvEvent.model_validate(valid)
    assert list(validator.iter_errors(invalid))
    with pytest.raises(ValidationError):
        CvEvent.model_validate(invalid)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("confidence", True),
        ("confidence", "0.9"),
        ("confidence", 1.01),
        ("quantity", 1.5),
        ("quantity", True),
        ("quantity", 0),
        ("detected_at", "2026-12-17T10:14:05+01:00"),
        ("detected_at", "2026-12-17 10:14:05"),
        ("event_type", "OTHER"),
        ("category", "coffee"),
    ],
)
def test_event_model_rejects_contract_violations(field: str, value: object) -> None:
    event = load("fixtures/cv-events.valid.json") | {field: value}
    with pytest.raises(ValidationError):
        CvEvent.model_validate(event)


class Fixture:
    """Two tenants, each with one provisioned box and camera, plus an ASGI client factory."""

    def __init__(self, admin_engine, app_engine) -> None:
        self.app_engine = app_engine
        self.tenants = {}
        for key in ("a", "b"):
            tenant_id, site_id = uuid4(), uuid4()
            with admin_engine.begin() as connection:
                connection.execute(
                    text(
                        "INSERT INTO org.tenant (tenant_id, name, status) VALUES (:t, :n, 'ACTIVE')"
                    ),
                    {"t": tenant_id, "n": key},
                )
                connection.execute(
                    text(
                        "INSERT INTO org.establishment (id, tenant_id, name, timezone, status) "
                        "VALUES (:s, :t, :n, 'Africa/Casablanca', 'OPEN')"
                    ),
                    {"s": site_id, "t": tenant_id, "n": key},
                )
            with tenant_session(app_engine, tenant_id) as db:
                result = provision_box(db, tenant_id, site_id, ["counter", "bar"])
            self.tenants[key] = {"tenant": tenant_id, "site": site_id, **result}
        self.app = create_app(
            Settings(
                environment="production",
                database_url=SecretStr(app_engine.url.render_as_string(hide_password=False)),
            )
        )

    def event(self, key: str, **overrides) -> dict:
        t = self.tenants[key]
        base = {
            "schema_version": VERSION,
            "event_id": str(uuid4()),
            "event_type": "HANDOVER_DETECTED",
            "tenant_id": str(t["tenant"]),
            "establishment_id": str(t["site"]),
            "box_id": t["box_id"],
            "camera_id": t["cameras"]["counter"],
            "cv_class": "espresso",
            "confidence": 0.92,
            "quantity": 1,
            "detected_at": "2026-12-17T10:14:05.221Z",
            "model_version": "model-1",
        }
        return base | overrides

    def post(self, key: str, body, token: str | None = None, raw: bytes | None = None):
        async def call():
            async with self.app.router.lifespan_context(self.app):
                transport = httpx.ASGITransport(app=self.app)
                async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
                    headers = {
                        "authorization": f"Bearer {token or self.tenants[key]['device_token']}"
                    }
                    return await client.post(
                        "/api/edge/v1/events",
                        content=raw if raw is not None else json.dumps(body),
                        headers=headers | {"content-type": "application/json"},
                    )

        return asyncio.run(call())

    def count(self, table: str, key: str) -> int:
        with tenant_session(self.app_engine, self.tenants[key]["tenant"]) as db:
            return db.scalar(text(f"SELECT count(*) FROM {table}"))


@pytest.fixture
def fx(postgres) -> Fixture:
    admin_engine, app_engine, _ = postgres
    return Fixture(admin_engine, app_engine)


@needs_db
def test_valid_batch_is_accepted_and_durable(fx: Fixture) -> None:
    event = fx.event("a")
    response = fx.post("a", {"batch_id": str(uuid4()), "events": [event]})
    assert response.status_code == 200
    assert response.json()["results"] == [
        {"index": 0, "event_id": event["event_id"], "outcome": "accepted"}
    ]
    assert fx.count("source.cv_observation", "a") == 1
    assert fx.count("ops.sync_delivery", "a") == 1
    assert fx.count("source.cv_observation", "b") == 0


@needs_db
def test_replay_is_duplicate_and_creates_nothing(fx: Fixture) -> None:
    event = fx.event("a")
    assert fx.post("a", {"events": [event]}).json()["results"][0]["outcome"] == "accepted"
    again = fx.post("a", {"events": [event, event]}).json()["results"]
    assert [r["outcome"] for r in again] == ["duplicate", "duplicate"]
    assert fx.count("source.cv_observation", "a") == 1
    assert fx.count("ops.sync_delivery", "a") == 3  # receipt history keeps every delivery


@needs_db
def test_partial_batch_commits_valid_events_and_reasons_rejections(fx: Fixture) -> None:
    good = fx.event("a")
    other_tenant = fx.event("a", tenant_id=str(fx.tenants["b"]["tenant"]))
    wrong_box = fx.event("a", box_id=str(uuid4()))
    foreign_camera = fx.event("a", camera_id=fx.tenants["b"]["cameras"]["counter"])
    unknown_camera = fx.event("a", camera_id=str(uuid4()))
    bad_schema = fx.event("a", confidence=1.5)
    bad_version = fx.event("a", schema_version="rada.cv.events/v9")
    events = [
        good,
        other_tenant,
        wrong_box,
        foreign_camera,
        unknown_camera,
        bad_schema,
        bad_version,
    ]
    results = fx.post("a", {"events": events + ["not-an-object"]}).json()["results"]
    assert [r["outcome"] for r in results] == ["accepted"] + ["rejected"] * 7
    assert [r.get("reason") for r in results[1:]] == [
        "IDENTITY_MISMATCH",
        "IDENTITY_MISMATCH",
        "UNKNOWN_CAMERA",
        "UNKNOWN_CAMERA",
        "SCHEMA_INVALID",
        "UNSUPPORTED_SCHEMA_VERSION",
        "SCHEMA_INVALID",
    ]
    assert results[-1]["event_id"] is None
    assert fx.count("source.cv_observation", "a") == 1
    assert fx.count("source.cv_observation", "b") == 0


@needs_db
@pytest.mark.parametrize("token", [None, "", "wrong", "rdc_" + "x" * 43])
def test_missing_or_unknown_device_token_is_401(fx: Fixture, token) -> None:
    async def call():
        async with fx.app.router.lifespan_context(fx.app):
            transport = httpx.ASGITransport(app=fx.app)
            async with httpx.AsyncClient(transport=transport, base_url="http://t") as client:
                headers = {} if token is None else {"authorization": f"Bearer {token}"}
                return await client.post(
                    "/api/edge/v1/events", json={"events": []}, headers=headers
                )

    response = asyncio.run(call())
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHENTICATED"


@needs_db
def test_revoked_box_credentials_stop_working(fx: Fixture) -> None:
    assert fx.post("a", {"events": [fx.event("a")]}).status_code == 200
    a = fx.tenants["a"]
    with tenant_session(fx.app_engine, a["tenant"]) as db:
        assert revoke_box(db, a["tenant"], __import__("uuid").UUID(a["box_id"]))
    assert fx.post("a", {"events": [fx.event("a")]}).status_code == 401
    assert fx.post("b", {"events": [fx.event("b")]}).status_code == 200


@needs_db
def test_body_limits_and_bad_envelopes(fx: Fixture) -> None:
    too_many = {"events": [fx.event("a") for _ in range(MAX_BATCH_EVENTS + 1)]}
    assert fx.post("a", too_many).status_code == 413
    assert fx.post("a", None, raw=b"x" * (1024 * 1024 + 1)).status_code == 413
    for raw in (
        b"not json",
        b"[]",
        b'{"events": []}',
        b'{"events": "x"}',
        b'{"batch_id": "x", "events": [{}]}',
    ):
        response = fx.post("a", None, raw=raw)
        assert response.status_code == 422, raw
        assert response.json()["error"]["code"] == "VALIDATION_FAILED"
    assert fx.count("source.cv_observation", "a") == 0


@needs_db
def test_rls_and_credential_lookup_cannot_leak_across_tenants(fx: Fixture) -> None:
    fx.post("a", {"events": [fx.event("a")]})
    with fx.app_engine.begin() as connection:
        for table in ("device.credential", "device.edge_box", "source.cv_observation"):
            assert connection.scalar(text(f"SELECT count(*) FROM {table}")) == 0
        # The lookup function answers only for an exact digest and exposes no secret material.
        assert (
            connection.execute(text("SELECT * FROM device.authenticate_credential('%')")).first()
            is None
        )
    with tenant_session(fx.app_engine, fx.tenants["b"]["tenant"]) as db:
        assert db.scalar(text("SELECT count(*) FROM source.cv_observation")) == 0
        with pytest.raises(DBAPIError):  # event of tenant A cannot be written under tenant B
            a = fx.tenants["a"]
            db.execute(
                text(
                    "INSERT INTO source.cv_observation (id, tenant_id, establishment_id, box_id, "
                    "camera_id, schema_version, event_id, event_type, cv_class, confidence, "
                    "quantity, detected_at, model_version) VALUES (:i, :t, :s, :b, :c, 'v', :e, "
                    "'HANDOVER_DETECTED', 'x', 0.5, 1, now(), 'm')"
                ),
                {
                    "i": uuid4(),
                    "t": a["tenant"],
                    "s": a["site"],
                    "b": a["box_id"],
                    "c": a["cameras"]["counter"],
                    "e": uuid4(),
                },
            )


@needs_db
def test_camera_must_belong_to_the_box_in_the_database_too(fx: Fixture) -> None:
    a, b = fx.tenants["a"], fx.tenants["b"]
    with tenant_session(fx.app_engine, a["tenant"]) as db:
        db.execute(text("SAVEPOINT s"))
        with pytest.raises(DBAPIError):
            db.execute(
                text(
                    "INSERT INTO source.cv_observation (id, tenant_id, establishment_id, box_id, "
                    "camera_id, schema_version, event_id, event_type, cv_class, confidence, "
                    "quantity, detected_at, model_version) VALUES (:i, :t, :s, :b, :c, 'v', :e, "
                    "'HANDOVER_DETECTED', 'x', 0.5, 1, now(), 'm')"
                ),
                {
                    "i": uuid4(),
                    "t": a["tenant"],
                    "s": a["site"],
                    "b": a["box_id"],
                    "c": b["cameras"]["counter"],
                    "e": uuid4(),
                },
            )
