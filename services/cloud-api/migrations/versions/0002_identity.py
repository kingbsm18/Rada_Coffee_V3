"""Identity, audience-bound sessions, memberships, and security audit events."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.Text(), nullable=False, unique=True),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default="ACTIVE"),
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        schema="identity",
    )
    op.create_table(
        "platform_user",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("email", sa.Text(), nullable=False, unique=True),
        sa.Column("display_name", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default="ACTIVE"),
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        schema="identity",
    )
    op.create_table(
        "password_credential",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), sa.ForeignKey("identity.user.id")),
        sa.Column(
            "platform_user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("identity.platform_user.id"),
        ),
        sa.Column("password_hash", sa.Text(), nullable=False),
        sa.Column(
            "changed_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("disabled_at", postgresql.TIMESTAMP(timezone=True)),
        sa.CheckConstraint("(user_id IS NULL) <> (platform_user_id IS NULL)", name="one_subject"),
        sa.UniqueConstraint("user_id"),
        sa.UniqueConstraint("platform_user_id"),
        schema="identity",
    )
    op.create_table(
        "session",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("subject_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("audience", sa.Text(), nullable=False),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True)),
        sa.Column("role_code", sa.Text(), nullable=False),
        sa.Column("token_hash", sa.Text(), nullable=False, unique=True),
        sa.Column("csrf_hash", sa.Text(), nullable=False),
        sa.Column(
            "issued_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "last_seen_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("idle_expires_at", postgresql.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("expires_at", postgresql.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("revoked_at", postgresql.TIMESTAMP(timezone=True)),
        sa.CheckConstraint("audience IN ('business', 'control')", name="valid_audience"),
        schema="identity",
    )
    op.create_table(
        "membership",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("org.tenant.tenant_id"),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("identity.user.id"),
            nullable=False,
        ),
        sa.Column("role_code", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False, server_default="ACTIVE"),
        sa.Column(
            "created_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_membership_tenant_id_id"),
        sa.UniqueConstraint("tenant_id", "user_id", "role_code", name="uq_membership_user_role"),
        schema="org",
    )
    op.create_table(
        "membership_establishment",
        sa.Column(
            "tenant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("org.tenant.tenant_id"),
            nullable=False,
        ),
        sa.Column("membership_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("establishment_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "membership_id"], ["org.membership.tenant_id", "org.membership.id"]
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "establishment_id"],
            ["org.establishment.tenant_id", "org.establishment.id"],
        ),
        sa.PrimaryKeyConstraint("tenant_id", "membership_id", "establishment_id"),
        schema="org",
    )
    op.execute("ALTER TABLE org.membership ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE org.membership FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY membership_tenant_isolation ON org.membership "
        "USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid) "
        "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)"
    )
    op.execute("ALTER TABLE org.membership_establishment ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE org.membership_establishment FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY membership_establishment_tenant_isolation ON org.membership_establishment "
        "USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid) "
        "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)"
    )
    op.create_table(
        "audit_event",
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True)),
        sa.Column("actor_id", postgresql.UUID(as_uuid=True)),
        sa.Column("action", sa.Text(), nullable=False),
        sa.Column(
            "occurred_at",
            postgresql.TIMESTAMP(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "metadata", postgresql.JSONB(), nullable=False, server_default=sa.text("'{}'::jsonb")
        ),
        schema="ops",
    )
    op.execute("ALTER TABLE ops.audit_event ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE ops.audit_event FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY audit_tenant_isolation ON ops.audit_event "
        "USING (tenant_id IS NOT DISTINCT FROM NULLIF(current_setting("
        "'app.tenant_id', true), '')::uuid) "
        "WITH CHECK (tenant_id IS NOT DISTINCT FROM NULLIF(current_setting("
        "'app.tenant_id', true), '')::uuid)"
    )
    op.execute("REVOKE UPDATE, DELETE, TRUNCATE ON ops.audit_event FROM PUBLIC")
    op.execute(
        "CREATE FUNCTION ops.reject_audit_mutation() RETURNS trigger LANGUAGE plpgsql AS $$ "
        "BEGIN RAISE EXCEPTION 'audit events are append-only'; END $$"
    )
    op.execute(
        "CREATE TRIGGER audit_event_append_only BEFORE UPDATE OR DELETE ON ops.audit_event "
        "FOR EACH ROW EXECUTE FUNCTION ops.reject_audit_mutation()"
    )


def downgrade() -> None:
    op.drop_table("audit_event", schema="ops")
    op.execute("DROP FUNCTION ops.reject_audit_mutation()")
    op.drop_table("membership_establishment", schema="org")
    op.drop_table("membership", schema="org")
    op.drop_table("session", schema="identity")
    op.drop_table("password_credential", schema="identity")
    op.drop_table("platform_user", schema="identity")
    op.drop_table("user", schema="identity")
