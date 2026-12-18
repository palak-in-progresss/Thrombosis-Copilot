# Thrombosis Copilot — Final Stage A Pre-Integration Audit Report
## PostgreSQL 16 + `pgvector` Runtime & GitHub Actions CI Readiness

**Audit Date:** 17 December 2026 *(Updated post Final Stage A Hardening Pass)*  
**Scope:** Pre-integration audit & Stage A PostgreSQL integration-test / CI hardening against [`pgvector/pgvector:0.8.7-pg16`](../../.github/workflows/ci.yml) prior to arranging an isolated live PostgreSQL 16 + `pgvector >= 0.8.2` test instance.  
**Stage A Verdict:** **`BLOCKED`** — All `53` local unit/mock/SQLite tests (including the new `test_postgres_test_guard_fails_closed_and_protects_host_databases` automated unit test), `ruff check`, and `pip check` pass locally, while the `5` `@pytest.mark.postgres` integration tests skip locally without `TC_TEST_DATABASE_URL` and fail loudly when `TC_REQUIRE_POSTGRES_INTEGRATION=true`; **live PostgreSQL 16 + `pgvector >= 0.8.2` execution and GitHub Actions CI remain `pending` (`unexecuted`)**. Do **not** begin Stage B until both pass.

---

## 1. Git Status & Repository Protection Confirmation

- **Pre-audit Git check (`git status --short -uall`):** Repository consists cleanly of untracked Phase 0, WP1–WP9, Phase 2A.1, Phase 2A.2, and Docker-independent Stage A artifacts; zero tracked files modified, zero `.env` or secret files present, zero PostgreSQL 18 data touched, zero commits/pushes made.
- **Preserved files (read-only during this audit):** [`docker-compose.yml`](../../docker-compose.yml), [`backend/Dockerfile`](../../backend/Dockerfile), [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml), all Python/Alembic/test files, Phase 2A.1/2A.2 docs, and WP1–WP9 deliverables.

---

## 2. GitHub Actions Workflow Audit ([`.github/workflows/ci.yml`](../../.github/workflows/ci.yml))

| # | Requirement Checked | Current State in `ci.yml` | Status | Exact Finding / Defect Note |
|---|---|---|---|---|
| 1 | PostgreSQL 16 + `pgvector >= 0.8.2` service image | `pgvector/pgvector:0.8.7-pg16` configured (`services.postgres`) | **pending** *(configured cleanly)* | Image pins PG 16 + pgvector `0.8.7` (`>= 0.8.2`). Not yet run on GitHub Actions. |
| 2 | Extension actually available in selected image | Readiness loop queries `pg_available_extensions WHERE name = 'vector'` | **pending** | Pre-migration readiness script explicitly fails if `'vector'` row is absent. |
| 3 | Explicitly enables/verifies `vector` extension | Sets `TC_REQUIRE_PGVECTOR: "true"`; runs `alembic upgrade head`; asserts `pg_extension` **`(0, 8, 2) <= extversion < (1, 0, 0)`** programmatically | **pending** *(corrected; unexecuted in CI)* | Fixed: CI now parses numeric semver in both pre-migration `pg_available_extensions` and post-migration `pg_extension` instead of relying on image tag alone. |
| 4 | Credentials via env vars/secrets (no prod secrets) | Uses disposable CI-only credentials (`tc_ci_user` / `tc_ci_password_only`) in job `env` | **passed** *(design check)* | Safe disposable CI creds; no production credentials hardcoded. |
| 5 | Reproducible pinned dependencies | `pip install -r backend/requirements.txt` + `pip check` | **pending** *(passes locally)* | `requirements.txt` has exact `==` pins (`pip check` passes locally). |
| 6 | Alembic runs against PostgreSQL service, not SQLite | `alembic upgrade head` runs with `TC_DATABASE_URL=postgresql+psycopg://...` | **pending** | CI runs offline `--sql` check, then `alembic upgrade head` on PG and checks table names + `pg_extension`. |
| 7 | Tests genuinely exercise PostgreSQL-specific behaviour | Added `backend/tests/test_postgres_integration.py` (`@pytest.mark.postgres`, gated by `TC_TEST_DATABASE_URL` + `TC_REQUIRE_POSTGRES_INTEGRATION=true`) | **pending** *(gap closed in code/CI; unexecuted against live PG)* | Fixed: CI runs `pytest -v -m postgres --strict-markers --junitxml=/tmp/pg-junit.xml` and asserts `tests >= 5` and `skipped == 0`, failing loudly if PG config is absent. |
| 8 | Tests verify UUID, JSONB, constraints, indexes, `ON DELETE RESTRICT` | Covered directly in `test_postgres_native_uuid_jsonb_constraints_and_indexes` and `test_postgres_on_delete_restrict_blocks_case_deletion` | **pending** *(implemented; awaiting PG runtime)* | Tests native PG `uuid`/`jsonb`/`timestamptz`, `->>` JSONB operator, `pg_indexes`, `CHECK` `IntegrityError`, and runtime `DELETE` `ON DELETE RESTRICT` `IntegrityError`. |
| 9 | Tests verify append-only audit protections & rollback | Covered on SQLite **and** directly on PG in `test_postgres_append_only_audit_and_atomic_rollback` | **passed** *(SQLite)* / **pending** *(live PG)* | Exercises `AppendOnlyAuditService`, `before_flush` ORM guard, and atomic `transaction_scope` rollback against PostgreSQL. |
| 10 | `/health` stays independent of DB availability | `health_check()` never touches DB (`test_health_check` passes locally) | **passed** *(local)* / **pending** *(CI)* | Verified in [`backend/app/api/health.py`](../../backend/app/api/health.py), `TestClient`, and live CI HTTP probe. |
| 11 | `/ready` returns `200` only when DB reachable & heads match | Tested on SQLite **and** in `test_postgres_health_and_readiness_endpoints` + CI Uvicorn HTTP probe | **passed** *(SQLite)* / **pending** *(live PG/CI)* | Fixed: CI launches Uvicorn against migrated PG service and asserts live HTTP `GET /ready` `200` (`status="ready"`, `migration_status="head"`). |
| 12 | `/ready` returns `503` for unconfigured/unreachable/uninitialized/mismatched | Tested locally + directly against PG in `test_postgres_health_and_readiness_endpoints` | **passed** *(local unit)* / **pending** *(live PG)* | Verified in [`backend/tests/test_health.py`](../../backend/tests/test_health.py) and `test_postgres_integration.py`. |
| 13 | Multiple Alembic heads handled deterministically | Uses `get_expected_alembic_heads()` + `MigrationContext.get_current_heads()` | **passed** *(SQLite unit)* / **pending** *(live PG)* | Also tested directly against PostgreSQL `alembic_version` rows in `test_postgres_health_and_readiness_endpoints`. |
| 14 | Runs Ruff and complete test suite | `ruff check` & `pytest -v --strict-markers` steps exist | **pending** *(CI)* / **passed** *(local `53` unit passed, `5` PG skipped)* | Local unit/mock/Ruff/`pip check` clean; CI execution pending. |
| 15 | Any mandatory step failure fails workflow | No `continue-on-error: true`; missing PG fails (`CI_MISSING_PG_EXIT_CODE=1`) | **passed** *(verified fail-closed locally)* | Confirmed `TC_REQUIRE_POSTGRES_INTEGRATION=true` without `TC_TEST_DATABASE_URL` returns non-zero exit code. |

### Remediation Summary (Final Stage A Hardening Applied)
1. **Hardened [`backend/tests/test_postgres_integration.py`](../../backend/tests/test_postgres_integration.py) (`5` `@pytest.mark.postgres` tests):**
   - `assert_disposable_postgres_url()` & `resolve_postgres_test_url()` require `TC_TEST_DATABASE_URL`, block SQLite, require an explicit test/CI database name (`_test`, `_ci`, `_scratch`, `_ephemeral`, `_tmp`), block local loopback hosts (`""`, `0.0.0.0`, `127.0.0.1`, `localhost`, `::1`) on port `5432` outside `GITHUB_ACTIONS` (protecting host PostgreSQL 18), and run before every destructive cleanup/downgrade.
   - `test_postgres_version_pgvector_and_alembic_migration_from_zero` inspects `had_alembic_version` and `vector_preexisting` explicitly so it distinguishes a truly empty database from CI's post-migration idempotent roundtrip without overclaiming fresh extension creation.
   - Added PostgreSQL `UNIQUE` constraint checks (`synthetic_case_id`, `(component_type, component_identifier, version_identifier)`), SHA-256 `length=64` `CHECK` constraint checks (`canonical_input_sha256`, `input_hash`, `output_hash`), `/ready` `503 uninitialized` (`alembic_version` absent), and retained runtime `ON DELETE RESTRICT` deletion blocking.
2. **Automated Fail-Closed Guard Test ([`backend/tests/test_database_and_audit.py`](../../backend/tests/test_database_and_audit.py)):** Added `test_postgres_test_guard_fails_closed_and_protects_host_databases` verifying CI fail-closed `pytest.fail`, local skip, SQLite rejection, non-test DB name rejection, and `localhost:5432` / `0.0.0.0:5432` protection as a passing unit test.
3. **Hardened [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml):** Enforces `PG >= 16` and numeric `0.8.2 <= pgvector < 1.0.0`, runs `-m postgres` JUnit (`skipped == 0`) followed by `-m "not postgres"` (avoiding double PG execution), and dumps Uvicorn stdout/stderr diagnostics if the live `/health` or `/ready` HTTP probe fails.

### Local Verification Results vs. Unexecuted Remote/PG Checks
- **Local results (`2026-12-17`):** `pytest -v --strict-markers -r s` -> `53 passed, 5 skipped`; `TC_REQUIRE_POSTGRES_INTEGRATION=true pytest -q -m postgres` -> fails cleanly (`exit code 1`, confirming refusal to run without PG URL); `pip check` -> clean; `ruff check` -> clean.
- **Not yet executed:** All `5` PostgreSQL integration tests against a real PostgreSQL 16 + `pgvector >= 0.8.2` server, and remote GitHub Actions CI workflow execution.

---

## 3. PostgreSQL-Specific Test Coverage Matrix (Current vs. Required)

| Check / Capability | SQLite Tested | PostgreSQL DDL Compiled | Live PostgreSQL Verified | Required Before Stage A Sign-Off |
|---|---|---|---|---|
| `PostgreSQL 16` server version | `not_applicable` | `not_applicable` | **pending** | **Yes** |
| `pgvector >= 0.8.2` in `pg_available_extensions` & `pg_extension` | `not_applicable` (skips w/ warning) | `passed` (`--sql`) | **pending** | **Yes** |
| `alembic upgrade head` -> `20261217_0001` | `passed` | `passed` | **pending** | **Yes** |
| Multi-head `alembic_version` lookup (`get_current_heads()`) | `passed` | `not_applicable` | **pending** | **Yes** (validate no `CommandError`) |
| `synthetic_cases` (`UUID`, `TIMESTAMPTZ`, `CHECK`, `UNIQUE`, indexes) | `passed` *(SQLite `CHAR(32)`/`1`/`0`)* | `passed` | **pending** | **Yes** |
| `audit_events` (`UUID`, `JSONB`, `CHECK` hex len, composite index, `RESTRICT`) | `passed` *(SQLite `JSON`, no live delete test)* | `passed` | **pending** | **Yes** (incl. runtime `DELETE` `IntegrityError`) |
| `component_versions` (`UUID`, `JSONB`, `CHECK` type, `UNIQUE`) | `passed` | `passed` | **pending** | **Yes** |
| `AppendOnlyAuditService` inserts, mutation rejection, rollback | `passed` | `not_applicable` | **pending** | **Yes** |
| `/health` (`200` DB-down) | `passed` | `not_applicable` | **pending** *(HTTP against live PG app)* | **Yes** |
| `/ready` (`200` on PG head; `503` on uninit/mismatch/down) | `passed` | `not_applicable` | **pending** *(against live PG)* | **Yes** |
| App startup & shutdown against PostgreSQL (`lifespan`) | `not_applicable` | `not_applicable` | **pending** | **Yes** |

---

## 4. Exact Reproducible Procedure for Isolated PostgreSQL 16 + `pgvector >= 0.8.2` Verification

> **Safety Boundary:** Never point `TC_DATABASE_URL` at host Windows PostgreSQL 18 (`127.0.0.1:5432`). Use an isolated PostgreSQL 16 + `pgvector` target URL (e.g., hosted dev instance or isolated port) with **synthetic records only**.

1. **Configure isolated environment (untracked `.env` or shell session env only):**
   ```powershell
   $env:TC_ENVIRONMENT = "stage_a_pg_verify"
   $env:TC_HOST = "127.0.0.1"
   $env:TC_PORT = "8000"
   $env:TC_LOG_LEVEL = "INFO"
   $env:TC_LOG_FORMAT = "json"
   $env:TC_DATABASE_URL = "postgresql+psycopg://<ISOLATED_USER>:<ISOLATED_PASSWORD>@<HOST>:<PORT>/<CLEAN_DB>?sslmode=require"
   $env:TC_REQUIRE_PGVECTOR = "true"
   ```
   *(Omit `?sslmode=require` only if testing on local isolated loopback.)*

2. **Verify PostgreSQL `16` server & `pgvector >= 0.8.2` availability BEFORE migrating:**
   ```powershell
   backend\.venv\Scripts\python.exe -c "
   import os, psycopg
   url = os.environ['TC_DATABASE_URL'].replace('postgresql+psycopg://', 'postgresql://', 1)
   with psycopg.connect(url, connect_timeout=5) as conn, conn.cursor() as cur:
       cur.execute('SELECT version()')
       print('PG_VERSION:', cur.fetchone()[0])
       cur.execute(\"SELECT name, default_version FROM pg_available_extensions WHERE name = 'vector'\")
       print('VECTOR_AVAIL:', cur.fetchone())
   "
   ```
   - **Pass condition:** `PostgreSQL 16.x` reported and `VECTOR_AVAIL` returns `('vector', '<ver>')` with `<ver> >= 0.8.2` (`0.8.x`, `< 1.0.0`).
   - **Fail condition:** Wrong major PG version, missing `'vector'`, `< 0.8.2`, or connection error.

3. **Execute clean-database Alembic migration & verify `pg_extension` + head:**
   ```powershell
   Push-Location backend
   .\.venv\Scripts\alembic.exe upgrade head
   .\.venv\Scripts\alembic.exe current
   .\.venv\Scripts\alembic.exe heads
   Pop-Location
   ```
   - **Pass condition:** Exits `0`; `alembic current` prints `20261217_0001 (head)` matching `alembic heads`.
   - **Fail condition:** Any migration error or missing `vector` failure.

4. **Inspect tables, native PostgreSQL `UUID` / `JSONB` types, constraints, and indexes:**
   ```powershell
   backend\.venv\Scripts\python.exe -c "
   import os, psycopg
   url = os.environ['TC_DATABASE_URL'].replace('postgresql+psycopg://', 'postgresql://', 1)
   with psycopg.connect(url) as conn, conn.cursor() as cur:
       cur.execute(\"SELECT extname, extversion FROM pg_extension WHERE extname = 'vector'\")
       print('EXT:', cur.fetchone())
       cur.execute(\"\"\"
           SELECT table_name, column_name, data_type
           FROM information_schema.columns
           WHERE table_schema = 'public' AND table_name IN ('synthetic_cases','audit_events','component_versions')
           ORDER BY table_name, ordinal_position
       \"\"\")
       for row in cur.fetchall(): print('COL:', row)
       cur.execute(\"\"\"
           SELECT conname, contype, pg_get_constraintdef(oid)
           FROM pg_constraint
           WHERE conrelid IN ('synthetic_cases'::regclass, 'audit_events'::regclass, 'component_versions'::regclass)
           ORDER BY conname
       \"\"\")
       for row in cur.fetchall(): print('CON:', row)
       cur.execute(\"\"\"
           SELECT tablename, indexname FROM pg_indexes
           WHERE schemaname = 'public' ORDER BY tablename, indexname
       \"\"\")
       for row in cur.fetchall(): print('IDX:', row)
   "
   ```
   - **Pass condition:** `EXT` has `vector` (`>= 0.8.2`); `id`/`case_record_id` are `uuid`; `structured_metadata` columns are `jsonb`; `CREATED/UPDATED/EVENT` timestamps are `timestamp with time zone`; `fk_audit_events_case_record_id_synthetic_cases` shows `ON DELETE RESTRICT`; all check/unique/index constraints exist.

5. **Run PostgreSQL CRUD, constraint, `ON DELETE RESTRICT`, append-only guard & rollback check (synthetic data only):**
   - Insert `SyntheticCaseRecord` + `AuditEventRecord` via `AppendOnlyAuditService.create_case_with_audit_event(...)` inside `transaction_scope` and read back JSONB/UUID fields.
   - Verify `DELETE FROM synthetic_cases WHERE id = ...` fails (`IntegrityError` due to `ON DELETE RESTRICT`).
   - Verify `is_synthetic_only=False` and `length(input_hash) != 64` raise DB `IntegrityError`.
   - Verify failed `transaction_scope` rolls back cleanly leaving zero partial rows, and ORM mutation/delete raises `AuditAppendOnlyViolationError`.
   - Test `check_database_readiness()` directly against live PG (`ready=True`, `migration_status='head'`).

6. **Verify live API startup, `/health`, `/ready` (`200` and `503`), and clean shutdown against PostgreSQL:**
   ```powershell
   # Start API in backend/:
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
   - Call `GET http://127.0.0.1:8000/` -> `200`
   - Call `GET http://127.0.0.1:8000/health` -> `200`
   - Call `GET http://127.0.0.1:8000/ready` -> `200` (`status="ready"`, `database_status="ok"`, `migration_status="head"`, `current_revision="20261217_0001"`)
   - Call `POST http://127.0.0.1:8000/api/v1/cases/evaluate` -> `200` (`treatment_recommendation_emitted=false`, `human_review_status="pending_clinician_review"`)
   - Verify `503` recovery: start second API process on port `8001` with unreachable `TC_DATABASE_URL` -> `/health` stays `200`, `/ready` returns `503` (`not_ready`, `unavailable`, zero password leakage).
   - Send `SIGINT` / terminate cleanly -> confirm stdout JSON shutdown log emits cleanly without traceback.

---

## 5. Execution Options Comparison (Zero Provisioning Performed)

| Criterion | Option A: GitHub Actions PostgreSQL Container (`pgvector:0.8.7-pg16`) | Option B: Isolated Hosted Dev PostgreSQL 16 + `pgvector` (Free Tier) | Option C: Isolated Local Windows PostgreSQL 16 + `pgvector` (No Docker) |
|---|---|---|---|
| **Cost** | ₹0 (standard runner) | ₹0 on free developer tier *(verify PG16 + `pgvector >= 0.8.2`)* | ₹0 |
| **Security & Credentials** | Ephemeral CI-only credentials; zero host data | Dedicated synthetic-only dev DB, TLS (`sslmode=require`), env-only creds | Loopback only; shares admin OS with host PG18 |
| **Laptop RAM / CPU Impact** | Zero local load | Near-zero local load (ideal for 8 GB RAM Windows laptop) | High risk/load alongside running `postgresql-x64-18` |
| **Reproducibility** | Exact `0.8.7-pg16` container every push/PR | Depends on provider's minor PG16 & `pgvector` build | Low on Windows (official PG installer lacks prebuilt `pgvector` DLL) |
| **Cleanup** | Automatic container teardown | Single DB/project deletion | Complex Windows service/port/registry cleanup |
| **Satisfies Stage A PG Criteria?** | **Yes** *(once `pytest` PG integration tests + `/ready` HTTP check are added to CI)* | **Yes** *(if provider runs PG 16 + `pgvector >= 0.8.2`)* | Risky without Docker; not worth PG18 interference |

### Recommended Next Step
1. **Safest practical workflow:** Use **Option B (an isolated free-tier hosted PostgreSQL 16 + `pgvector >= 0.8.2` development URL using synthetic data only)** for immediate interactive Stage A runtime verification from this 8 GB Windows laptop, **paired with Option A (GitHub Actions `pgvector/pgvector:0.8.7-pg16`)** once commits/pushes are authorized.
2. **Pre-Stage-B code test gap to close (only after approval):** Add an opt-in PostgreSQL integration test module (or parameterized fixture activated when `TC_TEST_POSTGRES_URL` / PG `TC_DATABASE_URL` is provided) testing live `UUID`, `JSONB`, `ON DELETE RESTRICT`, `AppendOnlyAuditService`, rollback, `pgvector` version `>= 0.8.2`, and live `/ready` (`200`) in both interactive Stage A verification and GitHub Actions CI.

---

## 6. Remaining Blockers

Stage A remains **`BLOCKED`** until:
1. Real **PostgreSQL 16 + `pgvector >= 0.8.2`** runtime execution completes Sections 4 Steps 1–6 cleanly (`pg_extension`, `alembic upgrade head`, `UUID`/`JSONB`/`RESTRICT` FK, audit rollback, `/health`, `/ready` `200`/`503`).
2. PostgreSQL-backed integration checks (not SQLite alone) and **GitHub Actions CI** execute and pass cleanly.

**Stage B must NOT begin until these blockers are resolved.**


---

## Stage A Closure Addendum (2026-12-18)

> **Historical Preservation Notice:** Sections 1–6 above preserve the exact pre-CI audit record and historical test notes prior to remote CI execution.

- **Final Stage A Verdict:** **`PASS`** (superseding the pre-CI `BLOCKED` gate above).
- **Verified Commit & Run:** `1081fea6f52d7e9ce7e42b1cde10734c545de90e` on GitHub Actions Run **`50129791507`** (`completed / success`).
- **Observed Remote CI Results:**
  - `PostgreSQL 16.16` (`server_version_num=160016`) + `pgvector 0.8.7` (`0.8.2 <= extversion < 1.0.0`).
  - Clean-database `alembic upgrade head` (`20261217_0001`).
  - **`5/5` PostgreSQL integration tests passed (`0` skipped)**.
  - **`53/53` non-PostgreSQL tests passed**, `pip check` clean, `ruff check` clean.
  - Live Uvicorn `/health` (`200`) and `/ready` (`200`) probes passed.
  - Host PostgreSQL 18 untouched; no local Docker required.
