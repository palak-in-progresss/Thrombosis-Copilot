"""Unit and isolated integration tests for Phase 2A.1 DB, audit persistence, and Alembic.

Note: SQLite tests verify ORM wiring, service transactions, and constraint logic in isolation.
They do NOT constitute proof of PostgreSQL 16+ or pgvector extension behaviour.
"""

from io import StringIO
from pathlib import Path
import uuid
import warnings

from alembic import command
from alembic.config import Config as AlembicConfig
from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import event, inspect, select, text
from sqlalchemy.dialects import postgresql
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from sqlalchemy.schema import CreateTable

from app.audit import (
    AppendOnlyAuditService,
    AuditAppendOnlyViolationError,
    AuditEventCreateInput,
    AuditValidationError,
    ComponentVersionCreateInput,
    SyntheticCaseCreateInput,
    build_case_audit_metadata,
    canonical_sha256,
)
from app.config import BACKEND_DIR, Settings, get_settings
from app.db import (
    Base,
    DatabaseConfigurationError,
    DatabaseUnavailableError,
    check_database_connection,
    create_db_engine,
    create_session_factory,
    get_database_manager,
    get_db_session,
    mask_database_url,
    normalize_database_url,
    reset_database_state,
    transaction_scope,
)
from app.main import app
from app.models import (
    AuditEventRecord,
    ComponentType,
    ComponentVersionRecord,
    SyntheticCaseRecord,
)
from app.rag.placeholder import run_mock_retrieval
from app.rules.placeholder import run_mock_rules
from app.rules.scope import assess_structural_scope, summarize_missing_and_states
from app.schemas.case import SyntheticCaseRequest
from tests.auth_helpers import apply_test_auth_override


def _sample_case_payload(case_id: str = "SYNTH-DB-0001") -> dict[str, object]:
    return {
        "synthetic_case_id": case_id,
        "synthetic_data_attestation": True,
        "schema_version": "0.1.0-wp5",
        "clinical_question_type": {"state": "known", "value": "acute_vte_treatment"},
        "age_years": {"state": "known", "value": 64, "unit": "years"},
        "adult_scope_status": {"state": "known", "value": "adult_candidate"},
        "cancer_diagnosis_status": {"state": "known", "value": "confirmed"},
        "cancer_activity_status": {"state": "known", "value": "active"},
        "vte_diagnosis_status": {"state": "known", "value": "objectively_confirmed"},
        "vte_event_context": {"state": "known", "value": "acute_initial"},
        "currently_receiving_anticoagulation": {"state": "known", "value": "no"},
        "active_bleeding_status": {"state": "known", "value": "absent"},
        "platelet_count_10e9_per_l": {"state": "known", "value": 210.0, "unit": "10^9/L"},
        "pregnancy_status": {"state": "known", "value": "not_pregnant"},
    }


@pytest.fixture
def sqlite_session_factory():
    """Provide an isolated in-memory SQLite sessionmaker with foreign keys enforced."""
    engine = create_db_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fks(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    try:
        yield factory, engine
    finally:
        Base.metadata.drop_all(engine)
        engine.dispose()


def test_database_url_normalization_and_masking() -> None:
    """URL normalization aligns postgres/postgresql URLs to psycopg v3 and hides secrets."""
    assert (
        normalize_database_url("postgresql://user:secret@127.0.0.1:5432/tc")
        == "postgresql+psycopg://user:secret@127.0.0.1:5432/tc"
    )
    assert (
        normalize_database_url("postgres://user:secret@db:5432/tc")
        == "postgresql+psycopg://user:secret@db:5432/tc"
    )
    assert normalize_database_url("sqlite+pysqlite:///:memory:") == "sqlite+pysqlite:///:memory:"

    with pytest.raises(DatabaseConfigurationError):
        normalize_database_url(None)
    with pytest.raises(DatabaseConfigurationError):
        normalize_database_url("   ")
    with pytest.raises(DatabaseConfigurationError):
        normalize_database_url("://invalid-url")

    masked = mask_database_url("postgresql+psycopg://thrombosis:supersecret@localhost:5432/tc")
    assert "supersecret" not in masked
    assert "***" in masked
    assert mask_database_url(None) == "<unconfigured>"


def test_settings_database_fields_and_lazy_non_connecting_engine(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Database engine creation does not connect eagerly and existing routes work without DB."""
    reset_database_state()
    get_settings.cache_clear()
    try:
        monkeypatch.delenv("TC_DATABASE_URL", raising=False)
        monkeypatch.delenv("TC_REQUIRE_PGVECTOR", raising=False)
        settings = get_settings()
        assert settings.database_url is None
        assert settings.require_pgvector is False

        # Constructing a PostgreSQL engine with an unreachable port must NOT connect during init.
        pg_engine = create_db_engine(
            "postgresql://tc:pw@127.0.0.1:1/nonexistent_db",
            settings=Settings(database_connect_timeout_seconds=1),
        )
        assert pg_engine.dialect.name == "postgresql"
        pg_engine.dispose()

        # Existing / and /health remain public and DB-independent; protected case evaluation
        # fails closed (401) when unauthenticated and succeeds DB-independently once authorized.
        with TestClient(app) as client:
            assert client.get("/").status_code == 200
            assert client.get("/health").status_code == 200
            anon_resp = client.post("/api/v1/cases/evaluate", json=_sample_case_payload())
            assert anon_resp.status_code == 401

        apply_test_auth_override(app)
        with TestClient(app) as auth_client:
            eval_resp = auth_client.post("/api/v1/cases/evaluate", json=_sample_case_payload())
            assert eval_resp.status_code == 200
    finally:
        app.dependency_overrides.clear()
        reset_database_state()
        get_settings.cache_clear()


def test_get_db_session_returns_503_when_db_unconfigured(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """A DB-dependent route fails cleanly with 503 when TC_DATABASE_URL is missing."""
    reset_database_state()
    get_settings.cache_clear()
    try:
        monkeypatch.delenv("TC_DATABASE_URL", raising=False)
        test_app = FastAPI()

        @test_app.exception_handler(DatabaseUnavailableError)
        async def _unavailable(_req, _exc):
            return JSONResponse(status_code=503, content={"detail": "DB unavailable"})

        @test_app.get("/db-probe")
        def _probe(session: Session = Depends(get_db_session)):
            return {"in_tx": session.in_transaction()}

        with TestClient(test_app) as client:
            response = client.get("/db-probe")
            assert response.status_code == 503
            assert response.json() == {"detail": "DB unavailable"}
    finally:
        reset_database_state()
        get_settings.cache_clear()


def test_session_lifecycle_and_check_database_connection(tmp_path: Path) -> None:
    """Lazy manager, transaction_scope, and connectivity checks behave cleanly."""
    db_file = tmp_path / "lifecycle.db"
    settings = Settings(database_url=f"sqlite+pysqlite:///{db_file.as_posix()}")
    manager = get_database_manager()
    reset_database_state()
    try:
        engine = manager.get_engine(settings=settings)
        Base.metadata.create_all(engine)
        probe = check_database_connection(engine)
        assert probe == {"available": True, "dialect": "sqlite", "error": None}

        factory = manager.get_session_factory(settings=settings)
        with transaction_scope(factory) as session:
            session.add(
                ComponentVersionRecord(
                    component_type=ComponentType.INPUT_SCHEMA.value,
                    component_identifier="synthetic_case_request",
                    version_identifier="0.1.0-wp5",
                    structured_metadata={"source": "wp5"},
                )
            )

        with transaction_scope(factory) as session:
            rows = session.scalars(select(ComponentVersionRecord)).all()
            assert len(rows) == 1
            assert rows[0].version_identifier == "0.1.0-wp5"
    finally:
        reset_database_state()


def test_model_metadata_constraints_and_postgres_ddl_types(sqlite_session_factory) -> None:
    """Verify PostgreSQL DDL compiles UUID/JSONB and SQLite enforces constraints."""
    factory, engine = sqlite_session_factory

    # Compile DDL for PostgreSQL dialect to confirm UUID and JSONB types are emitted.
    pg_dialect = postgresql.dialect()
    cases_ddl = str(CreateTable(SyntheticCaseRecord.__table__).compile(dialect=pg_dialect))
    audit_ddl = str(CreateTable(AuditEventRecord.__table__).compile(dialect=pg_dialect))
    versions_ddl = str(CreateTable(ComponentVersionRecord.__table__).compile(dialect=pg_dialect))

    assert "UUID" in cases_ddl
    assert "JSONB" in audit_ddl
    assert "ON DELETE RESTRICT" in audit_ddl
    assert "JSONB" in versions_ddl

    insp = inspect(engine)
    assert set(insp.get_table_names()) >= {
        "synthetic_cases",
        "audit_events",
        "component_versions",
    }

    # Constraint checks in isolated SQLite
    valid_hash = "a" * 64
    with pytest.raises(IntegrityError):
        with transaction_scope(factory) as session:
            session.add(
                SyntheticCaseRecord(
                    synthetic_case_id="SYNTH-BAD-BOOL",
                    is_synthetic_only=False,
                    canonical_input_sha256=valid_hash,
                    input_schema_version="0.1.0-wp5",
                    processing_status="completed_mock_evaluation",
                )
            )

    with pytest.raises(IntegrityError):
        with transaction_scope(factory) as session:
            session.add(
                SyntheticCaseRecord(
                    synthetic_case_id="SYNTH-BAD-HASH",
                    is_synthetic_only=True,
                    canonical_input_sha256="short-hash",
                    input_schema_version="0.1.0-wp5",
                    processing_status="completed_mock_evaluation",
                )
            )

    with pytest.raises(IntegrityError):
        with transaction_scope(factory) as session:
            session.add(
                ComponentVersionRecord(
                    component_type="unsupported_component",
                    component_identifier="foo",
                    version_identifier="1.0.0",
                    structured_metadata={},
                )
            )


def test_atomic_case_and_audit_persistence_with_canonical_hash(
    sqlite_session_factory,
) -> None:
    """Persist case + linked audit event atomically with matching canonical SHA-256 hashes."""
    factory, _engine = sqlite_session_factory
    service = AppendOnlyAuditService()

    payload = _sample_case_payload("SYNTH-ATOMIC-01")
    request = SyntheticCaseRequest.model_validate(payload)
    missing_summary = summarize_missing_and_states(request)
    scope_status, scope_reasons, processing_status = assess_structural_scope(
        request, missing_summary
    )
    mock_rules = run_mock_rules(request)
    mock_retrieval = run_mock_retrieval(request)

    metadata = build_case_audit_metadata(
        request=request,
        app_version="0.1.0",
        processing_status=processing_status,
        scope_status=scope_status,
        scope_reasons=scope_reasons,
        missing_unknown_summary=missing_summary,
        mock_rules=mock_rules,
        mock_retrieval=mock_retrieval,
        human_review_status="pending_clinician_review",
        research_notice="Research prototype only.",
    )
    expected_hash = canonical_sha256(request.model_dump(mode="json"))

    case_dto = SyntheticCaseCreateInput.from_request_and_metadata(request, metadata)
    event_dto = AuditEventCreateInput.from_case_audit_metadata(
        metadata,
        structured_metadata={"scope_status": scope_status.value},
    )

    with transaction_scope(factory) as session:
        case_rec, audit_rec = service.create_case_with_audit_event(session, case_dto, event_dto)
        created_case_id = case_rec.id
        created_event_id = audit_rec.id

    with transaction_scope(factory) as session:
        persisted_case = session.get(SyntheticCaseRecord, created_case_id)
        persisted_event = service.get_event(session, created_event_id)
        assert persisted_case is not None
        assert persisted_event is not None
        assert persisted_case.is_synthetic_only is True
        assert persisted_case.canonical_input_sha256 == expected_hash
        assert persisted_event.case_record_id == persisted_case.id
        assert persisted_event.synthetic_case_id == "SYNTH-ATOMIC-01"
        assert persisted_event.input_hash == expected_hash
        assert persisted_event.output_hash == metadata.response_hash
        assert persisted_event.human_review_status == "pending_clinician_review"
        assert persisted_event.structured_metadata["raw_payload_logged"] is False

        # Append a second event for the same case without modifying the first event.
        second_event = service.append_event(
            session,
            AuditEventCreateInput(
                event_type="followup_metadata_logged",
                input_hash=expected_hash,
                case_record_id=created_case_id,
                synthetic_case_id="SYNTH-ATOMIC-01",
                verifier_version="0.0.0-placeholder",
                verification_status="not_evaluated",
            ),
        )
        assert second_event.id != created_event_id
        events = service.list_events_for_case(session, case_record_id=created_case_id)
        assert len(events) == 2


def test_append_only_service_rejects_mutations_and_raw_phi_keys(
    sqlite_session_factory,
) -> None:
    """Service methods and ORM before_flush guard block updates, deletes, and PHI keys."""
    factory, _engine = sqlite_session_factory
    service = AppendOnlyAuditService()

    # Service-level forbidden raw payload key check
    with transaction_scope(factory) as session:
        with pytest.raises(AuditValidationError):
            service.append_event(
                session,
                AuditEventCreateInput(
                    event_type="bad_event",
                    input_hash="b" * 64,
                    structured_metadata={"raw_payload": {"should": "fail"}},
                ),
            )

    # Explicit service update/delete methods reject calls
    with pytest.raises(AuditAppendOnlyViolationError):
        service.update_event("any-id", event_type="tampered")
    with pytest.raises(AuditAppendOnlyViolationError):
        service.delete_event("any-id")

    # Insert valid event
    with transaction_scope(factory) as session:
        created = service.append_event(
            session,
            AuditEventCreateInput(
                event_type="baseline_event",
                input_hash="c" * 64,
                output_hash="d" * 64,
                model_identifier="none_configured",
                prompt_version="none",
            ),
        )
        event_id: uuid.UUID = created.id

    # Direct ORM update attempt must raise and roll back cleanly
    with pytest.raises(AuditAppendOnlyViolationError), transaction_scope(factory) as session:
        loaded = service.get_event(session, event_id)
        assert loaded is not None
        loaded.event_type = "tampered_event"

    # Direct ORM delete attempt must raise and roll back cleanly
    with pytest.raises(AuditAppendOnlyViolationError), transaction_scope(factory) as session:
        loaded = service.get_event(session, event_id)
        assert loaded is not None
        session.delete(loaded)

    # Confirm persisted row remains unchanged
    with transaction_scope(factory) as session:
        unchanged = service.get_event(session, event_id)
        assert unchanged is not None
        assert unchanged.event_type == "baseline_event"
        assert unchanged.input_hash == "c" * 64


def test_failed_transaction_rolls_back_atomically(sqlite_session_factory) -> None:
    """Failures mid-transaction must leave zero partial case or audit rows."""
    factory, _engine = sqlite_session_factory
    service = AppendOnlyAuditService()

    case_dto = SyntheticCaseCreateInput(
        synthetic_case_id="SYNTH-ROLLBACK-01",
        is_synthetic_only=True,
        canonical_input_sha256="e" * 64,
        input_schema_version="0.1.0-wp5",
        processing_status="completed_mock_evaluation",
    )
    event_dto = AuditEventCreateInput(
        event_type="synthetic_case_evaluated",
        input_hash="e" * 64,
        synthetic_case_id="SYNTH-ROLLBACK-01",
    )

    # Simulated exception after atomic creation inside transaction_scope rolls back everything.
    with (
        pytest.raises(RuntimeError, match="downstream failure"),
        transaction_scope(factory) as session,
    ):
        service.create_case_with_audit_event(session, case_dto, event_dto)
        raise RuntimeError("downstream failure")

    with transaction_scope(factory) as session:
        assert session.scalars(select(SyntheticCaseRecord)).all() == []
        assert session.scalars(select(AuditEventRecord)).all() == []

    # Invalid audit payload inside create_case_with_audit_event leaves zero partial case row.
    bad_event_dto = AuditEventCreateInput(
        event_type="synthetic_case_evaluated",
        input_hash="e" * 64,
        synthetic_case_id="SYNTH-ROLLBACK-01",
        structured_metadata={"phi": "forbidden"},
    )
    with pytest.raises(AuditValidationError), transaction_scope(factory) as session:
        service.create_case_with_audit_event(session, case_dto, bad_event_dto)

    with transaction_scope(factory) as session:
        assert session.scalars(select(SyntheticCaseRecord)).all() == []
        assert session.scalars(select(AuditEventRecord)).all() == []


def test_component_version_registration_and_uniqueness(sqlite_session_factory) -> None:
    """Component versions support ruleset/corpus/model/prompt/verifier uniqueness."""
    factory, _engine = sqlite_session_factory
    service = AppendOnlyAuditService()

    with transaction_scope(factory) as session:
        service.register_component_version(
            session,
            ComponentVersionCreateInput(
                component_type=ComponentType.RULESET,
                component_identifier="ash_topic6_cat",
                version_identifier="0.0.0-placeholder",
                revision_or_checksum="sha256:placeholder",
            ),
        )
        all_versions = service.list_component_versions(session, component_type=ComponentType.RULESET)
        assert len(all_versions) == 1

    with pytest.raises(IntegrityError), transaction_scope(factory) as session:
        service.register_component_version(
            session,
            ComponentVersionCreateInput(
                component_type=ComponentType.RULESET,
                component_identifier="ash_topic6_cat",
                version_identifier="0.0.0-placeholder",
            ),
        )


def test_alembic_offline_sql_and_sqlite_migration_lifecycle(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify Alembic offline PostgreSQL SQL generation and safe SQLite upgrade/downgrade."""
    ini_path = BACKEND_DIR / "alembic.ini"
    assert ini_path.exists()

    # 1. Offline PostgreSQL DDL rendering check (never connects to DB)
    monkeypatch.delenv("TC_REQUIRE_PGVECTOR", raising=False)
    sql_buffer = StringIO()
    offline_cfg = AlembicConfig(str(ini_path), stdout=sql_buffer)
    command.upgrade(offline_cfg, "head", sql=True)
    rendered_sql = sql_buffer.getvalue()
    assert "CREATE TABLE synthetic_cases" in rendered_sql
    assert "CREATE TABLE audit_events" in rendered_sql
    assert "CREATE TABLE component_versions" in rendered_sql
    assert "CREATE TABLE users" in rendered_sql
    assert "CREATE TABLE user_sessions" in rendered_sql
    assert "CREATE TABLE auth_audit_events" in rendered_sql
    assert "UUID" in rendered_sql
    assert "JSONB" in rendered_sql
    assert "pg_available_extensions" in rendered_sql
    assert "CREATE EXTENSION IF NOT EXISTS vector" in rendered_sql

    # Strict pgvector mode emits unconditional CREATE EXTENSION IF NOT EXISTS vector
    monkeypatch.setenv("TC_REQUIRE_PGVECTOR", "true")
    strict_sql_buffer = StringIO()
    strict_offline_cfg = AlembicConfig(str(ini_path), stdout=strict_sql_buffer)
    command.upgrade(strict_offline_cfg, "head", sql=True)
    strict_rendered_sql = strict_sql_buffer.getvalue()
    assert "CREATE EXTENSION IF NOT EXISTS vector" in strict_rendered_sql
    assert "pg_available_extensions" not in strict_rendered_sql
    monkeypatch.delenv("TC_REQUIRE_PGVECTOR", raising=False)

    # 2. Isolated SQLite migration upgrade & non-destructive downgrade guard
    sqlite_file = tmp_path / "alembic_test.db"
    online_cfg = AlembicConfig(str(ini_path))
    online_cfg.set_main_option("sqlalchemy.url", f"sqlite+pysqlite:///{sqlite_file.as_posix()}")

    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        command.upgrade(online_cfg, "head")
    assert any("pgvector" in str(w.message).lower() for w in captured)

    # Empty tables allow clean downgrade -> base -> upgrade -> head
    command.downgrade(online_cfg, "base")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        command.upgrade(online_cfg, "head")

    # Populated table blocks silent downgrade unless explicitly confirmed
    engine = create_db_engine(f"sqlite+pysqlite:///{sqlite_file.as_posix()}")
    try:
        with engine.begin() as conn:
            conn.execute(
                text(
                    "INSERT INTO component_versions "
                    "(id, component_type, component_identifier, version_identifier, structured_metadata) "
                    "VALUES (:id, 'ruleset', 'ash6', '0.1', '{}')"
                ),
                {"id": uuid.uuid4().hex},
            )
    finally:
        engine.dispose()

    with pytest.raises(RuntimeError, match="Silent data deletion during downgrade is forbidden"):
        command.downgrade(online_cfg, "base")


def test_postgres_test_guard_fails_closed_and_protects_host_databases(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Verify PostgreSQL test harness guard rejects missing CI config, SQLite, and non-test DBs."""
    from tests.test_postgres_integration import (
        assert_disposable_postgres_url,
        resolve_postgres_test_url,
    )

    monkeypatch.delenv("TC_TEST_DATABASE_URL", raising=False)
    monkeypatch.delenv("GITHUB_ACTIONS", raising=False)
    monkeypatch.setenv("TC_REQUIRE_POSTGRES_INTEGRATION", "true")
    with pytest.raises(pytest.fail.Exception, match="TC_TEST_DATABASE_URL is not configured"):
        resolve_postgres_test_url()

    monkeypatch.delenv("TC_REQUIRE_POSTGRES_INTEGRATION", raising=False)
    with pytest.raises(pytest.skip.Exception, match="TC_TEST_DATABASE_URL is not configured"):
        resolve_postgres_test_url()

    with pytest.raises(pytest.fail.Exception, match="must target PostgreSQL"):
        assert_disposable_postgres_url("sqlite+pysqlite:///local_test.db")

    with pytest.raises(pytest.fail.Exception, match="explicit PostgreSQL database name"):
        assert_disposable_postgres_url("postgresql://user:pw@db.example:5432")

    with pytest.raises(pytest.fail.Exception, match="disposable test/CI database"):
        assert_disposable_postgres_url("postgresql://user:pw@db.example:5432/thrombosis_copilot")

    with pytest.raises(pytest.fail.Exception, match="pre-existing host PostgreSQL 18"):
        assert_disposable_postgres_url("postgresql://user:pw@127.0.0.1:5432/thrombosis_copilot_test")

    with pytest.raises(pytest.fail.Exception, match="pre-existing host PostgreSQL 18"):
        assert_disposable_postgres_url("postgresql://user:pw@0.0.0.0:5432/thrombosis_copilot_test")

    assert (
        assert_disposable_postgres_url("postgresql://user:pw@127.0.0.1:5433/thrombosis_copilot_test")
        == "postgresql+psycopg://user:pw@127.0.0.1:5433/thrombosis_copilot_test"
    )
    monkeypatch.setenv("GITHUB_ACTIONS", "true")
    assert (
        assert_disposable_postgres_url("postgresql://user:pw@127.0.0.1:5432/thrombosis_copilot_ci")
        == "postgresql+psycopg://user:pw@127.0.0.1:5432/thrombosis_copilot_ci"
    )
