"""The initial organization schema entities."""

from datetime import datetime
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from rada_cloud.db.base import Base


class Tenant(Base):
    """Tenant root row."""

    __tablename__ = "tenant"
    __table_args__ = (
        CheckConstraint("status <> ''", name="status_nonempty"),
        {"schema": "org"},
    )

    tenant_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    name: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class Establishment(Base):
    """Establishment row owned by one tenant."""

    __tablename__ = "establishment"
    __table_args__ = (
        CheckConstraint("status <> ''", name="status_nonempty"),
        UniqueConstraint("tenant_id", "id", name="uq_establishment_tenant_id_id"),
        {"schema": "org"},
    )

    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("org.tenant.tenant_id"), nullable=False
    )
    name: Mapped[str] = mapped_column(String, nullable=False)
    timezone: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, server_default=func.now(), onupdate=func.now()
    )


class IdentityUser(Base):
    """Tenant user; identity itself is platform-wide, memberships are tenant scoped."""

    __tablename__ = "user"
    __table_args__ = {"schema": "identity"}
    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    email: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, server_default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PlatformUser(Base):
    """Independent platform identity, with no tenant scope or RLS bypass."""

    __tablename__ = "platform_user"
    __table_args__ = {"schema": "identity"}
    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    email: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    display_name: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, server_default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class PasswordCredential(Base):
    """Password hash for exactly one tenant or platform user."""

    __tablename__ = "password_credential"
    __table_args__ = (
        CheckConstraint("(user_id IS NULL) <> (platform_user_id IS NULL)", name="one_subject"),
        UniqueConstraint("user_id", name="uq_password_user"),
        UniqueConstraint("platform_user_id", name="uq_password_platform_user"),
        {"schema": "identity"},
    )
    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    user_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True), ForeignKey("identity.user.id"))
    platform_user_id: Mapped[UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("identity.platform_user.id")
    )
    password_hash: Mapped[str] = mapped_column(String, nullable=False)
    changed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    disabled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class Membership(Base):
    """Tenant-owned role assignment, protected by forced RLS."""

    __tablename__ = "membership"
    __table_args__ = (
        UniqueConstraint("tenant_id", "id", name="uq_membership_tenant_id_id"),
        UniqueConstraint("tenant_id", "user_id", "role_code", name="uq_membership_user_role"),
        {"schema": "org"},
    )
    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("org.tenant.tenant_id"))
    user_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), ForeignKey("identity.user.id"))
    role_code: Mapped[str] = mapped_column(String, nullable=False)
    status: Mapped[str] = mapped_column(String, nullable=False, server_default="ACTIVE")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MembershipEstablishment(Base):
    """Establishment assignments for an authorized tenant membership."""

    __tablename__ = "membership_establishment"
    __table_args__ = (
        ForeignKeyConstraint(
            ["tenant_id", "membership_id"],
            ["org.membership.tenant_id", "org.membership.id"],
        ),
        ForeignKeyConstraint(
            ["tenant_id", "establishment_id"],
            ["org.establishment.tenant_id", "org.establishment.id"],
        ),
        {"schema": "org"},
    )
    tenant_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    membership_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    establishment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)


class UserSession(Base):
    """Opaque server-side session; only token and CSRF digests are stored."""

    __tablename__ = "session"
    __table_args__ = (
        CheckConstraint("audience IN ('business', 'control')", name="valid_audience"),
        {"schema": "identity"},
    )
    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    subject_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    audience: Mapped[str] = mapped_column(String, nullable=False)
    tenant_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True))
    role_code: Mapped[str] = mapped_column(String, nullable=False)
    token_hash: Mapped[str] = mapped_column(String, nullable=False, unique=True)
    csrf_hash: Mapped[str] = mapped_column(String, nullable=False)
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    last_seen_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    idle_expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AuditEvent(Base):
    """Append-only identity/security audit record."""

    __tablename__ = "audit_event"
    __table_args__ = {"schema": "ops"}
    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True))
    actor_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True))
    action: Mapped[str] = mapped_column(String, nullable=False)
    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    metadata_json: Mapped[dict[str, str]] = mapped_column(
        "metadata", JSONB, nullable=False, server_default="{}"
    )
