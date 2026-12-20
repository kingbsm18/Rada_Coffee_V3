"""PostgreSQL integration tests for migration and tenant RLS."""

import os
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from pydantic import SecretStr
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from rada_cloud.config import psycopg_database_url
from rada_cloud.db.session import tenant_transaction

TEST_URL = os.environ.get("RADA_TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not TEST_URL, reason="RADA_TEST_DATABASE_URL is not configured")


@pytest.fixture(scope="session")
def postgres():
    """Migrate only the explicitly supplied test database and provision test role."""
    assert TEST_URL is not None
    admin_engine = create_engine(psycopg_database_url(SecretStr(TEST_URL)))
    with admin_engine.connect() as connection:
        version = connection.scalar(text("SHOW server_version_num"))
        assert int(version) >= 160000, "PostgreSQL 16 or newer is required"
        is_superuser = connection.scalar(
            text("SELECT rolsuper FROM pg_roles WHERE rolname = current_user")
        )
        assert is_superuser, "RADA_TEST_DATABASE_URL must be a test database admin URL"

    alembic = Config("alembic.ini")
    os.environ["RADA_DATABASE_URL"] = TEST_URL
    command.downgrade(alembic, "base")
    command.upgrade(alembic, "head")

    role = f"rada_test_app_{uuid4().hex[:12]}"
    password = uuid4().hex
    with admin_engine.begin() as connection:
        connection.exec_driver_sql(f"CREATE ROLE \"{role}\" LOGIN PASSWORD '{password}'")
        connection.execute(text(f'GRANT USAGE ON SCHEMA org TO "{role}"'))
        connection.execute(
            text(f'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA org TO "{role}"')
        )

    app_url = make_url(psycopg_database_url(SecretStr(TEST_URL))).set(
        username=role, password=password
    )
    app_engine = create_engine(app_url)
    try:
        yield admin_engine, app_engine, role
    finally:
        app_engine.dispose()
        with admin_engine.begin() as connection:
            for schema in ("ops", "recon", "source", "catalog", "device", "org", "identity"):
                connection.execute(text(f"DROP SCHEMA IF EXISTS {schema} CASCADE"))
            connection.execute(text("DROP TABLE IF EXISTS alembic_version"))
            connection.execute(text('DROP ROLE IF EXISTS "' + role + '"'))
        admin_engine.dispose()


def test_migration_upgrade_downgrade_and_upgrade(postgres) -> None:
    """The fixture successfully executes downgrade base and upgrade head."""
    admin_engine, _, _ = postgres
    with admin_engine.connect() as connection:
        assert connection.scalar(text("SELECT to_regclass('org.tenant')")) == "org.tenant"
        assert (
            connection.scalar(text("SELECT to_regclass('org.establishment')"))
            == "org.establishment"
        )
        constraints = (
            connection.execute(
                text(
                    "SELECT conname FROM pg_constraint "
                    "WHERE conrelid IN ('org.tenant'::regclass, 'org.establishment'::regclass)"
                )
            )
            .scalars()
            .all()
        )
        assert {
            "pk_tenant",
            "pk_establishment",
            "uq_establishment_tenant_id_id",
            "fk_establishment_tenant_id_tenant",
        }.issubset(constraints)


def test_rls_isolation_and_application_role(postgres) -> None:
    admin_engine, app_engine, role = postgres
    tenant_a, tenant_b = uuid4(), uuid4()
    site_a, site_b = uuid4(), uuid4()
    with admin_engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO org.tenant (tenant_id, name, status) "
                "VALUES (:id, 'A', 'tenant-state-x'), (:other, 'B', 'tenant-state-y')"
            ),
            {"id": tenant_a, "other": tenant_b},
        )
        connection.execute(
            text(
                "INSERT INTO org.establishment (id, tenant_id, name, timezone, status) "
                "VALUES (:id, :tenant, 'Site A', 'UTC', 'site-state-x'), "
                "(:other, :other_tenant, 'Site B', 'UTC', 'site-state-y')"
            ),
            {"id": site_a, "tenant": tenant_a, "other": site_b, "other_tenant": tenant_b},
        )

    with app_engine.connect() as connection:
        assert (
            connection.scalar(
                text("SELECT rolsuper OR rolbypassrls FROM pg_roles WHERE rolname = :role"),
                {"role": role},
            )
            is False
        )
        assert (
            connection.scalar(
                text(
                    "SELECT relowner::regrole::text FROM pg_class "
                    "WHERE oid = 'org.tenant'::regclass"
                )
            )
            != role
        )
        connection.rollback()
    with app_engine.begin() as connection:
        assert connection.scalar(text("SELECT count(*) FROM org.tenant")) == 0
        assert connection.scalar(text("SELECT count(*) FROM org.establishment")) == 0

    with Session(app_engine) as session:
        with tenant_transaction(session, tenant_a):
            assert session.scalars(text("SELECT tenant_id FROM org.tenant")).all() == [tenant_a]
            assert session.scalars(text("SELECT tenant_id FROM org.establishment")).all() == [
                tenant_a
            ]
            assert (
                session.execute(
                    text("UPDATE org.establishment SET name = 'changed' WHERE tenant_id = :tenant"),
                    {"tenant": tenant_b},
                ).rowcount
                == 0
            )
            assert (
                session.execute(
                    text("DELETE FROM org.establishment WHERE tenant_id = :tenant"),
                    {"tenant": tenant_b},
                ).rowcount
                == 0
            )
            with pytest.raises(DBAPIError), session.begin_nested():
                session.execute(
                    text(
                        "INSERT INTO org.tenant (tenant_id, name, status) "
                        "VALUES (:id, 'blocked', 'x')"
                    ),
                    {"id": tenant_b},
                )
        assert session.scalar(text("SELECT count(*) FROM org.tenant")) == 0


def test_constraints_and_nonempty_status(postgres) -> None:
    admin_engine, _, _ = postgres
    tenant = uuid4()
    site = uuid4()
    with admin_engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO org.tenant (tenant_id, name, status) "
                "VALUES (:id, 'Tenant', 'any-nonempty-value')"
            ),
            {"id": tenant},
        )
        connection.execute(
            text(
                "INSERT INTO org.establishment (id, tenant_id, name, timezone, status) "
                "VALUES (:id, :tenant, 'Site', 'UTC', 'another-value')"
            ),
            {"id": site, "tenant": tenant},
        )
        with pytest.raises(DBAPIError), connection.begin_nested():
            connection.execute(
                text("INSERT INTO org.tenant (tenant_id, name, status) VALUES (:id, 'Empty', '')"),
                {"id": uuid4()},
            )
        with pytest.raises(DBAPIError), connection.begin_nested():
            connection.execute(
                text(
                    "INSERT INTO org.establishment (id, tenant_id, name, timezone, status) "
                    "VALUES (:id, :tenant, 'Wrong tenant', 'UTC', 'x')"
                ),
                {"id": uuid4(), "tenant": uuid4()},
            )
        with pytest.raises(DBAPIError), connection.begin_nested():
            connection.execute(
                text(
                    "INSERT INTO org.establishment (id, tenant_id, name, timezone, status) "
                    "VALUES (:id, :tenant, 'Null status', 'UTC', NULL)"
                ),
                {"id": uuid4(), "tenant": tenant},
            )
