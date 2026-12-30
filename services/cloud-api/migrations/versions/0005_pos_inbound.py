"""POS webhook endpoints and polling sources."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005"
down_revision: str | None = "0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

TENANT_POLICY = (
    "USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid) "
    "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)"
)
SITE_FK = (
    ["tenant_id", "establishment_id", "integration_id"],
    [
        "source.integration.tenant_id",
        "source.integration.establishment_id",
        "source.integration.id",
    ],
)


def _created_at() -> sa.Column:
    return sa.Column(
        "created_at", sa.DateTime(timezone=True), server_default=sa.text("now()"), nullable=False
    )


def upgrade() -> None:
    op.create_table(
        "webhook_endpoint",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("establishment_id", sa.Uuid(), nullable=False),
        sa.Column("integration_id", sa.Uuid(), nullable=False),
        # PROVISIONAL: a reference such as env:RADA_SECRET_<NAME>; the secret is never stored here.
        sa.Column("secret_ref", sa.Text(), nullable=False),
        sa.Column("items_path", sa.Text()),
        _created_at(),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(*SITE_FK),
        sa.UniqueConstraint("integration_id", name="uq_source_webhook_endpoint_integration"),
        sa.CheckConstraint("secret_ref LIKE 'env:RADA_SECRET_%'", name="ck_source_webhook_secret"),
        schema="source",
    )
    op.create_table(
        "poll_source",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("establishment_id", sa.Uuid(), nullable=False),
        sa.Column("integration_id", sa.Uuid(), nullable=False),
        sa.Column("url", sa.Text(), nullable=False),
        sa.Column("auth_secret_ref", sa.Text()),
        sa.Column("items_path", sa.Text()),
        sa.Column("cursor_param", sa.Text()),
        sa.Column("cursor_path", sa.Text()),
        sa.Column("cursor_value", sa.Text()),
        sa.Column("interval_seconds", sa.Integer(), nullable=False),
        sa.Column("enabled", sa.Boolean(), server_default=sa.true(), nullable=False),
        sa.Column("last_polled_at", sa.DateTime(timezone=True)),
        sa.Column("last_status", sa.Text()),
        _created_at(),
        sa.ForeignKeyConstraint(*SITE_FK),
        sa.UniqueConstraint("integration_id", name="uq_source_poll_source_integration"),
        sa.CheckConstraint("interval_seconds >= 15", name="ck_source_poll_interval"),
        sa.CheckConstraint(
            "auth_secret_ref IS NULL OR auth_secret_ref LIKE 'env:RADA_SECRET_%'",
            name="ck_source_poll_secret",
        ),
        schema="source",
    )
    # ENABLE (not FORCE) RLS: the two narrow owner-run lookup functions below must work before
    # any tenant context exists. The runtime role is not the owner and stays subject to RLS.
    for table in ("webhook_endpoint", "poll_source"):
        op.execute(f"ALTER TABLE source.{table} ENABLE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY {table}_tenant_isolation ON source.{table} {TENANT_POLICY}")
    op.execute(
        "CREATE FUNCTION source.webhook_target(p_integration_id uuid) "
        "RETURNS TABLE (tenant_id uuid, establishment_id uuid, secret_ref text, items_path text) "
        "LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$ "
        "SELECT w.tenant_id, w.establishment_id, w.secret_ref, w.items_path "
        "FROM source.webhook_endpoint AS w "
        "WHERE w.integration_id = p_integration_id AND w.revoked_at IS NULL $$"
    )
    op.execute(
        "CREATE FUNCTION source.list_poll_sources() "
        "RETURNS TABLE (id uuid, tenant_id uuid) "
        "LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$ "
        "SELECT p.id, p.tenant_id FROM source.poll_source AS p WHERE p.enabled $$"
    )
    op.execute("REVOKE ALL ON FUNCTION source.webhook_target(uuid) FROM PUBLIC")
    op.execute("REVOKE ALL ON FUNCTION source.list_poll_sources() FROM PUBLIC")


def downgrade() -> None:
    op.execute("DROP FUNCTION source.list_poll_sources()")
    op.execute("DROP FUNCTION source.webhook_target(uuid)")
    op.drop_table("poll_source", schema="source")
    op.drop_table("webhook_endpoint", schema="source")
