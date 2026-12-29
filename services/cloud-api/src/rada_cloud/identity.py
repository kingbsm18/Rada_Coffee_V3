"""Human authentication, opaque sessions, CSRF checks, and role dependencies."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Literal
from uuid import UUID, uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError, VerifyMismatchError
from fastapi import APIRouter, Depends, Request, Response
from pydantic import BaseModel, SecretStr
from sqlalchemy import select, text, update
from sqlalchemy.orm import Session

from rada_cloud.db.models import (
    AuditEvent,
    IdentityUser,
    Membership,
    PasswordCredential,
    PlatformUser,
    UserSession,
)
from rada_cloud.errors import AppError

AUDIENCES = Literal["business", "control"]
COOKIES = {"business": "rada_business", "control": "rada_control"}
IDLE_AGE = timedelta(minutes=30)
ABSOLUTE_AGE = timedelta(hours=12)
PASSWORDS = PasswordHasher()
_dummy_hash = PASSWORDS.hash(secrets.token_urlsafe(32))


@dataclass(frozen=True)
class Principal:
    subject_id: UUID
    audience: AUDIENCES
    role: str
    tenant_id: UUID | None
    session_id: UUID


class LoginRequest(BaseModel):
    email: str
    password: SecretStr
    tenant_id: UUID | None = None


class SessionResponse(BaseModel):
    subject_id: UUID
    role: str
    tenant_id: UUID | None


class AttemptLimiter:
    """Process-local conservative backoff; replace with shared coordination before scaling."""

    def __init__(self) -> None:
        self._attempts: dict[str, tuple[int, float]] = {}

    def blocked(self, keys: tuple[str, ...]) -> bool:
        now = time.monotonic()
        return any(self._attempts.get(key, (0, 0))[1] > now for key in keys)

    def fail(self, keys: tuple[str, ...]) -> None:
        now = time.monotonic()
        for key in keys:
            count, _ = self._attempts.get(key, (0, 0))
            self._attempts[key] = (count + 1, now + min(300, 2 ** min(count, 8)))

    def clear(self, keys: tuple[str, ...]) -> None:
        for key in keys:
            self._attempts.pop(key, None)


limiter = AttemptLimiter()


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _database(request: Request) -> Session:
    engine = request.app.state.database_engine
    if engine is None:
        raise AppError("TEMPORARY_UNAVAILABLE", "Authentication is unavailable", 503)
    return Session(engine)


def _audit(db: Session, action: str, actor: UUID | None, tenant: UUID | None) -> None:
    db.add(
        AuditEvent(id=uuid4(), tenant_id=tenant, actor_id=actor, action=action, metadata_json={})
    )


def _get_principal(request: Request, audience: AUDIENCES, *, check_csrf: bool) -> Principal:
    cookie_name = COOKIES[audience]
    token = request.cookies.get(cookie_name, "")
    if not token:
        raise AppError("UNAUTHENTICATED", "Authentication required", 401)
    db = _database(request)
    try:
        row = db.scalar(select(UserSession).where(UserSession.token_hash == digest(token)))
        now = datetime.now(UTC)
        if (
            row is None
            or row.audience != audience
            or row.revoked_at is not None
            or row.idle_expires_at <= now
            or row.expires_at <= now
        ):
            raise AppError("UNAUTHENTICATED", "Authentication required", 401)
        if audience == "control":
            active = db.scalar(
                select(PlatformUser.id).where(
                    PlatformUser.id == row.subject_id, PlatformUser.status == "ACTIVE"
                )
            )
        elif row.tenant_id is not None:
            db.execute(
                text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                {"tenant_id": str(row.tenant_id)},
            )
            active = db.scalar(
                select(Membership.id).where(
                    Membership.user_id == row.subject_id,
                    Membership.tenant_id == row.tenant_id,
                    Membership.role_code == row.role_code,
                    Membership.status == "ACTIVE",
                )
            )
        else:
            active = None
        if active is None:
            row.revoked_at = now
            db.commit()
            raise AppError("UNAUTHENTICATED", "Authentication required", 401)
        if check_csrf and request.method not in {"GET", "HEAD", "OPTIONS"}:
            cookie_csrf = request.cookies.get(f"{cookie_name}_csrf", "")
            header_csrf = request.headers.get("x-csrf-token", "")
            if (
                not cookie_csrf
                or not hmac.compare_digest(cookie_csrf, header_csrf)
                or not hmac.compare_digest(digest(header_csrf), row.csrf_hash)
            ):
                raise AppError("CSRF_REJECTED", "CSRF validation failed", 403)
        row.last_seen_at = now
        row.idle_expires_at = min(now + IDLE_AGE, row.expires_at)
        db.commit()
        return Principal(row.subject_id, audience, row.role_code, row.tenant_id, row.id)
    finally:
        db.close()


def require_role(*roles: str, audience: AUDIENCES = "business"):
    """Require a valid audience-bound session and one of the listed roles."""

    def dependency(request: Request) -> Principal:
        principal = _get_principal(request, audience, check_csrf=True)
        if principal.role not in roles:
            raise AppError("FORBIDDEN", "Permission denied", 403)
        return principal

    return dependency


def install_auth_routes(app) -> None:
    for audience in ("business", "control"):
        router = APIRouter(prefix=f"/api/v1/{audience}/auth", tags=[f"{audience}-auth"])
        cookie = COOKIES[audience]

        @router.post("/login", response_model=SessionResponse)
        def login(
            payload: LoginRequest,
            request: Request,
            response: Response,
            _audience=audience,
            _cookie=cookie,
        ):
            normalized_email = payload.email.strip().casefold()
            ip = request.client.host if request.client else "unknown"
            keys = (f"account:{_audience}:{normalized_email}", f"ip:{ip}")
            if limiter.blocked(keys):
                try:
                    PASSWORDS.verify(_dummy_hash, payload.password.get_secret_value())
                except (VerificationError, VerifyMismatchError):
                    pass
                db = _database(request)
                try:
                    _audit(db, f"{_audience.upper()}_LOGIN_FAILURE", None, None)
                    db.commit()
                finally:
                    db.close()
                raise AppError("INVALID_CREDENTIAL", "Email or password is incorrect", 401)
            db = _database(request)
            try:
                if _audience == "control":
                    user = db.scalar(
                        select(PlatformUser).where(PlatformUser.email == normalized_email)
                    )
                    credential = (
                        db.scalar(
                            select(PasswordCredential).where(
                                PasswordCredential.platform_user_id == user.id
                            )
                        )
                        if user
                        else None
                    )
                    tenant_id, role = None, "SUPER_ADMIN"
                else:
                    user = db.scalar(
                        select(IdentityUser).where(IdentityUser.email == normalized_email)
                    )
                    credential = (
                        db.scalar(
                            select(PasswordCredential).where(PasswordCredential.user_id == user.id)
                        )
                        if user
                        else None
                    )
                    membership = None
                    if user and payload.tenant_id:
                        db.execute(
                            text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                            {"tenant_id": str(payload.tenant_id)},
                        )
                        membership = db.scalar(
                            select(Membership).where(
                                Membership.user_id == user.id,
                                Membership.tenant_id == payload.tenant_id,
                                Membership.status == "ACTIVE",
                            )
                        )
                    tenant_id = membership.tenant_id if membership else None
                    role = membership.role_code if membership else ""
                candidate_hash = credential.password_hash if credential else _dummy_hash
                valid = False
                try:
                    valid = PASSWORDS.verify(candidate_hash, payload.password.get_secret_value())
                except (VerificationError, VerifyMismatchError):
                    pass
                if (
                    not user
                    or user.status != "ACTIVE"
                    or not credential
                    or credential.disabled_at
                    or not valid
                    or not role
                ):
                    limiter.fail(keys)
                    _audit(
                        db,
                        f"{_audience.upper()}_LOGIN_FAILURE",
                        user.id if user else None,
                        tenant_id,
                    )
                    db.commit()
                    raise AppError("INVALID_CREDENTIAL", "Email or password is incorrect", 401)
                if PASSWORDS.check_needs_rehash(credential.password_hash):
                    credential.password_hash = PASSWORDS.hash(payload.password.get_secret_value())
                    credential.changed_at = datetime.now(UTC)
                raw_token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
                now = datetime.now(UTC)
                db.add(
                    UserSession(
                        id=uuid4(),
                        subject_id=user.id,
                        audience=_audience,
                        tenant_id=tenant_id,
                        role_code=role,
                        token_hash=digest(raw_token),
                        csrf_hash=digest(csrf),
                        issued_at=now,
                        last_seen_at=now,
                        idle_expires_at=now + IDLE_AGE,
                        expires_at=now + ABSOLUTE_AGE,
                    )
                )
                _audit(db, f"{_audience.upper()}_LOGIN_SUCCESS", user.id, tenant_id)
                db.commit()
                limiter.clear(keys)
                response.set_cookie(
                    _cookie,
                    raw_token,
                    httponly=True,
                    secure=True,
                    samesite="strict",
                    path=f"/api/v1/{_audience}",
                    max_age=int(ABSOLUTE_AGE.total_seconds()),
                )
                response.set_cookie(
                    f"{_cookie}_csrf",
                    csrf,
                    httponly=False,
                    secure=True,
                    samesite="strict",
                    path=f"/api/v1/{_audience}",
                    max_age=int(ABSOLUTE_AGE.total_seconds()),
                )
                return SessionResponse(subject_id=user.id, role=role, tenant_id=tenant_id)
            finally:
                db.close()

        @router.post("/logout", status_code=204)
        def logout(request: Request, response: Response, _audience=audience, _cookie=cookie):
            principal = _get_principal(request, _audience, check_csrf=True)
            db = _database(request)
            try:
                if principal.tenant_id is not None:
                    db.execute(
                        text("SELECT set_config('app.tenant_id', :tenant_id, true)"),
                        {"tenant_id": str(principal.tenant_id)},
                    )
                db.execute(
                    update(UserSession)
                    .where(UserSession.id == principal.session_id)
                    .values(revoked_at=datetime.now(UTC))
                )
                _audit(db, f"{_audience.upper()}_LOGOUT", principal.subject_id, principal.tenant_id)
                db.commit()
            finally:
                db.close()
            response.delete_cookie(
                _cookie, path=f"/api/v1/{_audience}", secure=True, httponly=True, samesite="strict"
            )
            response.delete_cookie(
                f"{_cookie}_csrf", path=f"/api/v1/{_audience}", secure=True, samesite="strict"
            )
            return None

        me_dependency = Depends(
            require_role("MANAGER" if audience == "business" else "SUPER_ADMIN", audience=audience)
        )

        @router.get("/me", response_model=SessionResponse)
        def me(principal: Principal = me_dependency):
            return SessionResponse(
                subject_id=principal.subject_id, role=principal.role, tenant_id=principal.tenant_id
            )

        app.include_router(router)
