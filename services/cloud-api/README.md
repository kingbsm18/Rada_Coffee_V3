# Cloud API

The Python and FastAPI cloud service lives here. Cloud responsibilities include authentication, tenancy, POS integrations, business rules, reconciliation, and analytics.

## Setup

Use Python 3.12 or newer. From this directory, create and activate a virtual environment, then install the service and development tools:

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

Invalid values fail while creating the application. Settings and `.env` contents are never logged.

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

Tests use in-process ASGI requests and do not require a database or network.

## Error status note

Error response codes follow the M0.1 envelope. HTTP status mappings for these codes are not approved by the technical design specification; the current 4xx/5xx choices are provisional and must not be treated as an approved external contract.
