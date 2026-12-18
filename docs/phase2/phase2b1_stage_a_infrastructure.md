# Thrombosis Copilot — Phase 2B.1 Stage A Infrastructure Verification Report

**Date:** 17 December 2026  
**Milestone:** Phase 2B.1 — Stage A (Infrastructure Verification, Revised Architecture Decision)  
**Overall Stage A Verdict:** **BLOCKED PENDING REAL POSTGRESQL 16 + PGVECTOR (`>= 0.8.2`) RUNTIME VERIFICATION** *(Docker-independent development strategy adopted; live local or hosted PostgreSQL 16 + `pgvector` run still required before Stage B)*

---

## 1. Revised Architecture Decision Summary

Thrombosis Copilot has adopted a **Docker-independent development strategy with Docker-ready runtime compatibility**:
- **Replaced Compose criterion:** Clean-checkout setup (`pip install`, `.env`, `alembic upgrade head`, `uvicorn app.main:app`) against a real **PostgreSQL 16 + `pgvector >= 0.8.2`** database (either an isolated local PG 16 + `pgvector` instance or a hosted development PostgreSQL 16 + `pgvector` database).
- **Existing Docker artifacts status:**
  - [`docker-compose.yml`](../../docker-compose.yml) is retained untouched as a **legacy/unmaintained placeholder** and is **not** tested or supported by the current development workflow.
  - [`backend/Dockerfile`](../../backend/Dockerfile) is an **unverified packaging stub**; future containerization ownership belongs to the separate deployment contributor under [`docs/deployment_contract.md`](../deployment_contract.md).
- **Readiness artifacts authored:**
  - [`docs/deployment_contract.md`](../deployment_contract.md)
  - [`docs/phase2/docker_readiness_checklist.md`](docker_readiness_checklist.md)

---

## 2. Host PostgreSQL, Extension & Environment Checks

| Resource / Check | Observation | Status / Notes |
|---|---|---|
| Host service `postgresql-x64-18` | Running (`Automatic`, PID `7592`) on `0.0.0.0:5432` & `::5432` | **Preserved completely untouched** (not modified, stopped, or used; lacks repo `.env` credentials). |
| Host PG18 `pgvector` files | `Test-Path 'C:\Program Files\PostgreSQL\18\share\extension\vector.control'` -> `False` | Host PostgreSQL 18 has no `pgvector` extension installed. |
| Docker CLI / daemon | `docker` not on PATH; `C:\Program Files\Docker` -> `False` | **Not required under revised strategy**; Compose/Docker left to future deployment contributor. |
| TCP Port `8000` | Free (no listener) | Verified via `Get-NetTCPConnection`. |
| Repo `.env` file | `Test-Path '.env'` -> `False` | Only non-secret [`.env.example`](../../.env.example) exists in repository. |

---

## 3. PostgreSQL & `pgvector` Target Verification State

- **Target PostgreSQL Version:** **PostgreSQL `16`** (`>= 16`). **Actual live execution: Not yet executed.**
- **Target `pgvector` Version:** **`>= 0.8.2`** (tested baseline target `0.8.7`; `1.0.0` excluded). **Actual live installed version: Not yet verified.**
- **No SQLite Substitution:** SQLite tests verify SQLAlchemy wiring, `/ready` revision mismatch logic, and migration guards locally, and **do not** certify PostgreSQL 16 or `pgvector` behaviour.

---

## 4. Docker-Independent Runtime & Readiness Implementation

Implemented and unit-tested locally (`2026-12-17`):
1. **Environment-only settings (`backend/app/config.py`, `.env.example`):** Added `TC_HOST`, `TC_PORT`, `TC_LOG_LEVEL`, `TC_LOG_FORMAT`, `TC_LLM_TIMEOUT_SECONDS`, and explicit operational feature flags (`TC_ENABLE_MOCK_PIPELINE_ONLY=true`, `TC_ENABLE_DATABASE_READINESS_CHECK=true`, `TC_ENABLE_CLINICAL_RULES_EXECUTION=false`, `TC_ENABLE_EXTERNAL_LLM_CALLS=false`) with zero hardcoded secrets or Docker assumptions.
2. **Structured stdout logging (`backend/app/logging_config.py`):** Emits single-line JSON (or text) logs exclusively to `stdout`; zero file handlers, zero local path assumptions, zero PHI payloads.
3. **Liveness (`/health`) vs. Readiness (`/ready`) (`backend/app/api/health.py`, `backend/app/db/session.py`):**
   - `GET /health` remains DB-independent (`200 OK`).
   - `GET /ready` executes `SELECT 1` and compares live `alembic_version` head(s) (`get_current_heads()`) against `ScriptDirectory` expected head(s) from `backend/alembic.ini` (handling multiple heads safely), returning `200` (`ready`) only when connected and matched, or `503` (`not_ready`: `unconfigured`, `unavailable`, `uninitialized`, or `mismatch`) without leaking credentials.

---

## 5. Migration, Schema & Local API Verification Results

- **Alembic Offline & Configuration Check:** `alembic -c backend/alembic.ini heads` -> `20261217_0001 (head)`; `alembic upgrade head --sql` renders valid PostgreSQL `UUID`, `JSONB`, `ON DELETE RESTRICT`, and `pg_available_extensions` `vector` SQL.
- **Live PostgreSQL Schema Verification:** **Not executed (Blocked — no live PG16 + `pgvector` DB yet).**
- **GitHub Actions CI ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml)):** Configured with `pgvector/pgvector:0.8.7-pg16`, readiness check, `alembic upgrade head`, `pip check`, `ruff check`, and `pytest -v`. **Remote execution: Pending (not triggered).**

*(Exact latest local test, `pip check`, Ruff, and live Uvicorn `/health` + `/ready` smoke results appear in the post-edit Stage A verification run accompanying this report.)*

---

## 6. Revised Phase 2B.1 Acceptance Criteria (13 Criteria)

Phase 2B.1 now gates against these revised criteria (superseding Docker Compose criteria):
1. Clean-checkout setup and documented startup sequence works.
2. PostgreSQL 16 + `pgvector >= 0.8.2` runtime is verified.
3. Alembic migrations work against real PostgreSQL.
4. PostgreSQL-backed CI tests pass.
5. Complete synthetic mock pipeline works with persistence.
6. Audit reconstruction works.
7. Failure injection and fail-closed tests pass.
8. Version stamping and mismatch detection work.
9. Determinism tests pass.
10. README and all outputs identify mock implementations as non-clinical.
11. Deployment contract exists ([`docs/deployment_contract.md`](../deployment_contract.md)).
12. Docker-readiness checklist is documented ([`docs/phase2/docker_readiness_checklist.md`](docker_readiness_checklist.md)).
13. Existing API compatibility is preserved.

---

## 7. Remaining Blockers Before Stage B

Stage A remains **blocked** and Stage B will **not** start until you provide connection details for a hosted development PostgreSQL 16 + `pgvector >= 0.8.2` database (recommended over local PG16 alongside PG18) or an isolated PG 16 + `pgvector` instance, enabling execution of:
1. `SELECT version();` and `SELECT extname, extversion FROM pg_extension WHERE extname = 'vector';`
2. Clean `alembic upgrade head` against PostgreSQL 16 (`synthetic_cases`, `audit_events`, `component_versions`, constraints, `UUID`, `JSONB`, `RESTRICT` FK)
3. API `/health` (`200`), `/ready` (`200` on PG head / `503` when unreachable), and `POST /api/v1/cases/evaluate` against live PostgreSQL + DB rollback verification.


---

## Stage A Closure Addendum (2026-12-18)

> **Historical Preservation Notice:** Sections 1–7 above preserve the exact pre-CI local verification state recorded on 17 December 2026.

- **Final Stage A Verdict:** **`PASS`** (all infrastructure, migration, PostgreSQL runtime, and CI gates verified).
- **Verified Commit:** `1081fea6f52d7e9ce7e42b1cde10734c545de90e` (`master`, pushed to `origin` `palak-in-progresss/Thrombosis-Copilot`).
- **GitHub Actions CI Run:** `50129791507` (`completed / success`, Job `154573701523`).
- **Live Database & Extension Verified:** **`PostgreSQL 16.16`** (`server_version_num=160016`) and **`pgvector 0.8.7`** (`pg_available_extensions` and `pg_extension`).
- **Verified Checks:**
  - Alembic offline SQL check and clean-database `alembic upgrade head` (`20261217_0001`).
  - **`5/5` PostgreSQL integration tests passed (`0` skipped)** (`PostgreSQL JUnit summary: tests=5, skipped=0, failures=0, errors=0`).
  - **`53/53` non-PostgreSQL tests passed** (`pip check` clean, `ruff check` clean).
  - Live Uvicorn HTTP probes: **`GET /health` `200`** and **`GET /ready` `200`** (`migration_status="head"`).
- **Environment Constraints Upheld:** Host Windows PostgreSQL 18 remained untouched; no local Docker installation or runtime execution was required.
