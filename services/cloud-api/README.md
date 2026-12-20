# Cloud API

The Python and FastAPI cloud service lives here. Cloud responsibilities include authentication, tenancy, POS integrations, business rules, reconciliation, and analytics.

## Setup

Use Python 3.12. SQLAlchemy uses synchronous sessions because this initial API foundation has no async database workload; synchronous transaction boundaries make tenant context and commit/rollback behavior explicit. From this directory, create and activate a virtual environment, then install the service and development tools:

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Copy `.env.example` to `.env` when local overrides are useful. The service reads only these settings:

| Variable | Values | Default |
|---|---|---|
| `RADA_ENV` | `local`, `test`, `production` | `local` |
| `RADA_LOG_LEVEL` | `DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL` | `INFO` |
| `RADA_DATABASE_URL` | `postgresql+psycopg://...` or `postgresql://...` | Required outside tests |

Invalid values fail during settings validation. The database URL is held as a Pydantic `SecretStr`, its scheme is checked, and it is never logged. `RADA_ENV=test` allows settings-only tests to omit it; database tests require `RADA_TEST_DATABASE_URL` explicitly.

## Provisional schema decisions

- `created_at` and `updated_at` on `org.tenant` and `org.establishment` are `TIMESTAMPTZ NOT NULL DEFAULT now()`. SQLAlchemy refreshes `updated_at` on ORM updates; there is no trigger.
- Both `status` columns are `TEXT NOT NULL CHECK (status <> '')`, with no default or enumerated values. Tenant account-state and establishment operational-state vocabularies remain undefined; test values are arbitrary non-empty strings.
- `org.tenant.tenant_id` is the root primary key. `org.establishment` has UUID `id` primary key, a required tenant foreign key, and the full `UNIQUE (tenant_id, id)` parent key.
- Migration 0001 creates the seven namespaces listed in technical design §3.1 (`identity`, `org`, `device`, `catalog`, `source`, `recon`, `ops`). Only the two requested `org` entities have tables/models; proposed §4.7 `control` and `release` schemas are not initialized.
- PostgreSQL 16 is the supported baseline because later schema work may use `NULLS NOT DISTINCT`; these initial tables have no nullable unique constraints.
- The runtime role is provisioned separately from the migration role. The migration role owns the schema and tables. The runtime role must not be a superuser, table owner, or have `BYPASSRLS`; grant it schema `USAGE` and only required table DML. Migration credentials must not be used by the application.
- RLS is enabled and forced on both tenant-owned tables. `tenant_transaction` sets transaction-local `app.tenant_id` with bound `set_config` arguments; missing context exposes no rows.

## Database setup and migrations

Export credentials before starting Compose; the Compose file has no credential defaults:

```bash
export RADA_PG_DATABASE=rada_coffee
export RADA_PG_MIGRATION_USER=rada_migration
export RADA_PG_MIGRATION_PASSWORD='local-only-password'
docker compose -f ../../infrastructure/docker/compose.yml up -d
export RADA_ENV=local
export RADA_DATABASE_URL='postgresql+psycopg://rada_migration:local-only-password@127.0.0.1:5432/rada_coffee'
alembic upgrade head
```

Provision the runtime role separately, then grant schema `USAGE` and required table privileges. It must not own tables or receive `BYPASSRLS`. Request handlers must never use migration credentials. Use `tenant_transaction(session, tenant_uuid)` for every tenant-scoped unit of work.

## Database tests

Set `RADA_TEST_DATABASE_URL` to a disposable PostgreSQL 16 test database accessible by a database administrator. The integration fixture downgrades and upgrades that database, creates a temporary non-owner application role, and drops its test schema/role at teardown. It never selects a database from the normal application URL. CI supplies an isolated PostgreSQL 16 service database.

```bash
export RADA_TEST_DATABASE_URL='postgresql+psycopg://postgres:password@127.0.0.1:5432/rada_test'
RADA_ENV=test pytest -q
```

For direct lifecycle validation, set `RADA_DATABASE_URL` to a disposable migration-role URL and run `alembic downgrade base` followed by `alembic upgrade head`.

## Run

```bash
uvicorn rada_cloud.main:app --reload --no-access-log --log-level warning
curl -i http://127.0.0.1:8000/health
```

The initial health response is `{"status":"ok"}`. Every HTTP response includes `X-Request-ID`; valid caller IDs are propagated and other values are replaced.

## Test and lint

```bash
pytest -q
ruff check .
ruff format --check .
```

API tests use in-process ASGI requests; database integration tests require PostgreSQL 16 through `RADA_TEST_DATABASE_URL`.

## Error status note

Error response codes follow the M0.1 envelope. HTTP status mappings for these codes are not approved by the technical design specification; the current 4xx/5xx choices are provisional and must not be treated as an approved external contract.
