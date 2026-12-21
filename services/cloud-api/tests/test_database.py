"""PostgreSQL 16 integration tests for migrations and tenant RLS."""

import asyncio
import os
from collections.abc import Iterator
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from pydantic import SecretStr
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import DBAPIError
from sqlalchemy.orm import Session

from rada_cloud.config import Settings, psycopg_database_url
from rada_cloud.db.session import tenant_session, tenant_transaction, verify_runtime_role
from rada_cloud.main import create_app

TEST_URL = os.environ.get("RADA_TEST_DATABASE_URL")
SCHEMAS = ("identity", "org", "device", "catalog", "source", "recon", "ops")
pytestmark = pytest.mark.skipif(not TEST_URL, reason="RADA_TEST_DATABASE_URL is not configured")


def run_migration(database_url: str, direction: str, revision: str) -> None:
    """Pass a disposable DB URL to Alembic without changing process environment."""
    alembic = Config("alembic.ini")
    alembic.attributes["migration_database_url"] = database_url
    if direction == "upgrade":
        command.upgrade(alembic, revision)
    else:
        command.downgrade(alembic, revision)


@pytest.fixture(scope="session")
def postgres() -> Iterator[tuple[Engine, Engine, str]]:
    """Use only a named test database and provision a non-owner runtime role."""
    assert TEST_URL is not None
    database_name = make_url(TEST_URL).database
    if database_name is None or not database_name.endswith("_test"):
        pytest.fail(
            "RADA_TEST_DATABASE_URL must name a database ending in '_test'; no DDL was run",
            pytrace=False,
        )

    normalized_url = psycopg_database_url(SecretStr(TEST_URL))
    admin_engine = create_engine(normalized_url)
    with admin_engine.connect() as connection:
        version = connection.scalar(text("SHOW server_version_num"))
        assert int(version) >= 160000, "PostgreSQL 16 or newer is required"
        is_superuser = connection.scalar(
            text("SELECT rolsuper FROM pg_roles WHERE rolname = current_user")
        )
        assert is_superuser, "RADA_TEST_DATABASE_URL must be a test database admin URL"

    run_migration(TEST_URL, "downgrade", "base")
    run_migration(TEST_URL, "upgrade", "head")

    role = f"rada_test_app_{uuid4().hex[:12]}"
    password = uuid4().hex
    with admin_engine.begin() as connection:
        connection.exec_driver_sql(f"CREATE ROLE \"{role}\" LOGIN PASSWORD '{password}'")
        for schema in SCHEMAS:
            connection.execute(text(f'GRANT USAGE ON SCHEMA {schema} TO "{role}"'))
        connection.execute(
            text(f'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA org TO "{role}"')
        )

    app_url = make_url(normalized_url).set(username=role, password=password)
    app_engine = create_engine(app_url, pool_size=1, max_overflow=0)
    try:
        yield admin_engine, app_engine, role
    finally:
        app_engine.dispose()
        with admin_engine.begin() as connection:
            for schema in reversed(SCHEMAS):
                connection.execute(text(f"DROP SCHEMA IF EXISTS {schema} CASCADE"))
            connection.execute(text("DROP TABLE IF EXISTS alembic_version"))
            connection.execute(text(f'DROP ROLE IF EXISTS "{role}"'))
        admin_engine.dispose()


def test_migration_lifecycle_upgrade_insert_downgrade_and_reupgrade(postgres) -> None:
    """Upgrade, persist rows, downgrade all schemas, then recreate the schema."""
    admin_engine, _, _ = postgres
    tenant_id = uuid4()
    site_id = uuid4()
    run_migration(TEST_URL, "upgrade", "head")
    with admin_engine.begin() as connection:
        connection.execute(
            text("INSERT INTO org.tenant (tenant_id, name, status) VALUES (:id, 'Lifecycle', 'x')"),
            {"id": tenant_id},
        )
        connection.execute(
            text(
                "INSERT INTO org.establishment (id, tenant_id, name, timezone, status) "
                "VALUES (:id, :tenant, 'Lifecycle site', 'UTC', 'y')"
            ),
            {"id": site_id, "tenant": tenant_id},
        )

    run_migration(TEST_URL, "downgrade", "base")
    with admin_engine.connect() as connection:
        assert all(
            connection.scalar(text("SELECT to_regnamespace(:schema)"), {"schema": schema}) is None
            for schema in SCHEMAS
        )

    run_migration(TEST_URL, "upgrade", "head")
    with admin_engine.connect() as connection:
        assert connection.scalar(text("SELECT to_regclass('org.tenant')")) == "org.tenant"
        assert connection.scalar(text("SELECT count(*) FROM org.tenant")) == 0


def test_migration_has_expected_tables_and_full_parent_key(postgres) -> None:
    admin_engine, _, _ = postgres
    with admin_engine.connect() as connection:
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


def test_runtime_role_rls_context_and_privileges(postgres) -> None:
    """All tenant access/security assertions run using the non-owner role."""
    admin_engine, app_engine, role = postgres
    tenant_a, tenant_b = uuid4(), uuid4()
    site_a, site_b = uuid4(), uuid4()
    with admin_engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO org.tenant (tenant_id, name, status) "
                "VALUES (:id, 'A', 'any-a'), (:other, 'B', 'any-b')"
            ),
            {"id": tenant_a, "other": tenant_b},
        )
        connection.execute(
            text(
                "INSERT INTO org.establishment (id, tenant_id, name, timezone, status) "
                "VALUES (:id, :tenant, 'Site A', 'UTC', 'any-a'), "
                "(:other, :other_tenant, 'Site B', 'UTC', 'any-b')"
            ),
            {"id": site_a, "tenant": tenant_a, "other": site_b, "other_tenant": tenant_b},
        )

    verify_runtime_role(app_engine)
    with pytest.raises(RuntimeError, match="must not be superuser"):
        verify_runtime_role(admin_engine)

    async def start_app(engine_url: str) -> None:
        app = create_app(
            Settings(
                environment="production",
                database_url=SecretStr(engine_url),
                _env_file=None,
            )
        )
        async with app.router.lifespan_context(app):
            pass

    asyncio.run(start_app(app_engine.url.render_as_string(hide_password=False)))
    with pytest.raises(RuntimeError, match="must not be superuser"):
        asyncio.run(start_app(admin_engine.url.render_as_string(hide_password=False)))

    with app_engine.connect() as connection:
        role_flags = connection.execute(
            text("SELECT rolsuper, rolbypassrls FROM pg_roles WHERE rolname = current_user")
        ).one()
        assert role_flags.rolsuper is False
        assert role_flags.rolbypassrls is False
        rls_flags = connection.execute(
            text(
                "SELECT relrowsecurity, relforcerowsecurity FROM pg_class "
                "WHERE oid IN ('org.tenant'::regclass, 'org.establishment'::regclass)"
            )
        ).all()
        assert len(rls_flags) == 2
        assert all(row.relrowsecurity and row.relforcerowsecurity for row in rls_flags)
        owners = (
            connection.execute(
                text(
                    "SELECT relowner::regrole::text FROM pg_class "
                    "WHERE oid IN ('org.tenant'::regclass, 'org.establishment'::regclass)"
                )
            )
            .scalars()
            .all()
        )
        assert len(owners) == 2
        assert all(owner != role for owner in owners)

    with app_engine.begin() as connection:
        assert connection.scalar(text("SELECT count(*) FROM org.tenant")) == 0
        assert connection.scalar(text("SELECT count(*) FROM org.establishment")) == 0

    with tenant_session(app_engine, tenant_a) as session:
        assert session.scalars(text("SELECT tenant_id FROM org.tenant")).all() == [tenant_a]
        assert session.scalars(text("SELECT tenant_id FROM org.establishment")).all() == [tenant_a]
        assert (
            session.execute(
                text("UPDATE org.establishment SET name = 'hidden' WHERE tenant_id = :tenant"),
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
                    "INSERT INTO org.establishment (id, tenant_id, name, timezone, status) "
                    "VALUES (:id, :tenant, 'Rejected', 'UTC', 'any')"
                ),
                {"id": uuid4(), "tenant": tenant_b},
            )

    # A committed SET LOCAL must not survive reuse of the same pooled backend.
    with app_engine.connect() as connection:
        with connection.begin():
            backend_pid = connection.scalar(text("SELECT pg_backend_pid()"))
            connection.execute(
                text("SELECT set_config('app.tenant_id', :tenant, true)"),
                {"tenant": str(tenant_a)},
            )
            assert connection.scalar(text("SELECT count(*) FROM org.tenant")) == 1
    with app_engine.connect() as connection:
        with connection.begin():
            assert connection.scalar(text("SELECT pg_backend_pid()")) == backend_pid
            assert connection.scalar(text("SELECT count(*) FROM org.tenant")) == 0

    for schema in SCHEMAS:
        with app_engine.begin() as connection, pytest.raises(DBAPIError):
            with connection.begin_nested():
                connection.execute(text(f"CREATE TABLE {schema}.runtime_denied (id int)"))
    denied_statements = (
        "CREATE SCHEMA runtime_denied",
        "ALTER TABLE org.tenant ADD COLUMN runtime_denied integer",
        "DROP TABLE org.tenant",
        "TRUNCATE TABLE org.tenant",
        "ALTER TABLE org.tenant DISABLE ROW LEVEL SECURITY",
    )
    for statement in denied_statements:
        with app_engine.begin() as connection, pytest.raises(DBAPIError):
            with connection.begin_nested():
                connection.execute(text(statement))


def test_tenant_transaction_rejects_used_session(postgres) -> None:
    """A prior query is rejected clearly; a fresh helper session sets context."""
    _, app_engine, _ = postgres
    tenant_id = uuid4()
    with Session(app_engine) as session:
        session.execute(text("SELECT 1"))
        with pytest.raises(
            RuntimeError,
            match="tenant_transaction requires a session with no active transaction",
        ):
            with tenant_transaction(session, tenant_id):
                pass
        session.rollback()

    with tenant_session(app_engine, tenant_id) as session:
        assert session.scalar(text("SELECT count(*) FROM org.tenant")) == 0
