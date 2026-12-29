"""Provisional POS integrations, immutable raw landing and canonical records."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003"
down_revision: str | None = "0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "integration",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("establishment_id", sa.Uuid(), nullable=False),
        sa.Column("provider_code", sa.Text(), nullable=False),
        sa.Column("capabilities", sa.dialects.postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "establishment_id"],
            ["org.establishment.tenant_id", "org.establishment.id"],
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_source_integration_tenant_id_id"),
        sa.UniqueConstraint(
            "tenant_id", "establishment_id", "id", name="uq_source_integration_site_id_id"
        ),
        schema="source",
    )
    op.create_table(
        "mapping_profile",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("integration_id", sa.Uuid(), nullable=False),
        sa.Column("version", sa.Integer(), nullable=False),
        sa.Column("profile", sa.dialects.postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "integration_id"],
            ["source.integration.tenant_id", "source.integration.id"],
        ),
        sa.UniqueConstraint(
            "tenant_id", "integration_id", "version", name="uq_source_mapping_profile_version"
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_source_mapping_profile_tenant_id_id"),
        schema="source",
    )
    op.create_table(
        "raw_landing",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("establishment_id", sa.Uuid(), nullable=False),
        sa.Column("integration_id", sa.Uuid(), nullable=False),
        sa.Column("mapping_profile_id", sa.Uuid(), nullable=False),
        sa.Column("file_hash", sa.String(64), nullable=False),
        sa.Column("content_hash", sa.String(64), nullable=False),
        sa.Column("record_number", sa.Integer(), nullable=False),
        sa.Column("payload", sa.dialects.postgresql.JSONB(), nullable=False),
        sa.Column("raw_bytes", sa.LargeBinary(), nullable=False),
        sa.Column("provenance", sa.dialects.postgresql.JSONB(), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("processing_state", sa.Text(), nullable=False),
        sa.Column("rejection_reason", sa.Text()),
        sa.ForeignKeyConstraint(
            ["tenant_id", "establishment_id", "integration_id"],
            [
                "source.integration.tenant_id",
                "source.integration.establishment_id",
                "source.integration.id",
            ],
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "mapping_profile_id"],
            ["source.mapping_profile.tenant_id", "source.mapping_profile.id"],
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "integration_id",
            "file_hash",
            "record_number",
            name="uq_source_raw_file_record",
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "establishment_id",
            "integration_id",
            "id",
            name="uq_source_raw_tenant_site_integration_id",
        ),
        schema="source",
    )
    op.create_table(
        "pos_ticket",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("establishment_id", sa.Uuid(), nullable=False),
        sa.Column("integration_id", sa.Uuid(), nullable=False),
        sa.Column("raw_landing_id", sa.Uuid(), nullable=False),
        sa.Column("provider_ticket_id", sa.Text(), nullable=False),
        sa.Column("provider_revision", sa.Text()),
        sa.Column("source_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("source_updated_at", sa.DateTime(timezone=True)),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("currency", sa.String(3)),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("completeness_grade", sa.Text(), nullable=False),
        sa.Column("completeness_reason", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "establishment_id", "integration_id", "raw_landing_id"],
            [
                "source.raw_landing.tenant_id",
                "source.raw_landing.establishment_id",
                "source.raw_landing.integration_id",
                "source.raw_landing.id",
            ],
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "establishment_id", "integration_id"],
            [
                "source.integration.tenant_id",
                "source.integration.establishment_id",
                "source.integration.id",
            ],
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "integration_id",
            "provider_ticket_id",
            "provider_revision",
            name="uq_source_pos_ticket_provider_revision",
            postgresql_nulls_not_distinct=True,
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_source_pos_ticket_tenant_id_id"),
        sa.UniqueConstraint(
            "tenant_id", "establishment_id", "id", name="uq_source_pos_ticket_tenant_site_id"
        ),
        sa.CheckConstraint(
            "completeness_grade IN ('COMPLETE','PARTIAL','UNUSABLE')",
            name="ck_source_pos_ticket_completeness",
        ),
        schema="source",
    )
    op.create_table(
        "pos_ticket_line",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("establishment_id", sa.Uuid(), nullable=False),
        sa.Column("ticket_id", sa.Uuid(), nullable=False),
        sa.Column("provider_line_id", sa.Text(), nullable=False),
        sa.Column("product_ref", sa.Text()),
        sa.Column("product_name", sa.Text()),
        sa.Column("quantity", sa.Numeric(18, 6)),
        sa.Column("unit_price", sa.Numeric(18, 6)),
        sa.Column("currency", sa.String(3)),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("source_at", sa.DateTime(timezone=True)),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completeness_grade", sa.Text(), nullable=False),
        sa.Column("completeness_reason", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "establishment_id", "ticket_id"],
            [
                "source.pos_ticket.tenant_id",
                "source.pos_ticket.establishment_id",
                "source.pos_ticket.id",
            ],
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "ticket_id",
            "provider_line_id",
            name="uq_source_pos_ticket_line_provider_id",
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_source_pos_ticket_line_tenant_id_id"),
        sa.UniqueConstraint(
            "tenant_id", "establishment_id", "id", name="uq_source_pos_ticket_line_tenant_site_id"
        ),
        sa.CheckConstraint(
            "completeness_grade IN ('COMPLETE','PARTIAL','UNUSABLE')",
            name="ck_source_pos_ticket_line_completeness",
        ),
        schema="source",
    )
    op.create_table(
        "pos_adjustment",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("establishment_id", sa.Uuid(), nullable=False),
        sa.Column("ticket_id", sa.Uuid(), nullable=False),
        sa.Column("line_id", sa.Uuid()),
        sa.Column("provider_adjustment_id", sa.Text(), nullable=False),
        sa.Column("kind", sa.Text(), nullable=False),
        sa.Column("amount", sa.Numeric(18, 6)),
        sa.Column("quantity", sa.Numeric(18, 6)),
        sa.Column("currency", sa.String(3)),
        sa.Column("source_at", sa.DateTime(timezone=True)),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completeness_grade", sa.Text(), nullable=False),
        sa.Column("completeness_reason", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "establishment_id", "ticket_id"],
            [
                "source.pos_ticket.tenant_id",
                "source.pos_ticket.establishment_id",
                "source.pos_ticket.id",
            ],
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "establishment_id", "line_id"],
            [
                "source.pos_ticket_line.tenant_id",
                "source.pos_ticket_line.establishment_id",
                "source.pos_ticket_line.id",
            ],
        ),
        sa.UniqueConstraint(
            "tenant_id",
            "ticket_id",
            "provider_adjustment_id",
            name="uq_source_pos_adjustment_provider_id",
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_source_pos_adjustment_tenant_id_id"),
        sa.UniqueConstraint(
            "tenant_id", "establishment_id", "id", name="uq_source_pos_adjustment_tenant_site_id"
        ),
        sa.CheckConstraint("kind IN ('VOID','REFUND')", name="ck_source_pos_adjustment_kind"),
        sa.CheckConstraint(
            "completeness_grade IN ('COMPLETE','PARTIAL','UNUSABLE')",
            name="ck_source_pos_adjustment_completeness",
        ),
        schema="source",
    )
    for table in (
        "integration",
        "mapping_profile",
        "raw_landing",
        "pos_ticket",
        "pos_ticket_line",
        "pos_adjustment",
    ):
        qualified = f"source.{table}"
        op.execute(f"ALTER TABLE {qualified} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {qualified} FORCE ROW LEVEL SECURITY")
        op.execute(
            f"CREATE POLICY {table}_tenant_isolation ON {qualified} "
            "USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid) "
            "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)"
        )
    op.execute(
        "CREATE FUNCTION source.reject_raw_payload_mutation() RETURNS trigger "
        "LANGUAGE plpgsql AS $$ BEGIN "
        "IF NEW.tenant_id IS DISTINCT FROM OLD.tenant_id "
        "OR NEW.establishment_id IS DISTINCT FROM OLD.establishment_id "
        "OR NEW.integration_id IS DISTINCT FROM OLD.integration_id "
        "OR NEW.mapping_profile_id IS DISTINCT FROM OLD.mapping_profile_id "
        "OR NEW.file_hash IS DISTINCT FROM OLD.file_hash "
        "OR NEW.content_hash IS DISTINCT FROM OLD.content_hash "
        "OR NEW.record_number IS DISTINCT FROM OLD.record_number "
        "OR NEW.payload IS DISTINCT FROM OLD.payload "
        "OR NEW.raw_bytes IS DISTINCT FROM OLD.raw_bytes "
        "OR NEW.provenance IS DISTINCT FROM OLD.provenance "
        "OR NEW.received_at IS DISTINCT FROM OLD.received_at THEN "
        "RAISE EXCEPTION 'raw landing payload is immutable'; END IF; RETURN NEW; END $$"
    )
    op.execute(
        "CREATE TRIGGER raw_landing_immutable BEFORE UPDATE ON source.raw_landing "
        "FOR EACH ROW EXECUTE FUNCTION source.reject_raw_payload_mutation()"
    )


def downgrade() -> None:
    for table in (
        "pos_adjustment",
        "pos_ticket_line",
        "pos_ticket",
        "raw_landing",
        "mapping_profile",
        "integration",
    ):
        op.drop_table(table, schema="source")
    op.execute("DROP FUNCTION source.reject_raw_payload_mutation()")
