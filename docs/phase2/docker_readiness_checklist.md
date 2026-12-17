# Thrombosis Copilot — Docker-Readiness Checklist

**Date:** 17 December 2026  
**Scope:** Application portability and container-readiness verification (without building/running Docker locally).

| # | Check Item | Status | Evidence / Reference |
|---|---|---|---|
| 1 | **Environment-only configuration** (DB URL, model endpoint/provider, env name, log level, feature flags, bind host/port via `TC_*`) | **passed** | Verified in `backend/app/config.py`, `.env.example`, and `backend/tests/test_config.py::test_settings_reads_tc_prefixed_env_vars`. |
| 2 | **Stateless operation** (persistent state externalized to PostgreSQL; no assumed local runtime state files) | **passed** | Walking-skeleton API is stateless; persistent state lives in `backend/app/models/` + SQLAlchemy DB layer (`backend/app/db/`). |
| 3 | **stdout/stderr logging** (structured JSON/text logs to stdout; no FileHandler dependency) | **passed** | Implemented in `backend/app/logging_config.py` and verified by `backend/tests/test_config.py::test_structured_stdout_logging_has_no_file_handlers`. |
| 4 | **Independent migration command** (`alembic upgrade head` separate from app startup) | **passed** | `backend/alembic.ini` + `backend/alembic/env.py`; `create_app()` never executes DDL or connects on import/startup. |
| 5 | **Independent application startup** (`uvicorn app.main:app` configurable via `TC_HOST`/`TC_PORT`) | **passed** | Verified locally via Uvicorn smoke tests and `TestClient` without requiring Compose or startup scripts. |
| 6 | **Reproducible dependency installation** (Python 3.12 pinned `requirements.txt`) | **passed** | Exact `==` pins in `backend/requirements.txt`; `pip check` passes cleanly (`No broken requirements found.`). |
| 7 | **Configurable network binding** (`TC_HOST`, `TC_PORT`, no localhost DB assumption in app code) | **passed** | Added `host`/`port` to `Settings`; `app/db/session.py` normalizes any configured PostgreSQL URL (`TC_DATABASE_URL`) with zero hardcoded `localhost`. |
| 8 | **Health (`/health`) vs. readiness (`/ready`) separation** (`/health` DB-independent `200`; `/ready` checks DB + Alembic head returning `200`/`503`) | **passed** *(SQLite + unconfigured/unreachable PG tests)* | Implemented in `backend/app/api/health.py` & `backend/app/db/session.py`; verified in `backend/tests/test_health.py`. **Live PostgreSQL `/ready` execution remains pending.** |
| 9 | **Graceful shutdown** (FastAPI lifespan pool disposal via `reset_database_state()`) | **passed** | Implemented in `backend/app/main.py` (`_lifespan`) and verified cleanly with context-managed `TestClient`. |
| 10 | **No Docker-specific application code** (no `/.dockerenv`, no Docker network hostnames in `app/`) | **passed** | Verified by inspection of `backend/app/`: zero Docker checks or hardcoded container hostnames (`db`) exist in Python source. |
| 11 | **External model endpoint configuration** (`TC_LLM_API_BASE_URL`, `LLMProvider` protocol decoupled from vendor SDKs) | **passed** | Configured in `Settings` + `backend/app/llm/contracts.py`; live external inference remains disabled by `TC_ENABLE_EXTERNAL_LLM_CALLS=false`. |
| 12 | **Live PostgreSQL 16 + `pgvector >= 0.8.2` runtime & migration proof** | **pending** | Real PostgreSQL + `pgvector` server execution (local isolated PG16 or hosted dev PG16, or GitHub Actions CI) has not yet been executed. |
| 13 | **Container build/runtime validation by deployment contributor** | **not_applicable** *(current Docker-independent dev phase)* | Deferred to separate deployment contributor per Architecture Decision Update (`docs/deployment_contract.md`). |
