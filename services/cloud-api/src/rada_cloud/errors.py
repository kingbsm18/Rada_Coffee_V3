"""Stable API errors and request-scoped error response helpers."""

from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class AppError(Exception):
    """An expected application error mapped to a safe API response."""

    def __init__(
        self,
        code: str,
        message: str,
        status: int,
        details: list[dict[str, Any]] | None = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.details = details if details is not None else []


def request_id_for(request: Request) -> str:
    """Get the ID stored by request middleware, with a safe fallback."""

    request_id = getattr(request.state, "request_id", None)
    if isinstance(request_id, str):
        return request_id
    return "unknown"


def error_response(
    request: Request,
    *,
    code: str,
    message: str,
    status: int,
    details: list[dict[str, Any]],
) -> JSONResponse:
    request_id = request_id_for(request)
    return JSONResponse(
        status_code=status,
        headers={"X-Request-ID": request_id},
        content={
            "error": {
                "code": code,
                "message": message,
                "request_id": request_id,
                "details": details,
            }
        },
    )


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return error_response(
        request,
        code=exc.code,
        message=exc.message,
        status=exc.status,
        details=exc.details,
    )


async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    details: list[dict[str, str]] = []
    for error in exc.errors():
        location = error.get("loc", ())
        field = ".".join(str(part) for part in location if part != "body") or "body"
        details.append({"field": field, "code": str(error.get("type", "invalid"))})
    return error_response(
        request,
        code="VALIDATION_FAILED",
        message="Request is invalid",
        status=422,
        details=details,
    )


async def http_error_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    if exc.status_code == 404:
        code, message = "NOT_FOUND", "Resource not found"
    elif exc.status_code == 405:
        code, message = "METHOD_NOT_ALLOWED", "Method not allowed"
    else:
        code, message = "HTTP_ERROR", "Request failed"
    response = error_response(
        request,
        code=code,
        message=message,
        status=exc.status_code,
        details=[],
    )
    for name, value in (exc.headers or {}).items():
        if name.lower() != "x-request-id":
            response.headers[name] = value
    return response
