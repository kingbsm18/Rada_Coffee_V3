"""FastAPI application factory and request infrastructure."""

from __future__ import annotations

import json
import logging
import re
import sys
import time
import uuid
from contextlib import asynccontextmanager
from contextvars import ContextVar, Token
from datetime import UTC, datetime
from typing import Annotated, Any

from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from starlette.exceptions import HTTPException as StarletteHTTPException
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from rada_cloud.config import Settings
from rada_cloud.db.session import make_engine, tenant_transaction, verify_runtime_role
from rada_cloud.edge import install_edge_routes
from rada_cloud.errors import (
    AppError,
    app_error_handler,
    error_response,
    http_error_handler,
    request_id_for,
    validation_error_handler,
)
from rada_cloud.identity import Principal, install_auth_routes, require_role
from rada_cloud.pos_inbound import install_pos_inbound_routes

REQUEST_ID_HEADER = b"x-request-id"
REQUEST_ID_PATTERN = re.compile(r"^[A-Za-z0-9._-]{8,64}$")
request_id_context: ContextVar[str] = ContextVar("rada_request_id", default="-")
logger = logging.getLogger("rada_cloud")
BusinessManager = Annotated[Principal, Depends(require_role("MANAGER", audience="business"))]
_logging_configured = False


class JsonFormatter(logging.Formatter):
    """Format each log record as one JSON object."""

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
            "request_id": getattr(record, "request_id", request_id_context.get()),
        }
        for field in ("method", "path", "status", "duration_ms"):
            if hasattr(record, field):
                payload[field] = getattr(record, field)
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def configure_logging(level: str) -> None:
    """Install the service JSON handler once, without logging configuration values."""

    global _logging_configured
    if _logging_configured:
        return
    formatter = JsonFormatter()
    handler = logging.StreamHandler(sys.stderr)
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(level)
    logger.propagate = False

    server_logger = logging.getLogger("uvicorn.error")
    for server_handler in server_logger.handlers:
        server_handler.setFormatter(formatter)
    server_logger.propagate = False
    logging.getLogger("uvicorn.access").disabled = True
    _logging_configured = True


class RequestIdMiddleware:
    """Pure ASGI request ID validation, propagation, and access logging."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = self._incoming_request_id(scope) or str(uuid.uuid4())
        scope.setdefault("state", {})["request_id"] = request_id
        token: Token[str] = request_id_context.set(request_id)
        status = 500
        started = time.perf_counter()

        async def send_with_request_id(message: Message) -> None:
            nonlocal status
            if message["type"] == "http.response.start":
                status = int(message["status"])
                headers = [
                    (name, value)
                    for name, value in message.get("headers", [])
                    if name.lower() != REQUEST_ID_HEADER
                ]
                headers.append((REQUEST_ID_HEADER, request_id.encode("ascii")))
                message["headers"] = headers
            await send(message)

        try:
            await self.app(scope, receive, send_with_request_id)
        finally:
            duration_ms = round((time.perf_counter() - started) * 1000, 3)
            logger.info(
                "request complete",
                extra={
                    "request_id": request_id,
                    "method": scope.get("method", ""),
                    "path": scope.get("path", ""),
                    "status": status,
                    "duration_ms": duration_ms,
                },
            )
            request_id_context.reset(token)

    @staticmethod
    def _incoming_request_id(scope: Scope) -> str | None:
        values = [
            value for name, value in scope.get("headers", []) if name.lower() == REQUEST_ID_HEADER
        ]
        if len(values) != 1:
            return None
        try:
            candidate = values[0].decode("ascii")
        except UnicodeDecodeError:
            return None
        return candidate if REQUEST_ID_PATTERN.fullmatch(candidate) else None


async def internal_error_handler(request: Request, exc: Exception) -> JSONResponse:
    request_id = request_id_for(request)
    logger.exception(
        "unhandled request exception",
        extra={"request_id": request_id},
        exc_info=(type(exc), exc, exc.__traceback__),
    )
    return error_response(
        request,
        code="INTERNAL_ERROR",
        message="Internal server error",
        status=500,
        details=[],
    )


def create_app(settings: Settings | None = None) -> FastAPI:
    """Create the Cloud API app. Invalid environment settings fail during creation."""

    if settings is None:
        try:
            app_settings = Settings()
        except ValidationError:
            raise RuntimeError(
                "Invalid RADA settings. RADA_ENV must be local, test, or production; "
                "RADA_LOG_LEVEL must be DEBUG, INFO, WARNING, ERROR, or CRITICAL; "
                "RADA_DATABASE_URL must use a PostgreSQL psycopg URL and is required outside tests."
            ) from None
    else:
        app_settings = settings

    runtime_engine = make_engine(app_settings) if app_settings.database_url is not None else None

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> Any:
        configure_logging(app_settings.log_level)
        try:
            if app_settings.environment not in {"test", "local"}:
                if runtime_engine is None:
                    raise RuntimeError("RADA_DATABASE_URL is required for the production runtime")
                verify_runtime_role(runtime_engine)
            yield
        finally:
            if runtime_engine is not None:
                runtime_engine.dispose()

    app = FastAPI(title="RADA Coffee Cloud API", lifespan=lifespan)
    app.state.settings = app_settings
    app.state.database_engine = runtime_engine
    app.add_middleware(RequestIdMiddleware)
    app.add_exception_handler(AppError, app_error_handler)
    app.add_exception_handler(StarletteHTTPException, http_error_handler)
    app.add_exception_handler(RequestValidationError, validation_error_handler)
    app.add_exception_handler(Exception, internal_error_handler)
    install_auth_routes(app)
    install_edge_routes(app)
    install_pos_inbound_routes(app)

    @app.post("/api/v1/business/pos/integrations/{integration_id}/imports")
    async def import_pos_file(
        integration_id: uuid.UUID,
        request: Request,
        principal: BusinessManager,
    ) -> dict[str, Any]:
        """Import a CSV/JSON body; tenant scope is taken only from the business session."""
        if principal.tenant_id is None:
            raise AppError("FORBIDDEN", "Permission denied", 403)
        content_type = request.headers.get("content-type", "").split(";", 1)[0].strip().lower()
        filename = request.headers.get("x-filename", "upload")
        chunks: list[bytes] = []
        size = 0
        async for chunk in request.stream():
            size += len(chunk)
            if size > 10 * 1024 * 1024:
                raise AppError("UPLOAD_TOO_LARGE", "Upload exceeds the maximum size", 413)
            chunks.append(chunk)
        if runtime_engine is None:
            raise AppError("TEMPORARY_UNAVAILABLE", "POS import is unavailable", 503)
        from sqlalchemy.orm import Session

        from rada_cloud.pos import import_file

        with Session(runtime_engine, expire_on_commit=False) as db:
            with tenant_transaction(db, principal.tenant_id):
                return import_file(
                    db,
                    tenant_id=principal.tenant_id,
                    integration_id=integration_id,
                    filename=filename,
                    content_type=content_type,
                    data=b"".join(chunks),
                )

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
