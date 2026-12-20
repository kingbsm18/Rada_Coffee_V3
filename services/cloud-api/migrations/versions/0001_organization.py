"""Create tenant and establishment tables with forced tenant RLS."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    for schema in ("identity", "org", "device", "catalog", "source", "recon", "ops"):
        op.execute(f"CREATE SCHEMA {schema}")
    op.create_table(
        "tenant",
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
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
        sa.CheckConstraint("status <> ''", name="status_nonempty"),
        sa.PrimaryKeyConstraint("tenant_id", name="pk_tenant"),
        schema="org",
    )
    op.create_table(
        "establishment",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("tenant_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("timezone", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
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
        sa.CheckConstraint("status <> ''", name="status_nonempty"),
        sa.ForeignKeyConstraint(
            ["tenant_id"], ["org.tenant.tenant_id"], name="fk_establishment_tenant_id_tenant"
        ),
        sa.PrimaryKeyConstraint("id", name="pk_establishment"),
        sa.UniqueConstraint("tenant_id", "id", name="uq_establishment_tenant_id_id"),
        schema="org",
    )
    op.execute("ALTER TABLE org.tenant ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE org.tenant FORCE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE org.establishment ENABLE ROW LEVEL SECURITY")
    op.execute("ALTER TABLE org.establishment FORCE ROW LEVEL SECURITY")
    op.execute(
        "CREATE POLICY tenant_isolation ON org.tenant "
        "USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid) "
        "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)"
    )
    op.execute(
        "CREATE POLICY establishment_tenant_isolation ON org.establishment "
        "USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid) "
        "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)"
    )


def downgrade() -> None:
    op.drop_table("establishment", schema="org")
    op.drop_table("tenant", schema="org")
    for schema in ("ops", "recon", "source", "catalog", "device", "org", "identity"):
        op.execute(f"DROP SCHEMA {schema}")
