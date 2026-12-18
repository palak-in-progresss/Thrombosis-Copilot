# Thrombosis Copilot — Stage A Final Read-Only Code & CI Audit
## PostgreSQL Integration Tests & GitHub Actions Workflow

**Audit Date:** 17 December 2026 *(Updated post Final PostgreSQL Test Hardening Pass)*  
**Scope:** Audit & post-audit hardening verification of PostgreSQL integration tests and [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) without changing architecture, Docker files, or PG 18.  
**Baseline:** `53` unit/mock/SQLite tests passing locally (including automated fail-closed guard test `test_postgres_test_guard_fails_closed_and_protects_host_databases`), `5` PostgreSQL integration tests skipping locally cleanly when `TC_TEST_DATABASE_URL` is unset, live PostgreSQL 16 + `pgvector >= 0.8.2` execution **not yet performed**, remote GitHub Actions **not yet triggered**.

---

## 1. Requirement-by-Requirement Audit Matrix (1–14)

| # | Audit Requirement | Status | Exact File & Line References | Exact Findings & Hardening State |
|---|---|---|---|---|
| 1 | PostgreSQL suite uses only `TC_TEST_DATABASE_URL` | **PASS** | [`test_postgres_integration.py`](../../backend/tests/test_postgres_integration.py#L87-L145) | Suite reads `TC_TEST_DATABASE_URL` exclusively for PG connection fixtures (`TC_DATABASE_URL` is temporarily bound via `monkeypatch` strictly inside `/ready` tests). |
| 2 | SQLite cannot silently substitute for PostgreSQL | **PASS** | [`test_postgres_integration.py`](../../backend/tests/test_postgres_integration.py#L61-L102) | Refuses empty URL (`pytest.fail` in CI / `pytest.skip` locally) and asserts `url_obj.get_backend_name() == "postgresql"`. |
| 3 | CI fails if PostgreSQL suite is skipped or not executed | **PASS** *(remote CI unexecuted)* | [`test_postgres_integration.py`](../../backend/tests/test_postgres_integration.py#L87-L102), [`ci.yml`](../../.github/workflows/ci.yml#L34), [`#L130-L147`](../../.github/workflows/ci.yml#L130-L147) | Missing `TC_TEST_DATABASE_URL` calls `pytest.fail` when `TC_REQUIRE_POSTGRES_INTEGRATION=true` or `GITHUB_ACTIONS=true`; CI JUnit guard asserts `tests >= 5` and `skipped == 0`. |
| 4 | PostgreSQL test database is isolated and disposable | **PASS (Resolved in code; CI/PG runtime pending)** | [`ci.yml`](../../.github/workflows/ci.yml#L13-L32), [`test_postgres_integration.py`](../../backend/tests/test_postgres_integration.py#L53-L145) | Resolved: `assert_disposable_postgres_url()` rejects missing DB names and any DB name not matching disposable test/CI patterns (`_test`, `_ci`, `_scratch`, `_ephemeral`, `_tmp`), enforced before every cleanup/downgrade. |
| 5 | Cannot accidentally modify user's host PostgreSQL 18 DB | **PASS (Hardened)** | [`test_postgres_integration.py`](../../backend/tests/test_postgres_integration.py#L59-L95) | Hardened: unconditionally blocks `""`, `0.0.0.0`, `127.0.0.1`, `localhost`, `::1` on port `5432` outside `GITHUB_ACTIONS` (removed override env bypass); verified by `test_postgres_test_guard_fails_closed_and_protects_host_databases`. |
| 6 | Migration-from-zero genuinely tested on empty database/schema | **PASS (Scope Clarified; PG/CI runtime pending)** | [`ci.yml`](../../.github/workflows/ci.yml#L98-L128), [`test_postgres_integration.py`](../../backend/tests/test_postgres_integration.py#L168-L216), [`0001_initial_phase2a1_foundation.py`](../../backend/alembic/versions/0001_initial_phase2a1_foundation.py#L283-L305) | Resolved distinction: CI Step `Run Alembic migrations` (`ci.yml#L98-L128`) migrates the empty `thrombosis_copilot_ci` service DB from zero; `test_postgres_version_pgvector_and_alembic_migration_from_zero` inspects `had_alembic_version` & `vector_preexisting` so it does not claim fresh extension creation on an already-migrated DB. |
| 7 | PostgreSQL 16+ and installed `pgvector >= 0.8.2` verified | **PASS** *(code ready; PG runtime pending)* | [`ci.yml`](../../.github/workflows/ci.yml#L72-L86), [`#L111-L116`](../../.github/workflows/ci.yml#L111-L116), [`test_postgres_integration.py`](../../backend/tests/test_postgres_integration.py#L168-L216) | Numerically parses `server_version_num >= 160000` and `(0, 8, 2) <= ext_ver < (1, 0, 0)` (not trusting image tag alone). |
| 8 | Native UUID, JSONB, constraints, indexes, runtime `ON DELETE RESTRICT` | **PASS (Resolved in code; PG runtime pending)** | [`test_postgres_integration.py`](../../backend/tests/test_postgres_integration.py#L218-L398) | Resolved: verifies `UUID`/`JSONB`/`pg_indexes`, `UNIQUE` (`synthetic_case_id`, `(component_type, component_identifier, version_identifier)`), SHA-256 `length=64` `CHECK` (`canonical_input_sha256`, `input_hash`, `output_hash`), `is_synthetic_only`/`component_type` `CHECK`, and SQL + ORM `DELETE` `ON DELETE RESTRICT` `IntegrityError`. |
| 9 | Append-only audit behaviour & transaction rollback verified | **PASS** *(PG runtime pending)* | [`test_postgres_integration.py`](../../backend/tests/test_postgres_integration.py#L400-L473) | Tests `AppendOnlyAuditService`, `before_flush` ORM guard (`update`/`delete`), `AuditValidationError`, and downstream exception rollback. |
| 10 | `/health` remains database-independent | **PASS** | [`health.py`](../../backend/app/api/health.py#L23-L31), [`test_health.py`](../../backend/tests/test_health.py#L36-L51), [`test_postgres_integration.py`](../../backend/tests/test_postgres_integration.py#L486) | Verified locally across missing and unreachable (`127.0.0.1:1`) DB configurations. |
| 11 | `/ready` returns `200` on head & `503` on unavailable/unconfigured/uninitialized/mismatched | **PASS (Resolved in code; PG runtime pending)** | [`session.py`](../../backend/app/db/session.py#L181-L265), [`health.py`](../../backend/app/api/health.py#L34-L57), [`test_postgres_integration.py`](../../backend/tests/test_postgres_integration.py#L475-L572) | Resolved: tests `200`, `503 unconfigured`, `503 unavailable`, `503 uninitialized` (`DROP TABLE alembic_version` + `alembic stamp` restoration), and `503 mismatch` directly on PG. |
| 12 | Multiple Alembic heads handled deterministically | **PASS** *(PG runtime pending)* | [`session.py`](../../backend/app/db/session.py#L165-L256), [`test_health.py`](../../backend/tests/test_health.py#L141-L185), [`test_postgres_integration.py`](../../backend/tests/test_postgres_integration.py#L535-L561) | Uses sorted `get_expected_alembic_heads()` and `MigrationContext.get_current_heads()`, catching `(SQLAlchemyError, CommandError)` without 500 errors. |
| 13 | CI ordering, service health checks, env vars, test selection, JUnit & HTTP probe | **PASS (Resolved in code; CI unexecuted)** | [`ci.yml`](../../.github/workflows/ci.yml#L12-L198) | Resolved: CI runs `-m postgres` (JUnit `skipped == 0`) followed by `-m "not postgres"` (eliminating duplicate PG test runs) and captures/prints Uvicorn stdout/stderr diagnostics if the `/health`/`/ready` probe fails. |
| 14 | All tests use synthetic data only | **PASS** | [`test_postgres_integration.py`](../../backend/tests/test_postgres_integration.py#L268), [`#L384`](../../backend/tests/test_postgres_integration.py#L384), [`#L454`](../../backend/tests/test_postgres_integration.py#L454) | Only `SYNTH-*` synthetic test records and placeholder metadata are used. |

---

## 2. Audit Findings Resolution Log

1. **Disposable DB Guard & Host PG 18 Protection:** Resolved via `assert_disposable_postgres_url()` and removal of the `localhost:5432` override env bypass outside CI.
2. **Migration-from-Zero Clarity:** Preserved CI Step `Run Alembic migrations` on fresh empty `thrombosis_copilot_ci` and updated `test_postgres_version_pgvector_and_alembic_migration_from_zero` to track `had_alembic_version` & `vector_preexisting` explicitly.
3. **CI Diagnostics & No Duplicate PG Suite:** Split `-m postgres` JUnit check (`skipped == 0`) from `-m "not postgres"` unit/mock suite and added Uvicorn stdout/stderr dump on HTTP probe failure.
4. **PostgreSQL Constraint & Uninitialized `/ready` Coverage (Code Ready; Runtime Pending):** Added PostgreSQL assertions for `UNIQUE`, SHA-256 `length=64` `CHECK`, and `alembic_version`-absent `/ready` `503`.
5. **Automated Fail-Closed Guard Unit Test:** Added `test_postgres_test_guard_fails_closed_and_protects_host_databases` inside [`backend/tests/test_database_and_audit.py`](../../backend/tests/test_database_and_audit.py).

---

## 3. Fail-Closed Guard Assessment

- Executing `TC_REQUIRE_POSTGRES_INTEGRATION=true pytest -q -m postgres` without `TC_TEST_DATABASE_URL` returns `exit code 1` (`refusal to run`), which proves fail-closed configuration refusal rather than a passing test suite.
- `test_postgres_test_guard_fails_closed_and_protects_host_databases` inside [`backend/tests/test_database_and_audit.py`](../../backend/tests/test_database_and_audit.py) automates this check as part of the regular `53`-test passing local suite.

---

## 4. Safety Verdict for CI Workflow Execution

- **Is [`.github/workflows/ci.yml`](../../.github/workflows/ci.yml) safe to trigger?** **Yes.** Runs on an isolated GitHub Actions runner with an ephemeral `pgvector/pgvector:0.8.7-pg16` database, disposable CI-only credentials (`tc_ci_user` / `tc_ci_password_only`), zero external LLM/clinical calls, and zero access to host PostgreSQL 18.
- **Current CI execution status:** **Not yet run** (no Git commit/push permitted).

---

## 5. Exact Remaining Actions Before Stage A Closure

1. Execute real **PostgreSQL 16 + `pgvector >= 0.8.2`** runtime verification (either by authorizing GitHub Actions CI run against `pgvector/pgvector:0.8.7-pg16`, or via an isolated `TC_TEST_DATABASE_URL` targeting a dedicated PG 16 + `pgvector >= 0.8.2` disposable test DB).
2. Confirm remote **GitHub Actions CI** completes green (`pip check`, `ruff`, clean PG 16 migration, `5/5` PG tests with `0` skipped, `53/53` unit/mock tests, live `/health` `200` & `/ready` `200`).
3. Only after both pass, close Stage A and begin **Stage B**.


---

## Stage A Closure Addendum (2026-12-18)

> **Historical Preservation Notice:** Sections 1–5 above preserve the exact pre-push read-only code/CI audit findings prior to remote CI execution.

- **Stage A Closure Status:** **`PASS`** — Both remaining pre-closure actions in Section 5 were completed and verified in GitHub Actions Run **`50129791507`** on commit **`1081fea6f52d7e9ce7e42b1cde10734c545de90e`**:
  - `PostgreSQL 16.16` + `pgvector 0.8.7` verified; clean `alembic upgrade head` (`20261217_0001`).
  - **`5/5` PostgreSQL integration tests passed (`0` skipped)** and **`53/53` non-PostgreSQL tests passed**.
  - `pip check` passed, `ruff check` passed, and live Uvicorn `/health` (`200`) & `/ready` (`200`) probes passed.
  - Host PostgreSQL 18 remained untouched and no local Docker was required.
