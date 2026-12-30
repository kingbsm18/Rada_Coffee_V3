"""Edge boxes, cameras, device credentials, CV observations and sync receipts."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0004"
down_revision: str | None = "0003"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

NOW = sa.text("now()")
TENANT_POLICY = (
    "USING (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid) "
    "WITH CHECK (tenant_id = NULLIF(current_setting('app.tenant_id', true), '')::uuid)"
)


def _created_at() -> sa.Column:
    return sa.Column("created_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False)


def upgrade() -> None:
    op.create_table(
        "edge_box",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("establishment_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("runtime_version", sa.Text()),
        sa.Column("paired_at", sa.DateTime(timezone=True)),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        _created_at(),
        sa.ForeignKeyConstraint(
            ["tenant_id", "establishment_id"],
            ["org.establishment.tenant_id", "org.establishment.id"],
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_device_edge_box_tenant_id_id"),
        sa.UniqueConstraint(
            "tenant_id", "establishment_id", "id", name="uq_device_edge_box_site_id_id"
        ),
        sa.CheckConstraint("status <> ''", name="ck_device_edge_box_status_not_empty"),
        schema="device",
    )
    op.create_table(
        "credential",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("establishment_id", sa.Uuid(), nullable=False),
        sa.Column("box_id", sa.Uuid(), nullable=False),
        # PROVISIONAL: SHA-256 hex digest of the bearer token; the token is shown once.
        sa.Column("secret_ref", sa.Text(), nullable=False),
        _created_at(),
        sa.Column("expires_at", sa.DateTime(timezone=True)),
        sa.Column("revoked_at", sa.DateTime(timezone=True)),
        sa.Column("last_rotated_at", sa.DateTime(timezone=True)),
        sa.ForeignKeyConstraint(
            ["tenant_id", "establishment_id", "box_id"],
            ["device.edge_box.tenant_id", "device.edge_box.establishment_id", "device.edge_box.id"],
        ),
        sa.UniqueConstraint("secret_ref", name="uq_device_credential_secret_ref"),
        schema="device",
    )
    op.create_table(
        "camera",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("establishment_id", sa.Uuid(), nullable=False),
        sa.Column("box_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("location", sa.Text()),
        sa.Column("endpoint_secret_ref", sa.Text(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        _created_at(),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "establishment_id", "box_id"],
            ["device.edge_box.tenant_id", "device.edge_box.establishment_id", "device.edge_box.id"],
        ),
        sa.UniqueConstraint("tenant_id", "id", name="uq_device_camera_tenant_id_id"),
        sa.UniqueConstraint(
            "tenant_id", "establishment_id", "box_id", "id", name="uq_device_camera_site_box_id"
        ),
        sa.CheckConstraint("status <> ''", name="ck_device_camera_status_not_empty"),
        schema="device",
    )
    op.create_table(
        "cv_observation",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("establishment_id", sa.Uuid(), nullable=False),
        sa.Column("box_id", sa.Uuid(), nullable=False),
        sa.Column("camera_id", sa.Uuid(), nullable=False),
        sa.Column("schema_version", sa.Text(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("event_type", sa.Text(), nullable=False),
        sa.Column("cv_class", sa.Text(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("detected_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("model_version", sa.Text(), nullable=False),
        sa.Column("evidence", sa.Text()),
        sa.Column("received_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "establishment_id", "box_id"],
            ["device.edge_box.tenant_id", "device.edge_box.establishment_id", "device.edge_box.id"],
        ),
        sa.ForeignKeyConstraint(
            ["tenant_id", "establishment_id", "box_id", "camera_id"],
            [
                "device.camera.tenant_id",
                "device.camera.establishment_id",
                "device.camera.box_id",
                "device.camera.id",
            ],
        ),
        sa.UniqueConstraint("tenant_id", "box_id", "event_id", name="uq_source_cv_event_identity"),
        sa.CheckConstraint("event_type = 'HANDOVER_DETECTED'", name="ck_source_cv_event_type"),
        sa.CheckConstraint("confidence BETWEEN 0 AND 1", name="ck_source_cv_confidence"),
        sa.CheckConstraint("quantity >= 1", name="ck_source_cv_quantity"),
        schema="source",
    )
    op.create_table(
        "sync_delivery",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("tenant_id", sa.Uuid(), nullable=False),
        sa.Column("establishment_id", sa.Uuid(), nullable=False),
        sa.Column("box_id", sa.Uuid(), nullable=False),
        sa.Column("event_id", sa.Uuid(), nullable=False),
        sa.Column("batch_id", sa.Uuid()),
        sa.Column("received_at", sa.DateTime(timezone=True), server_default=NOW, nullable=False),
        sa.Column("disposition", sa.Text(), nullable=False),
        sa.ForeignKeyConstraint(
            ["tenant_id", "establishment_id", "box_id"],
            ["device.edge_box.tenant_id", "device.edge_box.establishment_id", "device.edge_box.id"],
        ),
        sa.CheckConstraint(
            "disposition IN ('accepted','duplicate','rejected')",
            name="ck_ops_sync_delivery_disposition",
        ),
        schema="ops",
    )
    op.create_index(
        "ix_source_cv_observation_pending",
        "cv_observation",
        ["tenant_id", "box_id", "received_at"],
        schema="source",
    )
    # device.edge_box and device.credential use ENABLE (not FORCE) row level security so the
    # owner-run, single-purpose lookup function below can authenticate a device before any
    # tenant context exists. The runtime role is not the owner and stays fully subject to RLS.
    for table in ("edge_box", "credential", "camera"):
        qualified = f"device.{table}"
        op.execute(f"ALTER TABLE {qualified} ENABLE ROW LEVEL SECURITY")
        if table == "camera":
            op.execute(f"ALTER TABLE {qualified} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY {table}_tenant_isolation ON {qualified} {TENANT_POLICY}")
    for qualified, name in (
        ("source.cv_observation", "cv_observation"),
        ("ops.sync_delivery", "sync_delivery"),
    ):
        op.execute(f"ALTER TABLE {qualified} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {qualified} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY {name}_tenant_isolation ON {qualified} {TENANT_POLICY}")
    op.execute(
        "CREATE FUNCTION device.authenticate_credential(p_secret_ref text) "
        "RETURNS TABLE (credential_id uuid, tenant_id uuid, establishment_id uuid, box_id uuid) "
        "LANGUAGE sql STABLE SECURITY DEFINER SET search_path = pg_catalog, pg_temp AS $$ "
        "SELECT c.id, c.tenant_id, c.establishment_id, c.box_id "
        "FROM device.credential AS c "
        "JOIN device.edge_box AS b ON b.tenant_id = c.tenant_id AND b.id = c.box_id "
        "WHERE c.secret_ref = p_secret_ref AND c.revoked_at IS NULL "
        "AND (c.expires_at IS NULL OR c.expires_at > now()) AND b.revoked_at IS NULL $$"
    )
    op.execute("REVOKE ALL ON FUNCTION device.authenticate_credential(text) FROM PUBLIC")


def downgrade() -> None:
    op.execute("DROP FUNCTION device.authenticate_credential(text)")
    op.drop_table("sync_delivery", schema="ops")
    op.drop_table("cv_observation", schema="source")
    op.drop_table("camera", schema="device")
    op.drop_table("credential", schema="device")
    op.drop_table("edge_box", schema="device")
