"""The initial organization schema entities."""

from datetime import datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    Numeric,
    String,
    Text,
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


class PosIntegration(Base):
    """Tenant-scoped POS integration configuration."""

    __tablename__ = "integration"
    __table_args__ = {"schema": "source"}
    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    establishment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    provider_code: Mapped[str] = mapped_column(Text, nullable=False)
    capabilities: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class MappingProfileRow(Base):
    """Immutable version of a declarative POS field mapping."""

    __tablename__ = "mapping_profile"
    __table_args__ = {"schema": "source"}
    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    integration_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    version: Mapped[int] = mapped_column(nullable=False)
    profile: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class RawLanding(Base):
    """Raw file and record payload; processing metadata does not alter payload."""

    __tablename__ = "raw_landing"
    __table_args__ = {"schema": "source"}
    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    establishment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    integration_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    mapping_profile_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    file_hash: Mapped[str] = mapped_column(Text, nullable=False)
    content_hash: Mapped[str] = mapped_column(Text, nullable=False)
    record_number: Mapped[int] = mapped_column(nullable=False)
    payload: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    raw_bytes: Mapped[bytes] = mapped_column(nullable=False)
    provenance: Mapped[dict[str, object]] = mapped_column(JSONB, nullable=False)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    processing_state: Mapped[str] = mapped_column(Text, nullable=False)
    rejection_reason: Mapped[str | None] = mapped_column(Text)


class PosTicket(Base):
    """Canonical versioned POS ticket, preserving both source and receipt time."""

    __tablename__ = "pos_ticket"
    __table_args__ = {"schema": "source"}
    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    establishment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    integration_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    raw_landing_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    provider_ticket_id: Mapped[str] = mapped_column(Text, nullable=False)
    provider_revision: Mapped[str | None] = mapped_column(Text)
    source_created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    source_updated_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    currency: Mapped[str | None] = mapped_column(String(3))
    status: Mapped[str] = mapped_column(Text, nullable=False)
    completeness_grade: Mapped[str] = mapped_column(Text, nullable=False)
    completeness_reason: Mapped[str] = mapped_column(Text, nullable=False)


class PosTicketLine(Base):
    """Canonical POS line with exact NUMERIC quantity and money values."""

    __tablename__ = "pos_ticket_line"
    __table_args__ = {"schema": "source"}
    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    establishment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    ticket_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    provider_line_id: Mapped[str] = mapped_column(Text, nullable=False)
    product_ref: Mapped[str | None] = mapped_column(Text)
    product_name: Mapped[str | None] = mapped_column(Text)
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    unit_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    currency: Mapped[str | None] = mapped_column(String(3))
    status: Mapped[str] = mapped_column(Text, nullable=False)
    source_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completeness_grade: Mapped[str] = mapped_column(Text, nullable=False)
    completeness_reason: Mapped[str] = mapped_column(Text, nullable=False)


class PosAdjustment(Base):
    """Canonical void/refund adjustment, without imposing precedence rules."""

    __tablename__ = "pos_adjustment"
    __table_args__ = {"schema": "source"}
    id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True)
    tenant_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    establishment_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    ticket_id: Mapped[UUID] = mapped_column(Uuid(as_uuid=True), nullable=False)
    line_id: Mapped[UUID | None] = mapped_column(Uuid(as_uuid=True))
    provider_adjustment_id: Mapped[str] = mapped_column(Text, nullable=False)
    kind: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    quantity: Mapped[Decimal | None] = mapped_column(Numeric(18, 6))
    currency: Mapped[str | None] = mapped_column(Text)
    source_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    completeness_grade: Mapped[str] = mapped_column(Text, nullable=False)
    completeness_reason: Mapped[str] = mapped_column(Text, nullable=False)
