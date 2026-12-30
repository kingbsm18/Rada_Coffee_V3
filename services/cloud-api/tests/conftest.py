"""Shared PostgreSQL fixtures: a disposable `_test` database and a non-owner runtime role."""

import os
from collections.abc import Iterator
from uuid import uuid4

import pytest
from alembic import command
from alembic.config import Config
from pydantic import SecretStr
from sqlalchemy import Engine, create_engine, text
from sqlalchemy.engine import make_url

from rada_cloud.config import psycopg_database_url

TEST_URL = os.environ.get("RADA_TEST_DATABASE_URL")
SCHEMAS = ("identity", "org", "device", "catalog", "source", "recon", "ops")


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
    for schema in ("org", "identity", "source", "device"):
        connection.execute(
            text(
                f'GRANT SELECT, INSERT, UPDATE, DELETE ON ALL TABLES IN SCHEMA {schema} TO "{role}"'
            )
        )
    connection.execute(text(f'GRANT SELECT, INSERT ON ALL TABLES IN SCHEMA ops TO "{role}"'))
    connection.execute(
        text(f'GRANT EXECUTE ON FUNCTION device.authenticate_credential(text) TO "{role}"')
    )
    for function in ("source.webhook_target(uuid)", "source.list_poll_sources()"):
        connection.execute(text(f'GRANT EXECUTE ON FUNCTION {function} TO "{role}"'))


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
