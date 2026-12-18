# Thrombosis Copilot — Deployment Contract
**Document Status:** Active Deployment Handoff Specification (Docker-Independent Development + Container-Ready Runtime)
**Date:** 18 December 2026
**Project Status:** Non-clinical research prototype — **NOT** validated for patient care.

---

## 1. Purpose & Ownership Boundary

This document defines the runtime, environment, database, networking, security, and verification contract between application development and future containerization / deployment contributors.

- **Current development mode:** Docker-independent Python execution with explicit PostgreSQL + `pgvector` dependency.
- **Legacy / unverified container artifacts in repository:**
  - `docker-compose.yml` is a **legacy/unmaintained placeholder** retained for reference only; it is not supported or used by the current development team.
  - `backend/Dockerfile` is an **unverified packaging stub**, not a verified production image.
  - **Future containerization and orchestration ownership belongs to the separate deployment contributor**, who must conform to this contract.

---

## 2. Runtime, Database & Extension Requirements

| Component | Required Version / Constraint | Notes |
|---|---|---|
| **Python Runtime** | Python **`3.12`** (verified on `3.12.16`) | Exact dependency versions pinned in `backend/requirements.txt`. |
| **PostgreSQL Server** | **PostgreSQL `16` (or compatible `>= 16`)** | Required for `UUID`, `JSONB`, `TIMESTAMPTZ`, and transactional audit DDL. |
| **`pgvector` Extension** | **`>= 0.8.2`** (tested target baseline `0.8.7`; `1.0.0` excluded) | Must appear in `pg_available_extensions`; enforced when `TC_REQUIRE_PGVECTOR=true`. |

---

## 3. Prohibited Container Image Contents

Container images built for Thrombosis Copilot **MUST NEVER** embed or bake in:

1. **Secrets or credentials** (database passwords, API tokens, signing keys, TLS private keys, `.env` files).
2. **Real or suspected patient data (PHI/PII)**.
3. **Model weights** (open-source or fine-tuned checkpoints must live in external storage or a dedicated inference service).
4. **Environment-specific database URLs** or hardcoded internal hostnames (e.g., `@db:5432`).

---

## 4. Environment Variables Reference

All runtime behaviour is configured via `TC_`-prefixed environment variables (also templated in `.env.example` with non-secret defaults):

| Variable | Default | Required in Deploy | Description |
|---|---|---|---|
| `TC_APP_NAME` | `"Thrombosis Copilot"` | Optional | Application service name exposed in metadata and health endpoints. |
| `TC_APP_VERSION` | `"0.1.0"` | Optional | Application version identifier reported by `/`, `/health`, `/ready`, and audit metadata. |
| `TC_RESEARCH_NOTICE` | `"Research prototype only. Not intended for clinical use or autonomous prescribing."` | Optional | Non-clinical research disclaimer emitted by service responses. |
| `TC_ENVIRONMENT` | `"development"` | Recommended | Deployment environment label (`development`, `ci`, `staging`, etc.). |
| `TC_HOST` | `"127.0.0.1"` | Yes (`0.0.0.0` in container) | Network bind address for ASGI server (`uvicorn`). |
| `TC_PORT` | `8000` | Optional (`1–65535`) | TCP listening port for FastAPI HTTP server. |
| `TC_LOG_LEVEL` | `"INFO"` | Optional | Application stdout log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`). |
| `TC_LOG_FORMAT` | `"json"` | Optional | Stdout log format (`json` single-line structured logs or `text`). |
| `TC_DATABASE_URL` | `None` | **Yes** (for DB/readiness) | SQLAlchemy / psycopg v3 URL (`postgresql+psycopg://...` or `postgresql://...`). |
| `TC_DATABASE_ECHO` | `false` | Optional | Enables SQLAlchemy SQL echo when `true` (keep `false` in deployed envs). |
| `TC_DATABASE_POOL_PRE_PING` | `true` | Optional | Enables connection pool liveness pre-ping. |
| `TC_DATABASE_CONNECT_TIMEOUT_SECONDS` | `5` | Optional (`1–60`) | PostgreSQL connection timeout seconds. |
| `TC_REQUIRE_PGVECTOR` | `false` (`true` in CI/`.env.example`) | Yes (`true` target) | Enforces `vector` extension (`>=0.8.2`, `<1.0.0`) during both Alembic migration (`0001`) and live `GET /ready` (`pg_extension`). |
| `TC_LLM_PROVIDER_ID` | `"mock"` | Explicit | LLM gateway identifier (`mock` in current research phase). |
| `TC_LLM_MODEL_ID` | `"mock-non-clinical-v0"` | Explicit | Model identifier stamped onto audit & version manifests. |
| `TC_LLM_MODEL_REVISION` | `"local-mock"` | Explicit | Model revision/checksum identifier. |
| `TC_LLM_PROMPT_VERSION` | `"0.0.0-placeholder"` | Explicit | Prompt version stamped onto audit events. |
| `TC_LLM_API_BASE_URL` | `None` | Future external server | Base HTTP(S) URL for future containerised/networked model inference server. |
| `TC_LLM_TIMEOUT_SECONDS` | `30` | Optional (`1–300`) | Timeout for external model provider calls once implemented. |
| `TC_RULES_VERSION` | `"0.0.0-placeholder"` | Explicit | Ruleset version identifier. |
| `TC_CORPUS_VERSION` | `"0.0.0-placeholder"` | Explicit | Evidence corpus version identifier. |
| `TC_VERIFIER_VERSION` | `"0.0.0-placeholder"` | Explicit | Claim verifier version identifier. |
| `TC_ENABLE_MOCK_PIPELINE_ONLY` | `true` | Safety gate | Must remain `true` until Phase 2B+ / clinician sign-off. |
| `TC_ENABLE_LICENSED_CORPUS_RETRIEVAL` | `false` | Optional | When `true`, wires `LicensedCorpusRetriever` (strictly excluding `pending_human_verification` sources) instead of `MockEvidenceRetriever`. |
| `TC_ENABLE_DATABASE_READINESS_CHECK` | `true` | Optional | Controls whether `GET /ready` checks live DB connectivity, Alembic head, and `pgvector`. |
| `TC_ENABLE_CLINICAL_RULES_EXECUTION` | `false` | Safety gate | Must remain `false` until clinician-approved rules exist. |
| `TC_ENABLE_EXTERNAL_LLM_CALLS` | `false` | Safety gate | Blocks external model calls until synthetic/privacy gates authorize. |

---

## 5. Clean-Checkout Install, Migration, Test & Startup Commands

1. **Install pinned dependencies (inside Python `3.12` virtual environment):**
   ```bash
   python -m venv backend/.venv
   # Windows PowerShell: backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
   # Linux/macOS:
   backend/.venv/bin/python -m pip install -r backend/requirements.txt
   ```
2. **Run database migrations (separate explicit step prior to traffic):**
   ```bash
   cd backend
   alembic upgrade head
   ```
   *(Never rely on automatic app-startup schema migrations.)*
3. **Start the API application (honouring `TC_HOST` and `TC_PORT`):**
   ```bash
   cd backend
   uvicorn app.main:app --host "${TC_HOST:-127.0.0.1}" --port "${TC_PORT:-8000}"
   ```
4. **Run test and lint verification:**
   ```bash
   pip check
   ruff check --config backend/pyproject.toml backend/app backend/tests backend/alembic
   cd backend && pytest -v
   ```

---

## 6. Health (`/health`), Readiness (`/ready`), Logging & Shutdown Semantics

- **Liveness (`GET /health`):**
  - Strictly DB-independent. Returns `HTTP 200` (`{"status": "ok", ...}`) whenever the ASGI process is alive. Must **not** fail when PostgreSQL is unreachable.
- **Readiness (`GET /ready`):**
  - Verifies runtime safety gates (`assert_settings_safety_gates`), queries PostgreSQL (`SELECT 1`), verifies the `alembic_version` revision matches the expected head(s) from `backend/alembic.ini`, and when `TC_REQUIRE_PGVECTOR=true`, verifies `pg_extension` has `vector` installed with version `>=0.8.2` and `<1.0.0`.
  - Returns **`HTTP 200`** (`status="ready"`, `database_status="ok"`, `migration_status="head"`, and `pgvector_status="ok"` or `"skipped"`) only when all enabled checks succeed.
  - Returns **`HTTP 503`** (`status="not_ready"`) cleanly without credential leakage when runtime safety gates fail or `TC_DATABASE_URL` is missing (`unconfigured`), unreachable (`unavailable`), unmigrated (`uninitialized`), on a non-head schema revision (`mismatch`), non-PostgreSQL (`unsupported_dialect`), missing `vector` (`missing`), or outside the supported `pgvector` range (`unsupported_version`).

---

## 6A. Implemented HTTP API Routes

| Method & Path | DB Required | Purpose |
|---|---|---|
| `GET /` | No | Service overview and non-clinical research notice |
| `GET /health` | No | DB-independent liveness probe (`HTTP 200`) |
| `GET /ready` | Configurable | Safety-gate, PostgreSQL connectivity, Alembic head, and `pgvector` readiness (`HTTP 200` / `503`) |
| `POST /api/v1/cases/evaluate` | No | Backward-compatible DB-independent walking-skeleton endpoint |
| `POST /api/v1/evaluations` | Yes | Persisted Stage B safety-gated pipeline evaluation creating case/versions/audit records atomically |
| `GET /api/v1/evaluations/{audit_event_id}` | Yes | Read-only cryptographic hash & allowlist reconstruction without re-executing live components |
| `GET /api/v1/cases/{synthetic_case_id}` | Yes | Persisted synthetic case metadata and ordered audit event summaries |
| `GET /api/v1/cases/{synthetic_case_id}/audit` | Yes | Reconstruct and verify full chronological evaluation history for a synthetic case |

See [frontend_api_contract.md](frontend_api_contract.md) for complete request/response schemas and synthetic examples.
- **Logging:** Single-line structured JSON (or text via `TC_LOG_FORMAT`) written exclusively to **`stdout`**. Zero local log-file handlers; zero raw patient-like payloads or database passwords logged.
- **Graceful Shutdown:** On `SIGINT`/`SIGTERM`, FastAPI lifespan shutdown executes `reset_database_state()` cleanly disposing the SQLAlchemy connection pool.
- **Writable Directories:** None required by the runtime API process (stateless HTTP worker; database owns all persistence). Do **not** couple application state to local filesystem caches.

---

## 7. Database Persistence, Model Networking & Security Requirements

- **Database Networking & Persistence:** PostgreSQL host may be local or hosted remotely (no `localhost` assumption in application code). Use TLS (`?sslmode=require`) for non-local databases. Back up the PostgreSQL volume regularly and restrict runtime database credentials via least-privilege PostgreSQL grants (e.g., `REVOKE UPDATE, DELETE ON audit_events` for the application role; application-level append-only enforcement is not DBA tamper protection).
- **Model Endpoint Contract:** LLM calls go solely through `LLMProvider` configured via `TC_LLM_*` environment variables, enabling future swap to a containerised inference endpoint (`TC_LLM_API_BASE_URL`) without changing API routes or domain contracts.
- **Security Controls:** Run container processes as a non-root user, expose no database port publicly, store secrets only in deployment secret managers/env injection, enforce synthetic-data-only boundaries (`WP4-EXC-005`), and keep authenticated RBAC + regulatory review active before any hosted pilot (`OPS-002`, `OPS-003`).

---

## 8. Deployment Acceptance Tests

Before declaring any deployed or containerised target ready:
1. Clean install from `backend/requirements.txt` succeeds and `pip check` reports zero broken dependencies.
2. PostgreSQL `>= 16` and `pgvector >= 0.8.2` verified (`SELECT extversion FROM pg_extension WHERE extname = 'vector'`).
3. `alembic upgrade head` completes cleanly on a fresh database and `alembic current` matches head.
4. `GET /health` returns `200` regardless of DB state; `GET /ready` returns `200` with migrated DB and `503` when pointed to an unreachable/unmigrated DB.
5. `POST /api/v1/cases/evaluate` and `POST /api/v1/evaluations` preserve non-clinical flags (`treatment_recommendation_emitted=false`, `clinical_safety_verified=false`, `human_review_status="pending_clinician_review"`), and `GET /api/v1/evaluations/{audit_event_id}` returns `integrity_verified=true`.
6. Zero secrets or PHI appear in `stdout` logs or built container image layers.
