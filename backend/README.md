# BriefReady Backend (Brieflytics)

FastAPI + Async SQLAlchemy 2.0 + PostgreSQL backend for **BriefReady**, converting unstructured client project requests into evidence-backed project briefs, deliverables checklists, prioritized client questions, alignment portals, scope intelligence, and Statement of Work drafts.

## Architecture

Layered modular architecture under `backend/app/`:
- `api/v1/endpoints/`: HTTP route handlers, request/response validation, rate-limit dependencies.
- `services/`: Business logic, ownership enforcement, AI extraction orchestration, and output generation.
- `repositories/`: Async SQLAlchemy 2.0 data-access layer.
- `models/`: 11 PostgreSQL ORM entities with UUID primary keys, timezone-aware timestamps, and check constraints.
- `schemas/`: Pydantic v2 request/response contracts.
- `core/`: Settings (`config.py`), JWT/bcrypt (`security.py`), sliding-window rate limiting (`rate_limit.py`), structured JSON logging (`logging.py`), and centralized exception handlers (`exceptions.py`).
- `utils/`: Deterministic source-excerpt verification and vague-expression ambiguity detection (`evidence.py`).

## Technology Stack

- **Python 3.12+** (tested on Python 3.14)
- **FastAPI** & **Uvicorn**
- **Pydantic v2** & **pydantic-settings**
- **SQLAlchemy 2.0 (Async)** + **asyncpg** + **PostgreSQL**
- **Alembic** for schema migrations
- **Pytest** + **httpx** for automated testing

## Installation & Setup

1. **Navigate to the backend directory and create a virtual environment:**
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
2. **Install dependencies:**
   ```powershell
   pip install -r requirements.txt
   ```
3. **Configure environment variables:**
   ```powershell
   copy .env.example .env
   ```
   Update `DATABASE_URL`, `SECRET_KEY`, `AI_API_KEY`, `AI_MODEL`, and `FRONTEND_URL` in `.env`. Never commit `.env`.

## Environment Variables

| Variable | Description | Default / Example |
| --- | --- | --- |
| `DATABASE_URL` | Async PostgreSQL connection string | `postgresql+asyncpg://postgres:postgres@localhost:5432/briefready` |
| `SECRET_KEY` | JWT signing secret | Required in production |
| `JWT_ALGORITHM` | JWT algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token TTL | `60` |
| `AI_API_KEY` | LLM provider API key | Required for live AI extraction |
| `AI_MODEL` | LLM model identifier | `gemini-2.5-flash` |
| `AI_API_BASE_URL` | OpenAI-compatible API base URL | `https://generativelanguage.googleapis.com/v1beta/openai` |
| `AI_TIMEOUT_SECONDS` | HTTP timeout per LLM call | `30.0` |
| `AI_MAX_RETRIES` | Retries on transient 429/5xx/timeouts | `2` |
| `AI_RATE_LIMIT_REQUESTS` | Max AI calls per window per user | `10` |
| `AI_RATE_LIMIT_WINDOW_SECONDS` | Rate-limit sliding window (seconds) | `60` |
| `FRONTEND_URL` | Primary frontend origin for CORS | `http://localhost:5173` |
| `CORS_ORIGINS` | Comma-separated extra CORS origins | `https://briefready.example.com` |
| `MAX_REQUEST_BODY_BYTES` | Request payload size limit | `1048576` (1 MB) |

## Database & Migrations

```powershell
# Apply migrations to PostgreSQL
alembic upgrade head

# Rollback one migration
alembic downgrade -1
```

## Judge Demo Account Provisioning

Set `DEMO_USER_EMAIL` and `DEMO_USER_PASSWORD` in `.env` (or Render environment variables), then run the idempotent provisioning command from `backend/`:

```powershell
python -m app.utils.seed_demo
```

This safely provisions the demo user (with a bcrypt password hash) and one sample BriefReady project without creating duplicates or modifying existing users.

## Running the Server

```powershell
uvicorn app.main:app --reload
```
- **Health Check**: `GET http://localhost:8000/health`
- **Swagger UI**: `http://localhost:8000/docs`
- **ReDoc**: `http://localhost:8000/redoc`

## Running Tests

From the repository root (`Brieflytics/`):

```powershell
$env:PYTHONPATH="backend"
backend\.venv\Scripts\python.exe -m pytest backend\tests -v
```

## Frontend Integration

See [FRONTEND_INTEGRATION.md](FRONTEND_INTEGRATION.md) for the full API contract, auth header flow, error format, and frontend-to-backend field reconciliation table.

## Deployment

- **Docker**: Build and run using `backend/Dockerfile` (`alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}`).
- **PaaS (Render / Railway / Heroku)**: `backend/Procfile` is included and runs migrations before starting Uvicorn.
