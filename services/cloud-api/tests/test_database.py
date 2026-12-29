"""PostgreSQL 16 integration tests for migrations and tenant RLS."""

import asyncio
import json
import os
from collections.abc import Iterator
from decimal import Decimal
from uuid import uuid4

import httpx
import pytest
from alembic import command
from alembic.config import Config
from argon2 import PasswordHasher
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


def grant_runtime_privileges(connection, role: str) -> None:
    """Grant the runtime role its minimum privileges (re-run after schemas are recreated)."""
    for schema in SCHEMAS:
        connection.execute(text(f'GRANT USAGE ON SCHEMA {schema} TO "{role}"'))
    for schema in ("org", "identity", "source"):
        connection.execute(
            text(
                f'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA {schema} TO "{role}"'
            )
        )
    connection.execute(text(f'GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA ops TO "{role}"'))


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
        grant_runtime_privileges(connection, role)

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
    admin_engine, _, role = postgres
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
    with admin_engine.begin() as connection:
        grant_runtime_privileges(connection, role)  # schemas were recreated; restore grants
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


def test_membership_rls_and_audience_bound_login(postgres) -> None:
    """Business sessions authenticate only on Business routes; membership is tenant isolated."""
    admin_engine, app_engine, _ = postgres
    tenant_a, tenant_b, user_id, membership_id, platform_id = (
        uuid4(),
        uuid4(),
        uuid4(),
        uuid4(),
        uuid4(),
    )
    with admin_engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO org.tenant (tenant_id,name,status) "
                "VALUES (:a,'A','ACTIVE'),(:b,'B','ACTIVE')"
            ),
            {"a": tenant_a, "b": tenant_b},
        )
        connection.execute(
            text(
                'INSERT INTO identity."user" (id,email,display_name,status) '
                "VALUES (:id,'manager@example.test','Manager','ACTIVE')"
            ),
            {"id": user_id},
        )
        connection.execute(
            text(
                "INSERT INTO identity.password_credential (id,user_id,password_hash) "
                "VALUES (:id,:user,:hash)"
            ),
            {
                "id": uuid4(),
                "user": user_id,
                "hash": PasswordHasher().hash("correct horse battery staple"),
            },
        )
        connection.execute(
            text(
                "INSERT INTO identity.platform_user (id,email,display_name,status) "
                "VALUES (:id,'control@example.test','Control','ACTIVE')"
            ),
            {"id": platform_id},
        )
        connection.execute(
            text(
                "INSERT INTO identity.password_credential (id,platform_user_id,password_hash) "
                "VALUES (:id,:user,:hash)"
            ),
            {
                "id": uuid4(),
                "user": platform_id,
                "hash": PasswordHasher().hash("control password long enough"),
            },
        )
        connection.execute(
            text(
                "INSERT INTO org.membership (id,tenant_id,user_id,role_code,status) "
                "VALUES (:id,:tenant,:user,'MANAGER','ACTIVE')"
            ),
            {"id": membership_id, "tenant": tenant_a, "user": user_id},
        )

    with app_engine.begin() as connection:
        assert connection.scalar(text("SELECT count(*) FROM org.membership")) == 0
        connection.execute(
            text("SELECT set_config('app.tenant_id', :tenant, true)"), {"tenant": str(tenant_b)}
        )
        assert connection.scalar(text("SELECT count(*) FROM org.membership")) == 0
    with tenant_session(app_engine, tenant_a) as session:
        assert session.scalar(text("SELECT count(*) FROM org.membership")) == 1

    app = create_app(
        Settings(
            environment="production",
            database_url=SecretStr(app_engine.url.render_as_string(hide_password=False)),
            _env_file=None,
        )
    )

    async def exercise() -> None:
        async with app.router.lifespan_context(app):
            transport = httpx.ASGITransport(app=app)
            async with httpx.AsyncClient(
                transport=transport, base_url="https://testserver"
            ) as client:
                login = await client.post(
                    "/api/v1/business/auth/login",
                    json={
                        "email": "manager@example.test",
                        "password": "correct horse battery staple",
                        "tenant_id": str(tenant_a),
                    },
                )
                assert login.status_code == 200
                assert "rada_business" in client.cookies
                assert "rada_control" not in client.cookies
                assert (await client.get("/api/v1/business/auth/me")).status_code == 200
                assert (await client.get("/api/v1/control/auth/me")).status_code == 401
                csrf = client.cookies.get("rada_business_csrf")
                assert csrf
                assert (await client.post("/api/v1/business/auth/logout")).status_code == 403
                assert (
                    await client.post(
                        "/api/v1/business/auth/logout", headers={"x-csrf-token": csrf}
                    )
                ).status_code == 204
                assert (await client.get("/api/v1/business/auth/me")).status_code == 401
                control_login = await client.post(
                    "/api/v1/control/auth/login",
                    json={
                        "email": "control@example.test",
                        "password": "control password long enough",
                    },
                )
                assert control_login.status_code == 200
                denied = await client.post(
                    f"/api/v1/business/pos/integrations/{uuid4()}/imports",
                    content=b"{}",
                    headers={"content-type": "application/json"},
                )
                assert denied.status_code == 401

    asyncio.run(exercise())
    with admin_engine.connect() as connection:
        assert (
            connection.scalar(
                text("SELECT count(*) FROM ops.audit_event WHERE action='BUSINESS_LOGIN_SUCCESS'")
            )
            == 1
        )


def test_pos_tables_are_forced_rls_and_file_import_is_idempotent(postgres) -> None:
    """Runtime role cannot cross tenants; revisions remain append-only per provider key."""
    from rada_cloud.pos import import_file

    admin_engine, app_engine, _ = postgres
    tenant_a, tenant_b, site_a, site_b = uuid4(), uuid4(), uuid4(), uuid4()
    integration_a, integration_b, profile_a = uuid4(), uuid4(), uuid4()
    with admin_engine.begin() as connection:
        connection.execute(
            text(
                "INSERT INTO org.tenant (tenant_id,name,status) VALUES "
                "(:a,'POS A','ACTIVE'),(:b,'POS B','ACTIVE')"
            ),
            {"a": tenant_a, "b": tenant_b},
        )
        connection.execute(
            text(
                "INSERT INTO org.establishment (id,tenant_id,name,timezone,status) VALUES "
                "(:sa,:a,'Site A','UTC','ACTIVE'),(:sb,:b,'Site B','UTC','ACTIVE')"
            ),
            {"sa": site_a, "a": tenant_a, "sb": site_b, "b": tenant_b},
        )
        connection.execute(
            text(
                "INSERT INTO source.integration "
                "(id,tenant_id,establishment_id,provider_code,capabilities) VALUES "
                "(:ia,:a,:sa,'FILE','{}'),(:ib,:b,:sb,'FILE','{}')"
            ),
            {
                "ia": integration_a,
                "a": tenant_a,
                "sa": site_a,
                "ib": integration_b,
                "b": tenant_b,
                "sb": site_b,
            },
        )
        connection.execute(
            text(
                "INSERT INTO source.mapping_profile (id,tenant_id,integration_id,version,profile) "
                "VALUES (:id,:tenant,:integration,1,:profile)"
            ),
            {
                "id": profile_a,
                "tenant": tenant_a,
                "integration": integration_a,
                "profile": '{"fields":{"ticket_id":"id","revision":"revision",'
                '"created_at":"created_at","lines":"lines"},'
                '"line_fields":{"line_id":"id","quantity":"quantity",'
                '"unit_price":"unit_price"},"timezone":"UTC","currency_decimals":2,'
                '"status_mapping":{}}',
            },
        )

    with tenant_session(app_engine, tenant_a) as session:
        assert session.scalar(text("SELECT count(*) FROM source.integration")) == 1
    with tenant_session(app_engine, tenant_b) as session:
        assert session.scalar(text("SELECT count(*) FROM source.integration")) == 1
        assert (
            session.scalar(
                text("SELECT count(*) FROM source.mapping_profile WHERE tenant_id=:tenant"),
                {"tenant": tenant_a},
            )
            == 0
        )

    source = {
        "id": "provider-ticket-1",
        "revision": "1",
        "created_at": "2026-12-01T10:00:00Z",
        "lines": [{"id": "line-1", "quantity": "1", "unit_price": "22.00"}],
    }
    raw_bytes = json.dumps(source).encode()
    with tenant_session(app_engine, tenant_a) as session:
        first = import_file(
            session,
            tenant_id=tenant_a,
            integration_id=integration_a,
            filename="sample.json",
            content_type="application/json",
            data=raw_bytes,
        )
        assert first["accepted"] == 1
    with tenant_session(app_engine, tenant_a) as session:
        duplicate = import_file(
            session,
            tenant_id=tenant_a,
            integration_id=integration_a,
            filename="sample.json",
            content_type="application/json",
            data=raw_bytes,
        )
        assert duplicate["duplicate"] == 1
        revised = {**source, "revision": "2"}
        result = import_file(
            session,
            tenant_id=tenant_a,
            integration_id=integration_a,
            filename="revised.json",
            content_type="application/json",
            data=json.dumps(revised).encode(),
        )
        assert result["accepted"] == 1
        malformed_batch = [
            {
                **source,
                "id": "provider-ticket-2",
                "revision": "1",
            },
            {"id": "provider-ticket-bad", "revision": "1", "lines": []},
            {
                **source,
                "id": "provider-ticket-3",
                "revision": "1",
            },
        ]
        batch_result = import_file(
            session,
            tenant_id=tenant_a,
            integration_id=integration_a,
            filename="mixed.json",
            content_type="application/json",
            data=json.dumps(malformed_batch).encode(),
        )
        assert (batch_result["accepted"], batch_result["rejected"]) == (2, 1)
    with tenant_session(app_engine, tenant_a) as session:
        rows = session.execute(
            text(
                "SELECT provider_revision, unit_price FROM source.pos_ticket t "
                "JOIN source.pos_ticket_line l ON l.tenant_id=t.tenant_id AND l.ticket_id=t.id "
                "WHERE t.tenant_id=:tenant AND provider_ticket_id='provider-ticket-1' "
                "ORDER BY provider_revision"
            ),
            {"tenant": tenant_a},
        ).all()
        assert [row.provider_revision for row in rows] == ["1", "2"]
        assert all(row.unit_price == Decimal("22.000000") for row in rows)
        raw_counts = session.execute(
            text(
                "SELECT processing_state, count(*) FROM source.raw_landing "
                "WHERE tenant_id=:tenant GROUP BY processing_state"
            ),
            {"tenant": tenant_a},
        ).all()
        assert {row.processing_state: row.count for row in raw_counts}["REJECTED"] == 1

    with admin_engine.connect() as connection:
        state = connection.execute(
            text(
                "SELECT c.relname, c.relrowsecurity, c.relforcerowsecurity "
                "FROM pg_class c JOIN pg_namespace n ON n.oid=c.relnamespace "
                "WHERE n.nspname='source' AND c.relkind='r'"
            )
        ).all()
        assert {row.relname for row in state} == {
            "integration",
            "mapping_profile",
            "raw_landing",
            "pos_ticket",
            "pos_ticket_line",
            "pos_adjustment",
        }
        assert all(row.relrowsecurity and row.relforcerowsecurity for row in state)
