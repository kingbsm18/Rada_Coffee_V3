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
| `RADA_DATABASE_URL` | Runtime role URL: `postgresql+psycopg://...` or `postgresql://...` | Required outside tests |
| `RADA_MIGRATION_DATABASE_URL` | Migration role URL for Alembic only | Required by Alembic |

Both URLs are Pydantic `SecretStr` values and are never logged. The application engine reads only `RADA_DATABASE_URL`; it ignores migration credentials. Alembic reads only `RADA_MIGRATION_DATABASE_URL`. Both schemes are checked and generic `postgresql://` URLs are normalized to psycopg 3. `RADA_ENV=test` allows settings-only tests to omit the runtime URL; database tests require `RADA_TEST_DATABASE_URL` explicitly.

## Provisional schema decisions

- `created_at` and `updated_at` on `org.tenant` and `org.establishment` are `TIMESTAMPTZ NOT NULL DEFAULT now()`. SQLAlchemy refreshes `updated_at` on ORM updates; there is no trigger.
- Both `status` columns are `TEXT NOT NULL CHECK (status <> '')`, with no default or enumerated values. Tenant account-state and establishment operational-state vocabularies remain undefined; test values are arbitrary non-empty strings.
- `org.tenant.tenant_id` is the root primary key. `org.establishment` has UUID `id` primary key, a required tenant foreign key, and the full `UNIQUE (tenant_id, id)` parent key.
- Migration 0001 creates the seven namespaces listed in technical design §3.1 (`identity`, `org`, `device`, `catalog`, `source`, `recon`, `ops`). Migration 0002 adds identity, membership and audit entities; proposed §4.7 `control` and `release` schemas are not initialized.
- PostgreSQL 16 is the supported baseline because later schema work may use `NULLS NOT DISTINCT`; these initial tables have no nullable unique constraints.
- The runtime role is provisioned separately from the migration role. The migration role owns the schema and tables. Outside `RADA_ENV=test/local`, startup checks that the connected runtime role is not a superuser, has no `BYPASSRLS`, and does not own `org.tenant`. Migration credentials must not be used by the application.
- RLS is enabled and forced on both tenant-owned tables. `tenant_transaction` sets transaction-local `app.tenant_id` with bound `set_config` arguments; missing context exposes no rows.
- `identity.user` identifies Business users globally; `identity.platform_user` is a separate unscoped Control identity. A shared password-credential table references exactly one identity kind. Only `org.membership` and tenant audit events carry tenant scope; platform identities and opaque sessions have no RLS bypass.
- Business login requires a tenant selector because membership lookup is RLS protected. The selector is checked against the membership table before session creation; protected requests derive tenant scope only from the verified server-side session.
- Initial sessions use audience-specific cookies (`rada_business`, `rada_control`), a 30-minute idle expiry and 12-hour absolute expiry. These values and cookie paths are provisional implementation defaults.
- Login backoff is process-local with exponential delay up to five minutes. It requires shared coordination before running multiple API workers.
- `identity.session` stores a SHA-256 digest of the 32-byte random cookie token and a digest of a separate CSRF token. Session cleanup/expiry retention is not automated.
- `ops.audit_event` is append-only via a database trigger. Tenant rows require matching transaction-local tenant context; platform events have a null tenant scope.

## Database setup and migrations

Run setup in this order from `services/cloud-api`. Export credentials before starting Compose; the Compose file has no credential defaults. The Compose PostgreSQL user is the migration role and owns schema/table creation:

```bash
export RADA_PG_DATABASE=rada_coffee
export RADA_PG_MIGRATION_USER=rada_migration
export RADA_PG_MIGRATION_PASSWORD='local-only-password'
docker compose -f ../../infrastructure/docker/compose.yml up -d
export RADA_ENV=local
export RADA_MIGRATION_DATABASE_URL='postgresql+psycopg://rada_migration:local-only-password@127.0.0.1:5432/rada_coffee'
alembic upgrade head
export RADA_PG_RUNTIME_USER=rada_runtime
export RADA_PG_RUNTIME_PASSWORD='separate-local-runtime-password'
psql "$RADA_MIGRATION_DATABASE_URL" \
  -v migration_role="$RADA_PG_MIGRATION_USER" \
  -v runtime_role="$RADA_PG_RUNTIME_USER" \
  -v runtime_password="$RADA_PG_RUNTIME_PASSWORD" \
  -f ../../infrastructure/scripts/create-runtime-role.sql
export RADA_DATABASE_URL="postgresql+psycopg://$RADA_PG_RUNTIME_USER:$RADA_PG_RUNTIME_PASSWORD@127.0.0.1:5432/$RADA_PG_DATABASE"
```

The SQL script creates a login role with no superuser, database-creation, role-creation, or RLS-bypass privileges. It grants schema `USAGE`, current organization-table DML, and future-table DML through migration-role default privileges; it does not grant `TRUNCATE` or DDL. Request handlers use only the runtime URL. Use `tenant_transaction(session, tenant_uuid)` or `tenant_session(engine, tenant_uuid)` for each tenant-scoped unit of work.

## Database tests

Set `RADA_TEST_DATABASE_URL` to a disposable PostgreSQL 16 test database accessible by a database administrator. The integration fixture downgrades and upgrades that database, creates a temporary non-owner application role, and drops its test schema/role at teardown. It never selects a database from the normal application URL. CI supplies an isolated PostgreSQL 16 service database.

```bash
export RADA_TEST_DATABASE_URL='postgresql+psycopg://postgres:password@127.0.0.1:5432/rada_test'
RADA_ENV=test pytest -q
```

For direct lifecycle validation, set `RADA_MIGRATION_DATABASE_URL` to a disposable migration-role URL and run `alembic downgrade base` followed by `alembic upgrade head`.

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

### Identity bootstrap

After migration 0002 and runtime-role setup, create the first Control operator with:

```bash
python -m rada_cloud.bootstrap
```

Set `RADA_BOOTSTRAP_EMAIL` and `RADA_BOOTSTRAP_PASSWORD` to provide values non-interactively; absent values are prompted with the password hidden. There is no default password. The initial password must be at least 12 characters.

### Provisional decisions

- M1.3 POS file import details are provisional because POS schemas and integration workflow in TD19–TD30/P20–P27 remain proposed. This implementation uses tenant-owned `source.*` tables, CSV/JSON request bodies, a 10 MiB limit, and provider ticket revision deduplication with PostgreSQL `NULLS NOT DISTINCT`.
- Mapping profiles use strict declarative field paths, timezone, currency decimal precision, status mapping, and product mapping. `money_representation` is `MAJOR` by default or `MINOR` for integer minor-unit providers. Unknown input record fields are ignored; profile keys outside the supported schema are rejected. The file connector does not infer provider-specific refund or void behavior.
- The Business import endpoint is `POST /api/v1/business/pos/integrations/{integration_id}/imports`; CSV or JSON is sent as the request body and the filename is supplied in `X-Filename`. These route and transport choices are provisional.

## Edge device ingestion (M1.4)

`POST /api/edge/v1/events` (TD12 namespace) accepts batches of TD17 CV events from an authenticated Edge box. Every event is validated, checked against the box's own tenant, site, box and registered cameras, deduplicated on `(tenant_id, box_id, event_id)`, committed, and only then receipted. Per-event outcomes are `accepted`, `duplicate` or `rejected`. A partial batch commits its valid events; it is never all-or-nothing.

Provision and revoke boxes with the operator CLI (runtime database URL, tenant given explicitly). The device token is printed once and only its SHA-256 digest is stored:

```bash
python -m rada_cloud.devices provision-box --tenant <uuid> --establishment <uuid> --camera counter --camera bar
python -m rada_cloud.devices revoke-box --tenant <uuid> --box <uuid>
```

Provisional decisions (the spec marks these PROPOSED or UNRESOLVED; none is an approval):

- **Credential mechanism:** opaque bearer token (`Authorization: Bearer rdc_...`), stored as a digest in `device.credential.secret_ref`. No expiry or rotation flow yet.
- **Credential lookup:** `device.authenticate_credential(text)` is a narrow `SECURITY DEFINER` function so a device can be authenticated before any tenant context exists. `device.edge_box` and `device.credential` therefore use `ENABLE` (not `FORCE`) row level security; the runtime role is not the owner and remains fully subject to RLS. The runtime role needs `EXECUTE` on the function (`infrastructure/scripts/create-runtime-role.sql` grants it).
- **Envelope:** `{"batch_id": <uuid, optional>, "events": [...]}`; receipt `{"batch_id", "results": [{"index", "event_id", "outcome", "reason"?}]}`.
- **Rejection reasons:** `SCHEMA_INVALID`, `UNSUPPORTED_SCHEMA_VERSION`, `IDENTITY_MISMATCH`, `UNKNOWN_CAMERA`. Which missing attributes become `DATA_INCOMPLETE` instead of rejections is still UNRESOLVED and not decided here.
- **Limits:** 500 events and 1 MiB per request (`413` above that). No rate limiting yet.
- **Status values:** boxes and cameras use `ACTIVE`, and `REVOKED` for revoked boxes, with only a non-empty check in the database.
- **Not built:** pairing/registration (TD13), config, heartbeat, commands, snapshots, the SuperAdmin UI for devices.

## POS inbound: webhooks and polling (M1.5)

All POS data goes through the same raw landing, mapping profile and normalization as file import.
Onboard a POS with the operator CLI (runtime database URL, explicit tenant):

```bash
python -m rada_cloud.pos_admin create-integration --tenant <uuid> --establishment <uuid> --provider <code> --profile profile.json
# push: the provider calls POST /api/v1/pos/webhooks/<integration_id>
python -m rada_cloud.pos_admin add-webhook --tenant <uuid> --integration <uuid> --secret-ref env:RADA_SECRET_ACME [--items-path data.orders]
# pull
python -m rada_cloud.pos_admin add-poll --tenant <uuid> --integration <uuid> --url https://... --secret-ref env:RADA_SECRET_ACME_API \
    --items-path orders --cursor-param after --cursor-path next --interval 60
python -m rada_cloud.pos_admin run-poller --loop
```

Provisional decisions (not approvals):

- **Webhook signature:** `X-Rada-Signature: sha256=<hex HMAC-SHA256 of the raw body>`. A real provider with its own signature scheme (or a timestamped one) needs its own verifier. Identical replays are no-ops; there is no timestamp window.
- **Secrets:** only `env:RADA_SECRET_*` references are stored. A secrets manager is not decided.
- **Polling:** one GET per page with an optional cursor, bearer auth, no redirects. In production the URL must be https and resolve to public addresses (checked before the request; DNS rebinding is not defended against). Run a single poller process.
- **Audit:** `POS_WEBHOOK_IMPORT` / `POS_POLL_IMPORT` carry counts only.
- **Real providers:** none has been integrated or tested. Each needs its documentation and a real sample export before its mapping can be trusted.
