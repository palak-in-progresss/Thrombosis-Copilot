# Thrombosis Copilot — Phase 2A.1 Completion Report
## Database Foundation, Audit Persistence & CI Preparation

**Date:** 17 December 2026  
**Milestone:** Phase 2A.1 (Infrastructure Foundation Only)  
**Status:** Complete locally (SQLite-verified + Alembic PostgreSQL offline DDL verified; live PostgreSQL execution not yet verified)

---

## Status Classification Matrix

| Capability / Verification Layer | Status Label | Scope & Evidence |
|---|---|---|
| SQLAlchemy 2.x config, engine/session lifecycle, ORM models, append-only audit service, Alembic setup, `.env.example`, `.github/workflows/ci.yml` | **Implemented** | All modules authored under `backend/app/db/`, `backend/app/models/`, `backend/app/audit/service.py`, `backend/alembic/`, and `.github/workflows/ci.yml`. |
| Isolated ORM constraints, canonical hash persistence, atomic case+audit rollback, ORM/service append-only enforcement, and SQLite Alembic `upgrade`/`downgrade` safety guard | **Tested with SQLite** | Verified via `pytest` (`10` new tests in `backend/tests/test_database_and_audit.py`) using isolated SQLite engines. **Does not prove live PostgreSQL or pgvector behaviour.** |
| PostgreSQL 16+ dialect DDL compilation (`UUID`, `JSONB`, `TIMESTAMPTZ`, `ON DELETE RESTRICT`) & Alembic `--sql` script rendering | **Migration generated & compiled (not executed against PostgreSQL)** | Verified via `CreateTable(...).compile(dialect=postgresql.dialect())` and `alembic upgrade head --sql`. |
| Live PostgreSQL 16+ server migration, runtime connection, `CREATE EXTENSION vector` (`>= 0.8.7`) execution, and GitHub Actions cloud run | **Not executed / Pending** | Neither Docker nor a running project PostgreSQL + pgvector instance was started or queried; CI workflow has not yet run on GitHub Actions. |
| Rulesets/YAML rules, `evidence_sources`/`evidence_documents`/`evidence_chunks`, RAG vectors, LLM gateway, NLI claim verifier, `evaluation_runs`/`results`, `reviewer_decisions`, auth/RBAC | **Deferred** | Intentionally deferred to Phase 2A.2+ / post-WP7 clinician sign-off. |

---

## 1. Initial Repository State

Prior to Phase 2A.1 edits:
- Python `3.12.16` virtual environment at `backend/.venv` had `25` pinned packages in `backend/requirements.txt` (`FastAPI 0.168.1`, `Pydantic 2.14.4`, `pydantic-settings 2.16.4`, `pytest 9.2.0`, `uvicorn 0.58.0`, `httpx 0.29.0`) with `pip check` clean and `31` passing tests (`test_health.py`, `test_config.py`, `test_evaluation.py`, `test_cases.py`).
- `backend/app/config.py` configured `TC_` environment variables with CWD-independent `.env` resolution; `docker-compose.yml` targeted `pgvector/pgvector:0.8.7-pg16` bound to `127.0.0.1` and passed `TC_DATABASE_URL`.
- No SQLAlchemy models, Alembic configuration, `.env.example`, or `.github/workflows/` CI files existed.
- Local PostgreSQL `psql.exe` (PostgreSQL 18 client binary) was present on the host, while Docker was not available on PATH; no database server was started or modified.

---

## 2. Implemented Architecture

1. **Dependencies (`backend/requirements.txt`):** Added pinned versions without modifying existing runtime dependencies: `SQLAlchemy==2.0.59`, `alembic==1.20.1`, `psycopg==3.3.10`, `psycopg-binary==3.3.10`, `ruff==0.17.7`, plus transitive runtime pins (`greenlet==3.5.6`, `Mako==1.4.3`, `MarkupSafe==3.0.4`, `tzdata==2026.6`).
2. **Configuration (`backend/app/config.py`, `.env.example`):** Added `database_url`, `database_echo`, `database_pool_pre_ping`, `database_connect_timeout_seconds`, and `require_pgvector` under `TC_` env prefix. Added credential-free `.env.example`.
3. **Database Layer (`backend/app/db/`):**
   - `base.py`: Shared `DeclarativeBase` with standardized `NAMING_CONVENTION` and cross-dialect `JSON_METADATA_TYPE` (`JSONB` on PostgreSQL, `JSON` variant for isolated SQLite unit tests).
   - `session.py`: URL validation/normalization (`postgres://` & `postgresql://` -> `postgresql+psycopg://`), password-redacting `mask_database_url`, non-eager `create_db_engine` (with SQLite explicit `BEGIN`/`SAVEPOINT` `isolation_level=None` hooks so nested atomic rollbacks work properly in tests), `create_session_factory`, `transaction_scope`, `managed_transaction`, lazy `DatabaseLifecycleManager`, non-throwing `check_database_connection`, and FastAPI `get_db_session` dependency raising `DatabaseUnavailableError` (`503` handler on `app`).
   - **Never connects on module import.**
4. **Application Lifecycle (`backend/app/main.py`):** Added lifespan shutdown cleanup (`reset_database_state()`) and `503 Service Unavailable` handler for `DatabaseUnavailableError`. Existing routes remain DB-independent.

---

## 3. Database Tables and Fields (`backend/app/models/`)

1. **`synthetic_cases` (`SyntheticCaseRecord`)**
   - `id` (`UUID`, PK), `synthetic_case_id` (`VARCHAR(64)`, unique indexed), `is_synthetic_only` (`BOOLEAN`, `server_default=true`, `CHECK is_synthetic_only = true`), `canonical_input_sha256` (`VARCHAR(64)`, indexed, `CHECK length = 64`), `input_schema_version` (`VARCHAR(64)`), `processing_status` (`VARCHAR(64)`, indexed), `created_at` / `updated_at` (`TIMESTAMPTZ`).
   - Stores zero real patient identifiers and zero trusted clinical eligibility or treatment decisions.
2. **`audit_events` (`AuditEventRecord`)**
   - `id` (`UUID`, PK), `case_record_id` (`UUID`, nullable FK -> `synthetic_cases.id` with `ON DELETE RESTRICT`), `synthetic_case_id` (`VARCHAR(64)`, indexed), `event_type` (`VARCHAR(64)`, indexed), `event_timestamp` (`TIMESTAMPTZ`, indexed), `input_hash` (`VARCHAR(64)`, `CHECK length = 64`), `output_hash` (`VARCHAR(64)`, nullable, `CHECK NULL or length = 64`), `ruleset_version`, `evidence_corpus_version`, `model_identifier`, `model_revision`, `prompt_version`, `verifier_version`, `verification_status`, `human_review_status` (default `pending_clinician_review`), `structured_metadata` (`JSONB` on PostgreSQL / `JSON` variant in SQLite).
3. **`component_versions` (`ComponentVersionRecord`)**
   - `id` (`UUID`, PK), `component_type` (`ruleset`, `evidence_corpus`, `model`, `prompt`, `verifier`, `input_schema`, `output_schema` enforced via `CHECK`), `component_identifier` (`VARCHAR(128)`), `version_identifier` (`VARCHAR(64)`), `revision_or_checksum` (`VARCHAR(128)`, nullable), `created_at` (`TIMESTAMPTZ`), `structured_metadata` (`JSONB` / SQLite `JSON`), `UNIQUE (component_type, component_identifier, version_identifier)`.

---

## 4. Migration Details (`backend/alembic/`)

- Configured `backend/alembic.ini` (`script_location = %(here)s/alembic`, `path_separator = os`) and `backend/alembic/env.py` resolving `TC_DATABASE_URL` via `app.config.get_settings()` (or explicit `sqlalchemy.url`), with an offline-only PostgreSQL placeholder used solely for `--sql` inspection without connecting.
- Initial revision `20261217_0001` (`backend/alembic/versions/0001_initial_phase2a1_foundation.py`):
  - **Upgrade:** Runs pgvector availability handling, then creates `synthetic_cases`, `audit_events`, and `component_versions` with all constraints and indexes.
  - **Downgrade:** Protects against silent data deletion by checking row counts in online mode and raising `RuntimeError` if any Phase 2A.1 table is non-empty unless `-x allow_destructive_downgrade=true` is explicitly passed; drops tables in reverse FK order without dropping the `vector` extension.
- **Executed vs. Unexecuted:** `alembic -c backend/alembic.ini upgrade head --sql` rendered valid PostgreSQL DDL (`UUID`, `JSONB`, `ON DELETE RESTRICT`), and SQLite temporary-file `upgrade`/`downgrade` + populated-table downgrade block passed in tests. Live PostgreSQL migration remains **not executed**.

---

## 5. pgvector Version and Extension Status

- Target container version in `docker-compose.yml` remains **`pgvector/pgvector:0.8.7-pg16`** (established in Phase 0; `>= 0.8.2` threshold satisfied, `1.0.0` excluded).
- No `VECTOR` columns exist in Phase 2A.1 tables (`evidence_chunks` is deferred to RAG Phase 2A.2).
- Migration `20261217_0001` inspects `pg_available_extensions WHERE name = 'vector'` on PostgreSQL:
  - Executes `CREATE EXTENSION IF NOT EXISTS vector` when available.
  - When unavailable and `TC_REQUIRE_PGVECTOR=false` (default), emits an explicit warning (`RAISE WARNING` in offline PostgreSQL SQL / Python warning in online mode) and skips extension creation cleanly.
  - When unavailable and `TC_REQUIRE_PGVECTOR=true` (or `-x require_pgvector=true`), aborts loudly with `RuntimeError`.
  - On non-PostgreSQL dialects (isolated SQLite tests), emits an explicit warning skipping pgvector without claiming support.

---

## 6. Audit Service Guarantees and Limitations (`backend/app/audit/service.py`)

- `AppendOnlyAuditService` exposes insert (`append_event`, `create_case_with_audit_event`, `register_component_version`) and read operations (`get_event`, `list_events_for_case`, `list_component_versions`).
- `update_event` and `delete_event` explicitly raise `AuditAppendOnlyViolationError`, and a SQLAlchemy `Session` `before_flush` listener blocks dirty updates or deletions on persisted `AuditEventRecord` objects.
- `AuditValidationError` rejects non-64-hex SHA-256 digests and forbidden raw/PHI metadata keys (`raw_payload`, `patient_name`, `patient_record`, `real_patient_data`, `phi`, `pii`, `ssn`, `aadhaar`).
- **Explicit Limitation:** Application-level append-only enforcement prevents mutation through normal application services and ORM sessions only. It does **not** provide cryptographic immutability, WORM/tamper-proof storage, or protection against privileged database administrators executing raw SQL `UPDATE`/`DELETE`/`TRUNCATE`.

---

## 7. Transaction Behaviour

- `transaction_scope(session_factory)` opens a session and explicit transaction (`session.begin()`), committing only if the block completes cleanly and rolling back on any `BaseException`.
- `create_case_with_audit_event` runs inside `managed_transaction(session)` using `session.begin_nested()` savepoints when inside an active outer transaction (or `session.begin()` otherwise). Any failure—including case uniqueness collisions, check constraint violations, forbidden audit metadata keys, or caller exceptions downstream inside `transaction_scope`—rolls back both `synthetic_cases` and `audit_events` atomically, leaving zero orphan rows.
- `get_db_session` opens a request-scoped transaction and raises `DatabaseUnavailableError` (mapped to HTTP `503` without exposing credentials) when unconfigured or unreachable.

---

## 8. Test Results & Verification Commands

All checks ran locally after final edits in `backend/.venv` (Python `3.12.16`):

| Check | Command | Outcome | Notes |
|---|---|---|---|
| Full test suite | `backend\.venv\Scripts\python.exe -m pytest backend\tests -v` | **41 passed, 0 failed** (`1` pre-existing FastAPI `StarletteDeprecationWarning` on `httpx`) | Includes all `31` baseline tests + `10` new Phase 2A.1 DB/audit/Alembic tests in `test_database_and_audit.py`. |
| Dependency graph | `backend\.venv\Scripts\python.exe -m pip check` | **Passed (`No broken requirements found.`)** | Verified cleanly after installing SQLAlchemy, Alembic, `psycopg[binary]`, Ruff. |
| Linting | `backend\.venv\Scripts\ruff.exe check --config backend\pyproject.toml backend\app backend\tests backend\alembic` | **Passed (`All checks passed!`)** | Configured via minimal `backend/pyproject.toml` (`E4`, `E7`, `E9`, `F`, `B`, ignoring `B008` for `Depends` and pre-existing `F401` in untouched Phase 1 files). |
| Alembic heads / offline SQL | `backend\.venv\Scripts\alembic.exe -c backend\alembic.ini heads` & `upgrade head --sql` | **Passed (`20261217_0001 (head)`)** | Rendered PostgreSQL DDL verified inside both CLI and pytest. |
| Live Uvicorn API smoke test | `uvicorn app.main:app --host 127.0.0.1 --port 8766` (without `TC_DATABASE_URL`) | **Passed** | `GET /` (`200 ok`), `GET /health` (`200 ok`), valid `POST /api/v1/cases/evaluate` (`200`, `treatment_recommendation_emitted=False`, `human_review_status="pending_clinician_review"`), malformed `POST /api/v1/cases/evaluate` (`422`). |

---

## 9. Existing API Compatibility

- Preserved `GET /`, `GET /health`, and `POST /api/v1/cases/evaluate` signatures, schemas, deterministic hashing, and zero-DB independence.
- Verified via both `TestClient` and local Uvicorn HTTP calls that `/health` and `/api/v1/cases/evaluate` return `200` when `TC_DATABASE_URL` is unset.

---

## 10. CI Workflow Status

- Created minimal workflow at `.github/workflows/ci.yml` (`Python 3.12`, pip dependency install, `pip check`, `ruff check`, `pytest -v`, and `alembic upgrade head --sql`).
- Configured Ruff minimally in `backend/pyproject.toml` (`select = ["E4", "E7", "E9", "F", "B"]`, `ignore = ["B008"]`, plus per-file `F401` ignore on pre-existing untouched `app/schemas/case.py` and `tests/test_evaluation.py`).
- **Status:** Created and local equivalents passed, **not yet executed on GitHub Actions** because no push or CI trigger has occurred.

---

## 11. Files Created and Modified

**Modified (strictly within Phase 2A.1 scope; WP1–WP9 & `README.md` untouched):**
- `backend/requirements.txt`
- `backend/app/config.py`
- `backend/app/main.py`
- `backend/app/audit/__init__.py`

**Created:**
- `.env.example`
- `.github/workflows/ci.yml`
- `backend/pyproject.toml`
- `backend/alembic.ini`
- `backend/alembic/env.py`
- `backend/alembic/script.py.mako`
- `backend/alembic/versions/0001_initial_phase2a1_foundation.py`
- `backend/app/db/__init__.py`
- `backend/app/db/base.py`
- `backend/app/db/session.py`
- `backend/app/models/__init__.py`
- `backend/app/models/case.py`
- `backend/app/models/audit.py`
- `backend/app/models/version.py`
- `backend/app/audit/service.py`
- `backend/tests/test_database_and_audit.py`
- `docs/phase2/phase2a1_completion_report.md`

---

## 12. PostgreSQL Verification Status

- **Not executed against a live PostgreSQL instance.** PostgreSQL compatibility was checked through SQLAlchemy PostgreSQL dialect DDL compilation and Alembic offline `--sql` rendering (`UUID`, `JSONB`, `TIMESTAMPTZ`, `ON DELETE RESTRICT`, `pg_available_extensions`), while live execution of `psycopg`, PostgreSQL server triggers/constraints, and `CREATE EXTENSION vector` (`pgvector >= 0.8.7`) remain **unverified** pending a live PostgreSQL 16+ container or host run.

---

## 13. Deferred Work and Technical Risks

- **Deferred Schema Tables (by design):** `evidence_sources`, `evidence_documents`, `evidence_chunks` (pgvector embeddings), `evaluation_runs`, `evaluation_results`, and `reviewer_decisions` are deferred to Phase 2A.2 / Phase 2B so RAG chunking and clinician-frozen ruleset structures are not locked prematurely.
- **Technical Risks / Notes for Phase 2A.2:**
  1. `backend/Dockerfile` currently copies `app/`, `tests/`, `pytest.ini`, and `requirements.txt` but not `alembic.ini` or `alembic/`; add those `COPY` instructions before running container-based Alembic migrations.
  2. Live PostgreSQL + pgvector container validation (`docker compose up` + `alembic upgrade head`) must run before implementing `evidence_chunks` vector indexes.
  3. Static type checking (`mypy`) was omitted to keep the initial CI pipeline minimal; can be layered cleanly once LLM/RAG service interfaces are added.
  4. Application-layer append-only controls must be paired with least-privilege PostgreSQL DB roles (`REVOKE UPDATE, DELETE ON audit_events`) in non-local environments.
