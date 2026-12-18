"""Real PostgreSQL 16 + pgvector (>= 0.8.2) runtime integration test suite.

Execution rules:
- Uses dedicated environment variable `TC_TEST_DATABASE_URL` (never SQLite fallback).
- Locally skips with an explicit reason when `TC_TEST_DATABASE_URL` is unset.
- Fails loudly in GitHub Actions or when `TC_REQUIRE_POSTGRES_INTEGRATION=true`.
- Blocks non-CI connections to localhost:5432 to protect any pre-existing host PostgreSQL 18.
- Uses synthetic test records only.
"""

from argparse import Namespace
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
import os
import re
from typing import Any
import uuid

from alembic import command
from alembic.config import Config as AlembicConfig
from alembic.runtime.migration import MigrationContext
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import Engine, func, inspect, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError, OperationalError

from app.audit import (
    AppendOnlyAuditService,
    AuditAppendOnlyViolationError,
    AuditEventCreateInput,
    AuditValidationError,
    ComponentVersionCreateInput,
    MetadataAllowlistError,
    SyntheticCaseCreateInput,
    validate_allowlisted_metadata,
)
from app.auth.service import hash_session_token, provision_user
from app.config import BACKEND_DIR, Settings, get_settings
from app.db import (
    create_db_engine,
    create_session_factory,
    get_expected_alembic_heads,
    normalize_database_url,
    reset_database_state,
    transaction_scope,
)
from app.main import app
from app.models import (
    AuditEventRecord,
    AuthAuditEventRecord,
    ComponentType,
    ComponentVersionRecord,
    SyntheticCaseRecord,
    UserRecord,
    UserSessionRecord,
)
from app.orchestration import build_evaluation_orchestrator
from app.rules import MockRulesEngine

pytestmark = pytest.mark.postgres

_DISPOSABLE_TEST_DB_RE = re.compile(
    r"(?:^|_|-)(?:test|ci|scratch|ephemeral|tmp)(?:$|_|-)",
    re.IGNORECASE,
)
_LOCAL_LOOPBACK_HOSTS = frozenset({"", "0.0.0.0", "127.0.0.1", "localhost", "::1"})


def _is_truthy(raw: str | None) -> bool:
    return (raw or "").strip().lower() in {"1", "true", "yes"}


def _parse_semver(version_str: str) -> tuple[int, ...]:
    parts = [int(token) for token in re.findall(r"\d+", version_str)]
    if not parts:
        raise ValueError(f"Could not parse numeric version from '{version_str}'.")
    return tuple(parts)


def assert_disposable_postgres_url(raw_url: str) -> str:
    """Validate that a PostgreSQL test URL targets an isolated test/CI DB and never host PG 18."""
    normalized = normalize_database_url(raw_url)
    url_obj = make_url(normalized)
    if url_obj.get_backend_name() != "postgresql":
        pytest.fail(
            f"TC_TEST_DATABASE_URL must target PostgreSQL, got backend '{url_obj.get_backend_name()}'."
        )

    db_name = (url_obj.database or "").strip()
    if not db_name:
        pytest.fail("TC_TEST_DATABASE_URL must specify an explicit PostgreSQL database name.")
    if not _DISPOSABLE_TEST_DB_RE.search(db_name):
        pytest.fail(
            f"Refusing PostgreSQL test database '{db_name}': name must clearly identify a "
            "disposable test/CI database (e.g., contain '_test' or '_ci')."
        )

    is_ci = _is_truthy(os.getenv("GITHUB_ACTIONS"))
    host = (url_obj.host or "").strip().lower()
    port = url_obj.port or 5432
    if host in _LOCAL_LOOPBACK_HOSTS and port == 5432 and not is_ci:
        pytest.fail(
            "Refusing local host:5432 PostgreSQL target outside CI to protect pre-existing host "
            "PostgreSQL 18. Use an isolated non-5432 PostgreSQL 16 + pgvector test instance."
        )

    return normalized


def resolve_postgres_test_url() -> str:
    """Resolve and validate TC_TEST_DATABASE_URL without falling back to SQLite."""
    require_pg = _is_truthy(os.getenv("TC_REQUIRE_POSTGRES_INTEGRATION")) or _is_truthy(
        os.getenv("GITHUB_ACTIONS")
    )
    raw_url = os.getenv("TC_TEST_DATABASE_URL", "").strip()

    if not raw_url:
        msg = (
            "TC_TEST_DATABASE_URL is not configured; refusing silent SQLite fallback "
            "or connection to host PostgreSQL 18."
        )
        if require_pg:
            pytest.fail(msg)
        pytest.skip(msg)

    return assert_disposable_postgres_url(raw_url)


def _alembic_config(db_url: str, *, x_args: list[str] | None = None) -> AlembicConfig:
    assert_disposable_postgres_url(db_url)
    cmd_opts = Namespace(x=x_args or [])
    cfg = AlembicConfig(str(BACKEND_DIR / "alembic.ini"), cmd_opts=cmd_opts)
    cfg.set_main_option("sqlalchemy.url", db_url)
    return cfg


def _cleanup_synthetic_rows(engine: Engine, pg_url: str) -> None:
    """Delete synthetic test records in FK-safe child-first order on validated test/CI DBs only."""
    assert_disposable_postgres_url(pg_url)
    with engine.begin() as conn:
        insp = inspect(conn)
        tables = set(insp.get_table_names(schema="public"))
        if "auth_audit_events" in tables:
            conn.execute(text("DELETE FROM auth_audit_events"))
        if "user_sessions" in tables:
            conn.execute(text("DELETE FROM user_sessions"))
        if "users" in tables:
            conn.execute(text("DELETE FROM users"))
        if "audit_events" in tables:
            conn.execute(text("DELETE FROM audit_events"))
        if "synthetic_cases" in tables:
            conn.execute(text("DELETE FROM synthetic_cases"))
        if "component_versions" in tables:
            conn.execute(text("DELETE FROM component_versions"))


@pytest.fixture(scope="module")
def pg_url() -> str:
    """Resolve validated PostgreSQL integration URL once per module."""
    return resolve_postgres_test_url()


@pytest.fixture
def pg_engine(pg_url: str) -> Iterator[Engine]:
    """Yield an engine migrated to Alembic head with synthetic rows cleaned per test."""
    engine = create_db_engine(pg_url)
    try:
        cfg = _alembic_config(pg_url, x_args=["require_pgvector=true"])
        command.upgrade(cfg, "head")
        _cleanup_synthetic_rows(engine, pg_url)
        yield engine
    finally:
        _cleanup_synthetic_rows(engine, pg_url)
        engine.dispose()


def test_postgres_version_pgvector_and_alembic_migration_from_zero(pg_url: str) -> None:
    """Verify PostgreSQL 16+, pgvector >= 0.8.2, and clean vs. idempotent Alembic migration."""
    engine = create_db_engine(pg_url)
    try:
        with engine.connect() as conn:
            pg_version_str = conn.execute(text("SELECT version()")).scalar_one()
            server_version_num = int(
                conn.execute(text("SHOW server_version_num")).scalar_one()
            )
            assert server_version_num >= 160000, f"Expected PostgreSQL >= 16, got '{pg_version_str}'"

            avail = conn.execute(
                text("SELECT name, default_version FROM pg_available_extensions WHERE name = 'vector'")
            ).fetchone()
            assert avail is not None, "pgvector extension missing from pg_available_extensions"
            assert _parse_semver(str(avail[1])) >= (0, 8, 2), (
                f"Expected pgvector default_version >= 0.8.2, got {avail[1]}"
            )

            existing_tables = set(inspect(conn).get_table_names(schema="public"))
            had_alembic_version = "alembic_version" in existing_tables
            vector_preexisting = (
                conn.execute(text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")).scalar()
                is not None
            )

        # Clearly distinguish a truly empty DB/schema from an already-migrated DB (e.g., post CI Step).
        # Downgrade+re-upgrade tests idempotent schema lifecycle without claiming fresh extension install
        # when pgvector already existed prior to this test.
        if had_alembic_version:
            _cleanup_synthetic_rows(engine, pg_url)
            down_cfg = _alembic_config(pg_url, x_args=["allow_destructive_downgrade=true"])
            command.downgrade(down_cfg, "base")

        up_cfg = _alembic_config(pg_url, x_args=["require_pgvector=true"])
        command.upgrade(up_cfg, "head")

        with engine.connect() as conn:
            ext_row = conn.execute(
                text("SELECT extname, extversion FROM pg_extension WHERE extname = 'vector'")
            ).fetchone()
            assert ext_row is not None, "pgvector extension is not installed after alembic upgrade"
            ext_ver = _parse_semver(str(ext_row[1]))
            assert ext_ver >= (0, 8, 2) and ext_ver < (1, 0, 0), (
                f"Expected installed pgvector in [0.8.2, 1.0.0), got '{ext_row[1]}'"
            )
            if not had_alembic_version and not vector_preexisting:
                assert ext_ver >= (0, 8, 2)

            current_heads = tuple(sorted(MigrationContext.configure(conn).get_current_heads()))
            assert current_heads == get_expected_alembic_heads()

            table_names = set(inspect(conn).get_table_names(schema="public"))
            assert {
                "alembic_version",
                "synthetic_cases",
                "audit_events",
                "component_versions",
                "users",
                "user_sessions",
                "auth_audit_events",
            }.issubset(table_names)
    finally:
        engine.dispose()


def test_postgres_native_uuid_jsonb_constraints_and_indexes(pg_engine: Engine) -> None:
    """Verify native PostgreSQL UUID, JSONB, constraints, and index definitions at runtime."""
    with pg_engine.connect() as conn:
        col_rows = conn.execute(
            text(
                """
                SELECT table_name, column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name IN ('synthetic_cases', 'audit_events', 'component_versions')
                """
            )
        ).fetchall()
        col_types = {(t, c): dt for t, c, dt in col_rows}

        assert col_types[("synthetic_cases", "id")] == "uuid"
        assert col_types[("synthetic_cases", "created_at")] == "timestamp with time zone"
        assert col_types[("audit_events", "id")] == "uuid"
        assert col_types[("audit_events", "case_record_id")] == "uuid"
        assert col_types[("audit_events", "structured_metadata")] == "jsonb"
        assert col_types[("component_versions", "id")] == "uuid"
        assert col_types[("component_versions", "structured_metadata")] == "jsonb"

        index_rows = conn.execute(
            text("SELECT tablename, indexname FROM pg_indexes WHERE schemaname = 'public'")
        ).fetchall()
        indexes = {(t, idx) for t, idx in index_rows}
        assert ("synthetic_cases", "ix_synthetic_cases_synthetic_case_id") in indexes
        assert ("synthetic_cases", "ix_synthetic_cases_canonical_input_sha256") in indexes
        assert ("audit_events", "ix_audit_events_case_record_id") in indexes
        assert ("audit_events", "ix_audit_events_case_record_id_event_ts") in indexes
        assert ("component_versions", "ix_component_versions_component_type") in indexes

        fk_def = conn.execute(
            text(
                """
                SELECT pg_get_constraintdef(oid)
                FROM pg_constraint
                WHERE conname = 'fk_audit_events_case_record_id_synthetic_cases'
                """
            )
        ).scalar_one()
        assert "ON DELETE RESTRICT" in fk_def

    # Native UUID + JSONB operator roundtrip
    factory = create_session_factory(pg_engine)
    service = AppendOnlyAuditService()
    with transaction_scope(factory) as session:
        case_row, event_row = service.create_case_with_audit_event(
            session,
            SyntheticCaseCreateInput(
                synthetic_case_id="SYNTH-PG-JSONB-01",
                canonical_input_sha256="a" * 64,
                input_schema_version="0.1.0-wp5",
                processing_status="completed_mock_evaluation",
            ),
            AuditEventCreateInput(
                event_type="postgres_jsonb_probe",
                input_hash="a" * 64,
                output_hash="b" * 64,
                synthetic_case_id="SYNTH-PG-JSONB-01",
                structured_metadata={"nested": {"flag": True}, "pathway": "ash_topic6"},
            ),
        )
        assert isinstance(case_row.id, uuid.UUID)
        assert isinstance(event_row.id, uuid.UUID)

        extracted = session.execute(
            text("SELECT structured_metadata->'nested'->>'flag' FROM audit_events WHERE id = :eid"),
            {"eid": event_row.id},
        ).scalar_one()
        assert extracted == "true"

        ver_row = service.register_component_version(
            session,
            ComponentVersionCreateInput(
                component_type=ComponentType.RULESET,
                component_identifier="pg_ash_topic6_placeholder",
                version_identifier="0.0.0-placeholder",
                structured_metadata={"jsonb_verified": True},
            ),
        )
        assert isinstance(ver_row.id, uuid.UUID)
        assert ver_row.structured_metadata["jsonb_verified"] is True

    # PostgreSQL CHECK constraints reject non-synthetic flag, invalid hash lengths, and invalid types
    with pytest.raises(IntegrityError), transaction_scope(factory) as session:
        session.add(
            SyntheticCaseRecord(
                synthetic_case_id="SYNTH-PG-BAD-BOOL",
                is_synthetic_only=False,
                canonical_input_sha256="c" * 64,
                input_schema_version="0.1.0-wp5",
                processing_status="completed_mock_evaluation",
            )
        )

    with pytest.raises(IntegrityError), transaction_scope(factory) as session:
        session.add(
            SyntheticCaseRecord(
                synthetic_case_id="SYNTH-PG-BAD-HASH",
                is_synthetic_only=True,
                canonical_input_sha256="too-short",
                input_schema_version="0.1.0-wp5",
                processing_status="completed_mock_evaluation",
            )
        )

    with pytest.raises(IntegrityError), transaction_scope(factory) as session:
        session.add(
            AuditEventRecord(
                event_type="bad_hash_probe",
                input_hash="short-hash",
                structured_metadata={},
            )
        )

    with pytest.raises(IntegrityError), transaction_scope(factory) as session:
        session.add(
            AuditEventRecord(
                event_type="bad_output_hash_probe",
                input_hash="a" * 64,
                output_hash="short-output-hash",
                structured_metadata={},
            )
        )

    with pytest.raises(IntegrityError), transaction_scope(factory) as session:
        session.add(
            ComponentVersionRecord(
                component_type="invalid_component_type",
                component_identifier="bad",
                version_identifier="0.0.1",
                structured_metadata={},
            )
        )

    # PostgreSQL UNIQUE constraints reject duplicate synthetic_case_id and duplicate component version
    with pytest.raises(IntegrityError), transaction_scope(factory) as session:
        session.add(
            SyntheticCaseRecord(
                synthetic_case_id="SYNTH-PG-JSONB-01",
                is_synthetic_only=True,
                canonical_input_sha256="z" * 64,
                input_schema_version="0.1.0-wp5",
                processing_status="completed_mock_evaluation",
            )
        )

    with pytest.raises(IntegrityError), transaction_scope(factory) as session:
        session.add(
            ComponentVersionRecord(
                component_type=ComponentType.RULESET.value,
                component_identifier="pg_ash_topic6_placeholder",
                version_identifier="0.0.0-placeholder",
                structured_metadata={},
            )
        )


def test_postgres_on_delete_restrict_blocks_case_deletion(pg_engine: Engine) -> None:
    """Confirm PostgreSQL rejects deleting a referenced SyntheticCaseRecord via ON DELETE RESTRICT."""
    factory = create_session_factory(pg_engine)
    service = AppendOnlyAuditService()

    with transaction_scope(factory) as session:
        case_row, event_row = service.create_case_with_audit_event(
            session,
            SyntheticCaseCreateInput(
                synthetic_case_id="SYNTH-PG-RESTRICT-01",
                canonical_input_sha256="d" * 64,
                input_schema_version="0.1.0-wp5",
                processing_status="completed_mock_evaluation",
            ),
            AuditEventCreateInput(
                event_type="restrict_test_event",
                input_hash="d" * 64,
                synthetic_case_id="SYNTH-PG-RESTRICT-01",
            ),
        )
        case_uuid = case_row.id
        event_uuid = event_row.id

    with pytest.raises(IntegrityError), transaction_scope(factory) as session:
        session.execute(
            text("DELETE FROM synthetic_cases WHERE id = :cid"),
            {"cid": case_uuid},
        )

    with pytest.raises(IntegrityError), transaction_scope(factory) as session:
        loaded_case = session.get(SyntheticCaseRecord, case_uuid)
        assert loaded_case is not None
        session.delete(loaded_case)

    with transaction_scope(factory) as session:
        assert session.get(SyntheticCaseRecord, case_uuid) is not None
        assert session.get(AuditEventRecord, event_uuid) is not None


def test_postgres_append_only_audit_and_atomic_rollback(pg_engine: Engine) -> None:
    """Verify append-only protection and atomic rollback behavior against real PostgreSQL."""
    factory = create_session_factory(pg_engine)
    service = AppendOnlyAuditService()

    with transaction_scope(factory) as session:
        event_row = service.append_event(
            session,
            AuditEventCreateInput(
                event_type="pg_append_only_initial",
                input_hash="e" * 64,
                output_hash="f" * 64,
                model_identifier="mock-non-clinical-v0",
                prompt_version="0.0.0-placeholder",
            ),
        )
        event_uuid = event_row.id

    with pytest.raises(AuditAppendOnlyViolationError):
        service.update_event(event_uuid, event_type="tampered")
    with pytest.raises(AuditAppendOnlyViolationError):
        service.delete_event(event_uuid)

    with pytest.raises(AuditAppendOnlyViolationError), transaction_scope(factory) as session:
        loaded = service.get_event(session, event_uuid)
        assert loaded is not None
        loaded.event_type = "tampered_via_orm"

    with pytest.raises(AuditAppendOnlyViolationError), transaction_scope(factory) as session:
        loaded = service.get_event(session, event_uuid)
        assert loaded is not None
        session.delete(loaded)

    with transaction_scope(factory) as session:
        persisted = service.get_event(session, event_uuid)
        assert persisted is not None
        assert persisted.event_type == "pg_append_only_initial"

    # Failed transaction after atomic create leaves zero partial rows in PostgreSQL
    bad_case = SyntheticCaseCreateInput(
        synthetic_case_id="SYNTH-PG-ROLLBACK-01",
        canonical_input_sha256="1" * 64,
        input_schema_version="0.1.0-wp5",
        processing_status="completed_mock_evaluation",
    )
    bad_event = AuditEventCreateInput(
        event_type="pg_rollback_event",
        input_hash="1" * 64,
        synthetic_case_id="SYNTH-PG-ROLLBACK-01",
        structured_metadata={"raw_payload": {"forbidden": True}},
    )
    with pytest.raises(AuditValidationError), transaction_scope(factory) as session:
        service.create_case_with_audit_event(session, bad_case, bad_event)

    with pytest.raises(RuntimeError, match="downstream pg failure"), transaction_scope(factory) as s:
        service.create_case_with_audit_event(
            s,
            bad_case,
            AuditEventCreateInput(
                event_type="pg_rollback_event",
                input_hash="1" * 64,
                synthetic_case_id="SYNTH-PG-ROLLBACK-01",
            ),
        )
        raise RuntimeError("downstream pg failure")

    with transaction_scope(factory) as session:
        found = session.scalars(
            select(SyntheticCaseRecord).where(
                SyntheticCaseRecord.synthetic_case_id == "SYNTH-PG-ROLLBACK-01"
            )
        ).all()
        assert found == []


def test_postgres_health_and_readiness_endpoints(
    pg_engine: Engine, pg_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify /health and /ready (200 head, 503 unconfigured/unavailable/mismatch/multi-head) on PG."""
    expected_head = ",".join(get_expected_alembic_heads())

    reset_database_state()
    get_settings.cache_clear()
    try:
        # 1. Valid migrated PostgreSQL with TC_REQUIRE_PGVECTOR=true -> /health 200 and /ready 200
        monkeypatch.setenv("TC_DATABASE_URL", pg_url)
        monkeypatch.setenv("TC_REQUIRE_PGVECTOR", "true")
        monkeypatch.setenv("TC_EXPOSE_PUBLIC_READINESS_DETAILS", "true")
        get_settings.cache_clear()
        with TestClient(app) as client:
            assert client.get("/health").status_code == 200
            r_ready = client.get("/ready")
            assert r_ready.status_code == 200
            body = r_ready.json()
            assert body["status"] == "ready"
            assert body["database_status"] == "ok"
            assert body["migration_status"] == "head"
            assert body["pgvector_status"] == "ok"
            assert body["pgvector_version"] is not None
            assert body["current_revision"] == expected_head

        # 2. Unconfigured DB -> /health 200 and /ready 503
        monkeypatch.delenv("TC_DATABASE_URL", raising=False)
        get_settings.cache_clear()
        reset_database_state()
        with TestClient(app) as client:
            assert client.get("/health").status_code == 200
            r_unconf = client.get("/ready")
            assert r_unconf.status_code == 503
            assert r_unconf.json()["database_status"] == "unconfigured"

        # 3. Unreachable PostgreSQL -> /health 200 and /ready 503
        monkeypatch.setenv("TC_DATABASE_URL", "postgresql://tc:secretpw@127.0.0.1:1/missing")
        monkeypatch.setenv("TC_DATABASE_CONNECT_TIMEOUT_SECONDS", "1")
        get_settings.cache_clear()
        reset_database_state()
        with TestClient(app) as client:
            assert client.get("/health").status_code == 200
            r_down = client.get("/ready")
            assert r_down.status_code == 503
            assert r_down.json()["database_status"] == "unavailable"
            assert "secretpw" not in r_down.json()["detail"]

        # 4. Uninitialized (alembic_version absent), mismatch, and multiple Alembic heads on PG
        monkeypatch.setenv("TC_DATABASE_URL", pg_url)
        get_settings.cache_clear()
        reset_database_state()
        try:
            with pg_engine.begin() as conn:
                conn.execute(text("DROP TABLE IF EXISTS alembic_version"))
            with TestClient(app) as client:
                r_uninit = client.get("/ready")
                assert r_uninit.status_code == 503
                body_uninit = r_uninit.json()
                assert body_uninit["database_status"] == "ok"
                assert body_uninit["migration_status"] == "uninitialized"

            command.stamp(_alembic_config(pg_url), expected_head)

            with pg_engine.begin() as conn:
                conn.execute(text("UPDATE alembic_version SET version_num = 'wrong_pg_rev'"))
            with TestClient(app) as client:
                r_mismatch = client.get("/ready")
                assert r_mismatch.status_code == 503
                assert r_mismatch.json()["migration_status"] == "mismatch"

            monkeypatch.setattr(
                "app.db.session.get_expected_alembic_heads",
                lambda: ("head_a", "head_b"),
            )
            with pg_engine.begin() as conn:
                conn.execute(text("DELETE FROM alembic_version"))
                conn.execute(text("INSERT INTO alembic_version (version_num) VALUES ('head_a')"))
            with TestClient(app) as client:
                r_multi_partial = client.get("/ready")
                assert r_multi_partial.status_code == 503
                assert r_multi_partial.json()["migration_status"] == "mismatch"
                assert r_multi_partial.json()["current_revision"] == "head_a"

            with pg_engine.begin() as conn:
                conn.execute(text("INSERT INTO alembic_version (version_num) VALUES ('head_b')"))
            with TestClient(app) as client:
                r_multi_ok = client.get("/ready")
                assert r_multi_ok.status_code == 200
                assert r_multi_ok.json()["migration_status"] == "head"
                assert r_multi_ok.json()["current_revision"] == "head_a,head_b"
        finally:
            with pg_engine.connect() as conn:
                has_ver_table = "alembic_version" in set(inspect(conn).get_table_names(schema="public"))
            if not has_ver_table:
                command.stamp(_alembic_config(pg_url), expected_head)
            else:
                with pg_engine.begin() as conn:
                    conn.execute(text("DELETE FROM alembic_version"))
                    conn.execute(
                        text("INSERT INTO alembic_version (version_num) VALUES (:head)"),
                        {"head": expected_head},
                    )
    finally:
        reset_database_state()
        get_settings.cache_clear()


# ---------------------------------------------------------------------------
# Phase 2B.1 Stage B — Step B2 PostgreSQL Persistence & Reconstruction Tests
# ---------------------------------------------------------------------------


def _b2_pg_payload(*, case_id: str, age: int = 64, active_bleeding: str = "known") -> dict[str, Any]:
    return {
        "synthetic_case_id": case_id,
        "synthetic_data_attestation": True,
        "schema_version": "0.1.0-wp5",
        "clinical_question_type": {"state": "known", "value": "acute_vte_treatment"},
        "age_years": {"state": "known", "value": age, "unit": "years"},
        "adult_scope_status": {"state": "known", "value": "adult_candidate"},
        "cancer_diagnosis_status": {"state": "known", "value": "confirmed"},
        "cancer_activity_status": {"state": "known", "value": "active"},
        "vte_diagnosis_status": {"state": "known", "value": "objectively_confirmed"},
        "vte_event_context": {"state": "known", "value": "acute_initial"},
        "currently_receiving_anticoagulation": {"state": "known", "value": "no"},
        "active_bleeding_status": (
            {"state": "known", "value": "absent"}
            if active_bleeding == "known"
            else {"state": active_bleeding}
        ),
        "platelet_count_10e9_per_l": {"state": "known", "value": 210.0, "unit": "10^9/L"},
        "pregnancy_status": {"state": "not_applicable"},
    }


def _login_pg_client(
    client: TestClient,
    engine: Engine,
    *,
    username: str,
    password: str = "Pg-Integration-Auth-Secret-2026!",
) -> dict[str, str]:
    factory = create_session_factory(engine)
    with factory() as session, session.begin():
        provision_user(session, username=username, password=password)
    app.state.login_rate_limiter.reset()
    resp = client.post(
        "/api/v1/auth/login",
        json={"username": username, "password": password},
    )
    assert resp.status_code == 200
    return {"X-CSRF-Token": resp.json()["csrf_token"]}


def test_postgres_b2_persist_reconstruct_duplicates_and_conflicts(
    pg_engine: Engine, pg_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify PostgreSQL persistence, repeated identical events, HTTP 409 conflicts, and reconstruction."""
    reset_database_state()
    get_settings.cache_clear()
    monkeypatch.setenv("TC_DATABASE_URL", pg_url)
    get_settings.cache_clear()

    try:
        with TestClient(app, base_url="https://testserver") as client:
            csrf_headers = _login_pg_client(client, pg_engine, username="pg_b2_reviewer")
            payload = _b2_pg_payload(case_id="SYNTH-PG-B2-001", age=66)
            r1 = client.post("/api/v1/evaluations", json=payload, headers=csrf_headers)
            assert r1.status_code == 200
            b1 = r1.json()
            assert b1["persistence_status"] == "persisted"
            assert b1["disposition"] == "completed_mock_only"

            # Repeated identical input appends second immutable audit event preserving single case
            r2 = client.post("/api/v1/evaluations", json=payload, headers=csrf_headers)
            assert r2.status_code == 200
            b2 = r2.json()
            assert b2["case_record_id"] == b1["case_record_id"]
            assert b2["audit_event_id"] != b1["audit_event_id"]
            assert b2["output_hash"] == b1["output_hash"]

            # Conflicting input hash on same synthetic_case_id -> 409
            r_conf = client.post(
                "/api/v1/evaluations",
                json=_b2_pg_payload(case_id="SYNTH-PG-B2-001", age=75),
                headers=csrf_headers,
            )
            assert r_conf.status_code == 409

            # Single evaluation & full chronological history reconstruction
            get_eval = client.get(f"/api/v1/evaluations/{b1['audit_event_id']}")
            assert get_eval.status_code == 200
            rec = get_eval.json()
            assert rec["integrity_verified"] is True
            assert rec["reconstructed_without_reexecution"] is True
            assert rec["snapshot"]["raw_payload_logged"] is False
            assert len(rec["registered_component_versions"]) == 7

            get_case = client.get("/api/v1/cases/SYNTH-PG-B2-001")
            assert get_case.status_code == 200
            assert get_case.json()["audit_event_count"] == 2

            get_hist = client.get("/api/v1/cases/SYNTH-PG-B2-001/audit")
            assert get_hist.status_code == 200
            assert get_hist.json()["total_events"] == 2
            assert get_hist.json()["integrity_verified_all"] is True
    finally:
        reset_database_state()
        get_settings.cache_clear()


def test_postgres_b2_version_checksum_conflict_and_atomic_rollback(
    pg_engine: Engine, pg_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify component checksum conflict returns 409 and mid-write failure rolls back atomically on PG."""
    factory = create_session_factory(pg_engine)
    service = AppendOnlyAuditService()

    # 1. Seed conflicting ruleset checksum on PG
    meta = MockRulesEngine(mode="not_configured").ruleset_metadata()
    with factory() as session, session.begin():
        service.register_component_version(
            session,
            ComponentVersionCreateInput(
                component_type=ComponentType.RULESET,
                component_identifier=meta.ruleset_id,
                version_identifier=meta.ruleset_version,
                revision_or_checksum="a" * 64,
            ),
        )

    reset_database_state()
    get_settings.cache_clear()
    monkeypatch.setenv("TC_DATABASE_URL", pg_url)
    get_settings.cache_clear()
    try:
        with TestClient(app, base_url="https://testserver") as client:
            csrf_headers = _login_pg_client(
                client, pg_engine, username="pg_conflict_reviewer"
            )
            resp = client.post(
                "/api/v1/evaluations",
                json=_b2_pg_payload(case_id="SYNTH-PG-CONFLICT-01"),
                headers=csrf_headers,
            )
            assert resp.status_code == 409

        with factory() as session:
            assert session.scalar(select(func.count()).select_from(SyntheticCaseRecord)) == 0
            assert session.scalar(select(func.count()).select_from(AuditEventRecord)) == 0

        # 2. Mid-transaction persistence error rolls back synthetic_cases & component_versions
        # Isolate from Part 1's conflicting ruleset seed so ensure_component_versions succeeds
        # and execution reaches the injected OperationalError in append_event.
        rollback_settings = Settings(rules_version="0.0.0-pg-rollback-check")
        orch = build_evaluation_orchestrator(settings=rollback_settings)
        pkg = orch.evaluate(_b2_pg_payload(case_id="SYNTH-PG-ROLLBACK-01"))
        append_calls = {"count": 0}
        with factory() as session:
            with (
                pytest.raises(OperationalError, match="simulated pg write error"),
                session.begin(),
            ):
                orig_append = service.append_event

                def _fail_append(*_a: Any, **_kw: Any) -> Any:
                    append_calls["count"] += 1
                    raise OperationalError("INSERT", {}, RuntimeError("simulated pg write error"))

                monkeypatch.setattr(service, "append_event", _fail_append)
                service.persist_orchestrated_evaluation(session, pkg.audit_bundle)
            monkeypatch.setattr(service, "append_event", orig_append)

        assert append_calls["count"] == 1
        with factory() as session:
            assert (
                session.scalar(
                    select(func.count())
                    .select_from(SyntheticCaseRecord)
                    .where(SyntheticCaseRecord.synthetic_case_id == "SYNTH-PG-ROLLBACK-01")
                )
                == 0
            )
            assert session.scalar(select(func.count()).select_from(AuditEventRecord)) == 0
            assert (
                session.scalar(
                    select(func.count())
                    .select_from(ComponentVersionRecord)
                    .where(ComponentVersionRecord.version_identifier == "0.0.0-pg-rollback-check")
                )
                == 0
            )
            assert session.scalar(select(func.count()).select_from(ComponentVersionRecord)) == 1
    finally:
        reset_database_state()
        get_settings.cache_clear()


def test_postgres_b2_tamper_detection_allowlist_and_version_drift_reconstruction(
    pg_engine: Engine, pg_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify PG JSONB allowlist checks, historical reconstruction under version drift, and tamper failure."""
    reset_database_state()
    get_settings.cache_clear()
    monkeypatch.setenv("TC_DATABASE_URL", pg_url)
    monkeypatch.setenv("TC_RULES_VERSION", "0.1.0-pg-hist")
    monkeypatch.setenv("TC_CORPUS_VERSION", "corpus-pg-hist")
    monkeypatch.setenv("TC_LLM_MODEL_ID", "mock-pg-hist-v1")
    get_settings.cache_clear()

    try:
        with TestClient(app, base_url="https://testserver") as client:
            csrf_headers = _login_pg_client(client, pg_engine, username="pg_tamper_reviewer")
            r1 = client.post(
                "/api/v1/evaluations",
                json=_b2_pg_payload(case_id="SYNTH-PG-HIST-01", active_bleeding="unknown"),
                headers=csrf_headers,
            )
            assert r1.status_code == 200
            event_id = r1.json()["audit_event_id"]

            # Active Settings version changes must NOT affect historical reconstruction
            monkeypatch.setenv("TC_RULES_VERSION", "8.8.8-pg-new")
            monkeypatch.setenv("TC_CORPUS_VERSION", "corpus-pg-new")
            monkeypatch.setenv("TC_LLM_MODEL_ID", "mock-pg-new-v8")
            get_settings.cache_clear()

            r_rec = client.get(f"/api/v1/evaluations/{event_id}")
            assert r_rec.status_code == 200
            rec = r_rec.json()
            assert rec["snapshot"]["disposition"] == "blocked_missing_data"
            assert rec["snapshot"]["versions"]["ruleset"]["version_identifier"] == "0.1.0-pg-hist"
            assert rec["reconstructed_without_reexecution"] is True

            # Verify stored JSONB row passes allowlist validation and rejects forbidden keys
            with pg_engine.connect() as conn:
                stored_meta = conn.execute(
                    text("SELECT structured_metadata FROM audit_events WHERE id = :id"),
                    {"id": uuid.UUID(event_id)},
                ).scalar_one()
            validated = validate_allowlisted_metadata(stored_meta)
            assert validated.raw_payload_logged is False
            bad_meta = dict(stored_meta)
            bad_meta["raw_payload"] = {"secret": "forbidden"}
            with pytest.raises(MetadataAllowlistError):
                validate_allowlisted_metadata(bad_meta)

            # Tamper JSONB snapshot directly in PostgreSQL -> fail closed (HTTP 500)
            with pg_engine.begin() as conn:
                conn.execute(
                    text(
                        "UPDATE audit_events SET structured_metadata = "
                        "jsonb_set(structured_metadata, '{disposition_reasons}', '[\"tampered\"]'::jsonb) "
                        "WHERE id = :id"
                    ),
                    {"id": uuid.UUID(event_id)},
                )
            r_tampered = client.get(f"/api/v1/evaluations/{event_id}")
            assert r_tampered.status_code == 500

            # Missing referenced component_versions row -> fails closed cleanly
            r_clean_2 = client.post(
                "/api/v1/evaluations",
                json=_b2_pg_payload(case_id="SYNTH-PG-HIST-02"),
                headers=csrf_headers,
            )
            assert r_clean_2.status_code == 200
            ev_2 = r_clean_2.json()["audit_event_id"]
            with pg_engine.begin() as conn:
                conn.execute(
                    text("DELETE FROM component_versions WHERE component_type = 'verifier'")
                )
            assert client.get(f"/api/v1/evaluations/{ev_2}").status_code == 500
            assert client.get("/api/v1/cases/SYNTH-PG-HIST-02/audit").status_code == 500
    finally:
        reset_database_state()
        get_settings.cache_clear()


def test_postgres_b2_db_unavailability_and_concurrency_behaviour(
    pg_engine: Engine, pg_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify PG 503 unavailability behavior and multi-threaded concurrent persistence over SAVEPOINTs."""
    # 1. Unavailable DB returns 503 safely without leaking credentials
    reset_database_state()
    get_settings.cache_clear()
    monkeypatch.setenv("TC_DATABASE_URL", "postgresql://tc:pg_secret_pw@127.0.0.1:1/missing")
    monkeypatch.setenv("TC_DATABASE_CONNECT_TIMEOUT_SECONDS", "1")
    get_settings.cache_clear()
    try:
        with TestClient(app, base_url="https://testserver") as client:
            assert (
                client.post(
                    "/api/v1/evaluations",
                    json=_b2_pg_payload(case_id="SYNTH-PG-ANON"),
                ).status_code
                == 401
            )
            client.cookies.set("tc_session", "dummy-session-token-for-db-outage-check")
            r_down = client.post(
                "/api/v1/evaluations",
                json=_b2_pg_payload(case_id="SYNTH-PG-503"),
            )
            assert r_down.status_code == 503
            assert "pg_secret_pw" not in r_down.json()["detail"]
    finally:
        reset_database_state()
        get_settings.cache_clear()

    # 2. Concurrent identical evaluations across 4 threads on real PG (READ COMMITTED + SAVEPOINTs)
    factory = create_session_factory(pg_engine)
    service = AppendOnlyAuditService()
    orch = build_evaluation_orchestrator(settings=Settings())
    pkg_identical = orch.evaluate(_b2_pg_payload(case_id="SYNTH-PG-CONC-SAME", age=63))

    def _worker_same(_idx: int) -> uuid.UUID:
        with factory() as session, session.begin():
            _, event, _ = service.persist_orchestrated_evaluation(
                session, pkg_identical.audit_bundle
            )
            return event.id

    with ThreadPoolExecutor(max_workers=4) as pool:
        event_ids = list(pool.map(_worker_same, range(4)))

    assert len(set(event_ids)) == 4
    with factory() as session:
        history = service.reconstruct_case_audit_history(session, "SYNTH-PG-CONC-SAME")
        assert history.total_events == 4
        assert history.integrity_verified_all is True

    # 3. Concurrent conflicting hashes across threads: at least one succeeds and conflicting raises 409
    pkg_a = orch.evaluate(_b2_pg_payload(case_id="SYNTH-PG-CONC-DIFF", age=51))
    pkg_b = orch.evaluate(_b2_pg_payload(case_id="SYNTH-PG-CONC-DIFF", age=79))

    def _worker_diff(bundle_choice: int) -> str:
        bundle = pkg_a.audit_bundle if bundle_choice % 2 == 0 else pkg_b.audit_bundle
        try:
            with factory() as session, session.begin():
                service.persist_orchestrated_evaluation(session, bundle)
            return "ok"
        except Exception as exc:
            return type(exc).__name__

    with ThreadPoolExecutor(max_workers=2) as pool:
        outcomes = list(pool.map(_worker_diff, [0, 1]))

    assert "ok" in outcomes
    assert "SyntheticCaseConflictError" in outcomes
    with factory() as session:
        history_diff = service.reconstruct_case_audit_history(session, "SYNTH-PG-CONC-DIFF")
        assert history_diff.total_events == 1
        assert pg_url  # confirm fixture bound cleanly


@pytest.mark.postgres
def test_postgres_auth_session_lifecycle_csrf_and_audit(
    pg_engine: Engine, pg_url: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Verify PostgreSQL 16 Argon2id users, hashed opaque sessions, CSRF, logout, and auth audit."""
    reset_database_state()
    get_settings.cache_clear()
    monkeypatch.setenv("TC_DATABASE_URL", pg_url)
    get_settings.cache_clear()
    secret_pw = "Postgres-Auth-Secret-2026!"

    try:
        with TestClient(app, base_url="https://testserver") as client:
            assert (
                client.post("/api/v1/evaluations", json=_b2_pg_payload(case_id="SYNTH-PG-AUTH-0")).status_code
                == 401
            )
            assert client.get("/api/v1/cases/SYNTH-PG-AUTH-0").status_code == 401

            csrf_headers = _login_pg_client(
                client, pg_engine, username="pg_auth_user", password=secret_pw
            )
            raw_cookie = client.cookies.get("tc_session") or ""
            assert raw_cookie

            # DB stores hashed session & Argon2id password only
            with create_session_factory(pg_engine)() as session:
                u = session.execute(
                    select(UserRecord).where(UserRecord.username == "pg_auth_user")
                ).scalar_one()
                assert u.password_hash.startswith("$argon2id$")
                sess = session.execute(select(UserSessionRecord)).scalar_one()
                assert sess.session_token_hash == hash_session_token(raw_cookie)

            # Missing CSRF -> 403; valid CSRF -> 200
            assert (
                client.post(
                    "/api/v1/evaluations",
                    json=_b2_pg_payload(case_id="SYNTH-PG-AUTH-1"),
                ).status_code
                == 403
            )
            r_eval = client.post(
                "/api/v1/evaluations",
                json=_b2_pg_payload(case_id="SYNTH-PG-AUTH-1"),
                headers=csrf_headers,
            )
            assert r_eval.status_code == 200
            assert r_eval.json()["clinical_safety_verified"] is False
            assert r_eval.json()["treatment_recommendation_emitted"] is False

            # Logout revokes session & blocks cookie replay
            assert client.post("/api/v1/auth/logout", headers=csrf_headers).status_code == 200
            with TestClient(app, base_url="https://testserver") as replay_client:
                replay_client.cookies.set("tc_session", raw_cookie)
                assert (
                    replay_client.get(
                        f"/api/v1/evaluations/{r_eval.json()['audit_event_id']}"
                    ).status_code
                    == 401
                )

            with create_session_factory(pg_engine)() as session:
                events = session.execute(select(AuthAuditEventRecord)).scalars().all()
                assert {"user_provisioned", "login_succeeded", "logout_succeeded"} <= {
                    e.event_type for e in events
                }
                for ev in events:
                    assert secret_pw not in ev.detail
                    assert raw_cookie not in ev.detail
    finally:
        reset_database_state()
        get_settings.cache_clear()
