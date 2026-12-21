"""Tests for the Cloud API foundation."""

import asyncio
import io
import json
import logging
import re
from typing import Annotated

import httpx
import pytest
from fastapi import Body, FastAPI
from pydantic import BaseModel, SecretStr, ValidationError

from rada_cloud.config import MigrationSettings, Settings, psycopg_database_url
from rada_cloud.errors import AppError
from rada_cloud.main import create_app


def perform_request(
    app: FastAPI,
    method: str,
    path: str,
    *,
    raise_app_exceptions: bool = True,
    **kwargs: object,
) -> httpx.Response:
    async def send() -> httpx.Response:
        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app=app, raise_app_exceptions=raise_app_exceptions)
            async with httpx.AsyncClient(
                transport=transport, base_url="http://testserver"
            ) as client:
                return await client.request(method, path, **kwargs)

    return asyncio.run(send())


def test_app_factory_and_health() -> None:
    app = create_app(Settings(environment="test"))
    response = perform_request(app, "GET", "/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_settings_defaults(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("RADA_ENV", raising=False)
    monkeypatch.delenv("RADA_LOG_LEVEL", raising=False)
    monkeypatch.setenv("RADA_DATABASE_URL", "postgresql+psycopg://user:pass@localhost/db")
    settings = Settings(_env_file=None)
    assert settings.environment == "local"
    assert settings.log_level == "INFO"


def test_settings_valid_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RADA_ENV", "production")
    monkeypatch.setenv("RADA_LOG_LEVEL", "WARNING")
    monkeypatch.setenv("RADA_DATABASE_URL", "postgresql+psycopg://user:pass@localhost/db")
    settings = Settings(_env_file=None)
    assert settings.environment == "production"
    assert settings.log_level == "WARNING"


def test_database_url_is_secret_and_requires_postgresql_scheme(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RADA_ENV", "local")
    monkeypatch.setenv("RADA_DATABASE_URL", "postgresql+psycopg://user:private@localhost/db")
    settings = Settings(_env_file=None)
    assert "private" not in repr(settings)

    monkeypatch.setenv("RADA_DATABASE_URL", "sqlite:///not-allowed.db")
    with pytest.raises(ValidationError, match="must use PostgreSQL"):
        Settings(_env_file=None)

    assert (
        psycopg_database_url(SecretStr("postgresql://user:pass@localhost/db"))
        == "postgresql+psycopg://user:pass@localhost/db"
    )


def test_database_url_required_outside_test(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("RADA_ENV", "production")
    monkeypatch.delenv("RADA_DATABASE_URL", raising=False)
    with pytest.raises(ValidationError, match="RADA_DATABASE_URL is required"):
        Settings(_env_file=None)


def test_migration_settings_are_separate_and_secret(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(
        "RADA_MIGRATION_DATABASE_URL", "postgresql+psycopg://user:migrate@localhost/db"
    )
    migration_settings = MigrationSettings(_env_file=None)
    runtime_settings = Settings(environment="test", _env_file=None)
    assert "migrate" not in repr(migration_settings)
    assert not hasattr(runtime_settings, "migration_database_url")

    monkeypatch.setenv("RADA_MIGRATION_DATABASE_URL", "sqlite:///not-allowed.db")
    with pytest.raises(ValidationError, match="RADA_MIGRATION_DATABASE_URL must use PostgreSQL"):
        MigrationSettings(_env_file=None)


@pytest.mark.parametrize(("name", "value"), [("RADA_ENV", "staging"), ("RADA_LOG_LEVEL", "TRACE")])
def test_settings_invalid_values_fail_clearly(
    monkeypatch: pytest.MonkeyPatch, name: str, value: str
) -> None:
    monkeypatch.delenv("RADA_ENV", raising=False)
    monkeypatch.delenv("RADA_LOG_LEVEL", raising=False)
    monkeypatch.setenv(name, value)
    with pytest.raises(ValidationError) as error:
        Settings(_env_file=None)
    assert name in str(error.value)
    assert "Input should be" in str(error.value)


def test_invalid_startup_settings_message_does_not_repeat_value(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("RADA_ENV", "private-invalid-setting")
    with pytest.raises(RuntimeError, match="RADA_ENV") as error:
        create_app()
    assert "private-invalid-setting" not in str(error.value)


def test_request_id_is_generated_and_propagated() -> None:
    app = create_app(Settings(environment="test"))
    response = perform_request(app, "GET", "/health")
    request_id = response.headers["x-request-id"]
    assert re.fullmatch(r"[0-9a-f-]{36}", request_id)


def test_valid_request_id_is_propagated() -> None:
    request_id = "client.request-123"
    app = create_app(Settings(environment="test"))
    response = perform_request(app, "GET", "/health", headers={"X-Request-ID": request_id})
    assert response.headers["x-request-id"] == request_id


@pytest.mark.parametrize(
    "request_id",
    ["bad/value!", "short", "x" * 65],
)
def test_malicious_or_oversized_request_id_is_replaced(request_id: str) -> None:
    app = create_app(Settings(environment="test"))
    response = perform_request(app, "GET", "/health", headers={"X-Request-ID": request_id})
    generated = response.headers["x-request-id"]
    assert generated != request_id
    assert re.fullmatch(r"[0-9a-f-]{36}", generated)


def test_app_error_shape_and_request_id() -> None:
    app = create_app(Settings(environment="test"))

    async def raise_expected_error() -> None:
        raise AppError("CONFLICT", "Already exists", 409, [{"field": "name", "code": "taken"}])

    app.add_api_route("/expected-error", raise_expected_error)
    response = perform_request(
        app, "GET", "/expected-error", headers={"X-Request-ID": "expected-123"}
    )
    assert response.status_code == 409
    assert response.headers["x-request-id"] == "expected-123"
    assert response.json() == {
        "error": {
            "code": "CONFLICT",
            "message": "Already exists",
            "request_id": "expected-123",
            "details": [{"field": "name", "code": "taken"}],
        }
    }


def test_validation_error_does_not_echo_submitted_value() -> None:
    class Payload(BaseModel):
        count: int

    app = create_app(Settings(environment="test"))

    async def validate(payload: Annotated[Payload, Body()]) -> dict[str, int]:
        return {"count": payload.count}

    app.add_api_route("/validate", validate, methods=["POST"])
    response = perform_request(
        app,
        "POST",
        "/validate",
        headers={"X-Request-ID": "validation-123"},
        json={"count": "private-invalid-value"},
    )
    assert response.status_code == 422
    assert response.headers["x-request-id"] == "validation-123"
    assert response.json() == {
        "error": {
            "code": "VALIDATION_FAILED",
            "message": "Request is invalid",
            "request_id": "validation-123",
            "details": [{"field": "count", "code": "int_parsing"}],
        }
    }
    assert "private-invalid-value" not in response.text


@pytest.mark.parametrize(
    ("method", "path", "status", "code"),
    [("GET", "/does-not-exist", 404, "NOT_FOUND"), ("POST", "/health", 405, "METHOD_NOT_ALLOWED")],
)
def test_route_errors_have_envelope_and_request_id(
    method: str, path: str, status: int, code: str
) -> None:
    app = create_app(Settings(environment="test"))
    response = perform_request(app, method, path, headers={"X-Request-ID": "route-error-123"})
    assert response.status_code == status
    assert response.headers["x-request-id"] == "route-error-123"
    assert response.json()["error"]["code"] == code
    assert response.json()["error"]["request_id"] == "route-error-123"
    if status == 405:
        assert "GET" in response.headers["allow"]


def test_unexpected_exception_has_request_id_in_header_and_body() -> None:
    app = create_app(Settings(environment="test"))

    async def raise_unexpected() -> None:
        raise RuntimeError("secret exception text")

    app.add_api_route("/unexpected", raise_unexpected)
    response = perform_request(
        app,
        "GET",
        "/unexpected",
        raise_app_exceptions=False,
        headers={"X-Request-ID": "exception-123"},
    )
    assert response.status_code == 500
    assert response.headers["x-request-id"] == "exception-123"
    assert response.json() == {
        "error": {
            "code": "INTERNAL_ERROR",
            "message": "Internal server error",
            "request_id": "exception-123",
            "details": [],
        }
    }
    assert "secret exception text" not in response.text


def test_access_logs_are_json_and_include_request_id() -> None:
    handler = logging.getLogger("rada_cloud").handlers[0]
    original_stream = handler.stream
    captured_stream = io.StringIO()
    handler.stream = captured_stream
    app = create_app(Settings(environment="test"))
    try:
        response = perform_request(app, "GET", "/health", headers={"X-Request-ID": "logs-test-123"})
    finally:
        handler.flush()
        handler.stream = original_stream
    assert response.status_code == 200

    lines = [line for line in captured_stream.getvalue().splitlines() if line]
    records = [json.loads(line) for line in lines]
    access = next(record for record in records if record["request_id"] == "logs-test-123")
    assert access["timestamp"].endswith("+00:00")
    assert access["method"] == "GET"
    assert access["path"] == "/health"
    assert access["status"] == 200
    assert isinstance(access["duration_ms"], float | int)
