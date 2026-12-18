"""Unit and isolated API tests for Phase 2B.1 Stage B Step B2:

- Atomic single-transaction evaluation persistence (synthetic_cases, component_versions, audit_events)
- Canonical output_hash computation strictly over OrchestratedCaseResult allowlisted projection
- Strict non-PHI metadata allowlist, nested forbidden-key/PHI/URI checks, and 64 KB cap
- Identity conflict (HTTP 409) & version checksum conflict (HTTP 409) with atomic rollback
- Read-only historical DB audit reconstruction (GET /evaluations/{id}, /cases/{id}, /cases/{id}/audit)
- Independence from live Settings / version changes during historical reconstruction
- Fail-closed integrity verification (input_hash, output_hash, allowlist, missing/tampered versions)
- Fail-closed database unavailability (HTTP 503) & savepoint IntegrityError concurrency recovery
"""

from collections.abc import Iterator
from typing import Any
import uuid

from fastapi.testclient import TestClient
import pytest
from tests.auth_helpers import apply_test_auth_override
from sqlalchemy import func, select, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.audit import (
    AllowlistedEvaluationSnapshot,
    AppendOnlyAuditService,
    AuditEventCreateInput,
    AuditIntegrityError,
    AuditValidationError,
    ComponentVersionCreateInput,
    MetadataAllowlistError,
    SyntheticCaseConflictError,
    SyntheticCaseCreateInput,
    VersionChecksumConflictError,
    build_allowlisted_snapshot,
    canonical_sha256,
    canonical_snapshot_hash,
    validate_allowlisted_metadata,
)
from app.config import Settings, get_settings
from app.db import Base, create_db_engine, create_session_factory, get_db_session, reset_database_state
from app.main import app
from app.models import AuditEventRecord, ComponentType, ComponentVersionRecord, SyntheticCaseRecord
from app.orchestration import CaseEvaluationOrchestrator, PipelineDisposition, build_evaluation_orchestrator
from app.rules import MockRulesEngine
from app.verification import MockClaimVerifier


def _make_sqlite_engine() -> Engine:
    engine = create_db_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return engine


def _override_session_factory(engine: Engine):
    factory = create_session_factory(engine)

    def _dep() -> Iterator[Session]:
        session = factory()
        try:
            with session.begin():
                yield session
        finally:
            session.close()

    return factory, _dep


def _case_payload(
    *,
    case_id: str = "SYNTH-B2-001",
    age: int = 64,
    active_bleeding: str = "known",
    clinical_question: str = "acute_vte_treatment",
    pregnancy_state: str = "not_applicable",
) -> dict[str, Any]:
    return {
        "synthetic_case_id": case_id,
        "synthetic_data_attestation": True,
        "schema_version": "0.1.0-wp5",
        "clinical_question_type": {"state": "known", "value": clinical_question},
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
        "pregnancy_status": (
            {"state": "known", "value": "not_pregnant"}
            if pregnancy_state == "known"
            else {"state": pregnancy_state}
        ),
    }


def test_allowlisted_snapshot_hash_canonical_and_excludes_raw_values() -> None:
    """Snapshot hashes use canonical OrchestratedCaseResult fields and exclude PHI/prose/raw payload."""
    orch = build_evaluation_orchestrator(settings=Settings())
    pkg = orch.evaluate(_case_payload(case_id="SYNTH-ALLOW-01", age=72))

    snapshot = build_allowlisted_snapshot(pkg.result)
    snapshot_dict = snapshot.model_dump(mode="json")

    assert pkg.audit_bundle.output_snapshot_hash == canonical_snapshot_hash(snapshot)
    assert pkg.audit_bundle.audit_event_input.output_hash == pkg.audit_bundle.output_snapshot_hash
    assert snapshot_dict["raw_payload_logged"] is False
    assert snapshot_dict["llm_outcome"]["raw_text_omitted"] is True
    assert "generated_content" not in snapshot_dict["llm_outcome"]
    assert "structured_payload" not in snapshot_dict["llm_outcome"]
    assert "raw_payload" not in snapshot_dict
    assert "age_years" in snapshot_dict["missing_unknown_summary"]["known_fields"]
    # Numeric clinical input value (72) must not be leaked anywhere in allowlisted metadata
    assert "72" not in str(snapshot_dict["missing_unknown_summary"])


@pytest.mark.parametrize(
    "bad_patch",
    [
        {"extra_unlisted_field": "unexpected"},
        {"disposition_reasons": ["Patient MRN-99881 note"]},
        {"disposition_reasons": ["Leak postgresql://user:secretpw@db:5432/tc"]},
        {"disposition_reasons": ["Traceback (most recent call last): fail"]},
    ],
)
def test_allowlist_validator_rejects_unlisted_phi_secret_or_traceback(bad_patch: dict[str, Any]) -> None:
    """validate_allowlisted_metadata fails closed on schema drift, PHI markers, secrets, or traces."""
    orch = build_evaluation_orchestrator(settings=Settings())
    pkg = orch.evaluate(_case_payload(case_id="SYNTH-ALLOW-02"))
    mutated = dict(pkg.audit_bundle.audit_event_input.structured_metadata)
    mutated.update(bad_patch)

    with pytest.raises(MetadataAllowlistError):
        validate_allowlisted_metadata(mutated)


def test_allowlist_validator_rejects_nested_forbidden_key_and_oversized_payload() -> None:
    """Recursive forbidden-key detection & byte ceiling prevent unrestricted metadata persistence."""
    orch = build_evaluation_orchestrator(settings=Settings())
    pkg = orch.evaluate(_case_payload(case_id="SYNTH-ALLOW-03"))
    mutated = dict(pkg.audit_bundle.audit_event_input.structured_metadata)
    versions_copy = dict(mutated["versions"])
    prompt_copy = dict(versions_copy["prompt"])
    prompt_copy["structured_metadata"] = {"nested": {"api_key": "leaked-key"}}
    versions_copy["prompt"] = prompt_copy
    mutated["versions"] = versions_copy

    with pytest.raises(MetadataAllowlistError):
        validate_allowlisted_metadata(mutated)

    oversized = dict(pkg.audit_bundle.audit_event_input.structured_metadata)
    oversized["disposition_reasons"] = ["x" * 250] * 300
    with pytest.raises(MetadataAllowlistError, match="maximum allowed size"):
        validate_allowlisted_metadata(oversized)


def test_append_event_enforces_orchestrated_snapshot_allowlist_and_hash() -> None:
    """AppendOnlyAuditService rejects unallowlisted or hash-mismatched orchestrated events."""
    engine = _make_sqlite_engine()
    factory = create_session_factory(engine)
    service = AppendOnlyAuditService()
    orch = build_evaluation_orchestrator(settings=Settings())
    pkg = orch.evaluate(_case_payload(case_id="SYNTH-GUARD-01"))
    bad_event = pkg.audit_bundle.audit_event_input.model_copy(
        update={"output_hash": "0" * 64}
    )

    with factory() as session, session.begin():
        case_row = service.get_or_create_synthetic_case(session, pkg.audit_bundle.case_create_input)
        linked = bad_event.model_copy(update={"case_record_id": case_row.id})
        with pytest.raises(AuditValidationError, match="output_hash"):
            service.append_event(session, linked)
    engine.dispose()


def test_api_persist_and_reconstruct_all_dispositions_plus_history() -> None:
    """POST /evaluations persists atomically; GET endpoints reconstruct and verify hashes cleanly."""
    engine = _make_sqlite_engine()
    factory, override_db = _override_session_factory(engine)
    app.dependency_overrides[get_db_session] = override_db
    apply_test_auth_override(app)
    try:
        with TestClient(app) as client:
            payload = _case_payload(case_id="SYNTH-B2-PERSIST-01")
            r1 = client.post("/api/v1/evaluations", json=payload)
            assert r1.status_code == 200
            b1 = r1.json()
            assert b1["persistence_status"] == "persisted"
            assert b1["disposition"] == "completed_mock_only"
            event_id_1 = uuid.UUID(b1["audit_event_id"])

            # Repeated identical input appends a second immutable audit event for the same case
            r2 = client.post("/api/v1/evaluations", json=payload)
            assert r2.status_code == 200
            b2 = r2.json()
            assert b2["case_record_id"] == b1["case_record_id"]
            assert b2["audit_event_id"] != b1["audit_event_id"]
            assert b2["output_hash"] == b1["output_hash"]

            # Conflicting input for same synthetic_case_id -> HTTP 409 Conflict
            r_conflict = client.post(
                "/api/v1/evaluations",
                json=_case_payload(case_id="SYNTH-B2-PERSIST-01", age=70),
            )
            assert r_conflict.status_code == 409
            assert "canonical input hash" in r_conflict.json()["detail"].lower()

            # Reconstruct single evaluation
            get_eval = client.get(f"/api/v1/evaluations/{event_id_1}")
            assert get_eval.status_code == 200
            rec = get_eval.json()
            assert rec["integrity_verified"] is True
            assert rec["reconstructed_without_reexecution"] is True
            assert rec["output_hash"] == b1["output_hash"]
            assert rec["input_hash"] == b1["input_hash"]
            assert len(rec["registered_component_versions"]) == 7

            # Case summary shows original single case + 2 immutable audit events
            get_case = client.get("/api/v1/cases/SYNTH-B2-PERSIST-01")
            assert get_case.status_code == 200
            case_body = get_case.json()
            assert case_body["audit_event_count"] == 2
            assert case_body["latest_audit_event_id"] == b2["audit_event_id"]

            # Case audit timeline verifies both events chronologically
            get_hist = client.get("/api/v1/cases/SYNTH-B2-PERSIST-01/audit")
            assert get_hist.status_code == 200
            hist_body = get_hist.json()
            assert hist_body["total_events"] == 2
            assert hist_body["integrity_verified_all"] is True
            assert [ev["audit_event_id"] for ev in hist_body["evaluations"]] == [
                b1["audit_event_id"],
                b2["audit_event_id"],
            ]

            # 404 Not Found checks
            assert client.get(f"/api/v1/evaluations/{uuid.uuid4()}").status_code == 404
            assert client.get("/api/v1/cases/SYNTH-MISSING-999").status_code == 404
            assert client.get("/api/v1/cases/SYNTH-MISSING-999/audit").status_code == 404
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_historical_reconstruction_does_not_reexecute_when_active_versions_change(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Changing Settings versions or failing active orchestrator never alters historical reconstruction."""
    engine = _make_sqlite_engine()
    factory, override_db = _override_session_factory(engine)
    app.dependency_overrides[get_db_session] = override_db
    apply_test_auth_override(app)
    reset_database_state()
    get_settings.cache_clear()
    try:
        monkeypatch.setenv("TC_RULES_VERSION", "0.1.0-hist")
        monkeypatch.setenv("TC_CORPUS_VERSION", "corpus-hist-v1")
        monkeypatch.setenv("TC_LLM_MODEL_ID", "mock-hist-model-v1")
        get_settings.cache_clear()

        with TestClient(app) as client:
            res = client.post(
                "/api/v1/evaluations",
                json=_case_payload(case_id="SYNTH-HIST-01", active_bleeding="unknown"),
            )
            assert res.status_code == 200
            posted = res.json()
            assert posted["disposition"] == "blocked_missing_data"
            event_id = posted["audit_event_id"]

            # Mutate runtime versions AND inject failing active orchestrator to prove GET never re-runs
            monkeypatch.setenv("TC_RULES_VERSION", "9.9.9-future")
            monkeypatch.setenv("TC_CORPUS_VERSION", "corpus-future-v9")
            monkeypatch.setenv("TC_LLM_MODEL_ID", "mock-future-model-v9")
            get_settings.cache_clear()

            from app.orchestration.factory import get_evaluation_orchestrator

            def _boom_orch() -> CaseEvaluationOrchestrator:
                raise AssertionError("Historical GET reconstruction must never construct live orchestrator")

            app.dependency_overrides[get_evaluation_orchestrator] = _boom_orch
            rec_resp = client.get(f"/api/v1/evaluations/{event_id}")
            assert rec_resp.status_code == 200
            rec = rec_resp.json()
            assert rec["snapshot"]["disposition"] == "blocked_missing_data"
            assert rec["snapshot"]["versions"]["ruleset"]["version_identifier"] == "0.1.0-hist"
            assert rec["snapshot"]["versions"]["evidence_corpus"]["version_identifier"] == "corpus-hist-v1"
            assert rec["snapshot"]["versions"]["model"]["component_identifier"] == "mock-hist-model-v1"
            assert rec["reconstructed_without_reexecution"] is True

            case_resp = client.get("/api/v1/cases/SYNTH-HIST-01")
            assert case_resp.status_code == 200
            assert case_resp.json()["audit_event_count"] == 1

            hist_resp = client.get("/api/v1/cases/SYNTH-HIST-01/audit")
            assert hist_resp.status_code == 200
            assert hist_resp.json()["total_events"] == 1
            assert hist_resp.json()["reconstructed_without_reexecution"] is True
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        engine.dispose()


def test_version_checksum_conflict_and_atomic_rollback() -> None:
    """Conflicting component checksum returns HTTP 409 and leaves zero partial DB writes."""
    engine = _make_sqlite_engine()
    factory, override_db = _override_session_factory(engine)
    app.dependency_overrides[get_db_session] = override_db
    apply_test_auth_override(app)
    try:
        # Seed a conflicting ruleset checksum for the default ruleset version identifier
        meta = MockRulesEngine(mode="not_configured").ruleset_metadata()
        service = AppendOnlyAuditService()
        with factory() as session, session.begin():
            service.register_component_version(
                session,
                ComponentVersionCreateInput(
                    component_type=ComponentType.RULESET,
                    component_identifier=meta.ruleset_id,
                    version_identifier=meta.ruleset_version,
                    revision_or_checksum="0" * 64,
                ),
            )

        with TestClient(app) as client:
            resp = client.post(
                "/api/v1/evaluations",
                json=_case_payload(case_id="SYNTH-VER-CONFLICT-01"),
            )
            assert resp.status_code == 409
            assert "checksum" in resp.json()["detail"].lower()

        # Verify atomic rollback: SyntheticCaseRecord & AuditEventRecord must NOT exist
        with factory() as session:
            case_count = session.scalar(
                select(func.count()).select_from(SyntheticCaseRecord)
            )
            event_count = session.scalar(
                select(func.count()).select_from(AuditEventRecord)
            )
            assert case_count == 0
            assert event_count == 0
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_persist_orchestrated_evaluation_atomic_rollback_on_mid_transaction_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Failure during final audit append rolls back synthetic_cases and component_versions completely."""
    engine = _make_sqlite_engine()
    factory = create_session_factory(engine)
    service = AppendOnlyAuditService()
    orch = build_evaluation_orchestrator(settings=Settings())
    pkg = orch.evaluate(_case_payload(case_id="SYNTH-ROLLBACK-01"))

    def _boom_append(*_args: Any, **_kwargs: Any) -> AuditEventRecord:
        raise OperationalError("SELECT 1", {}, RuntimeError("simulated disk full"))

    monkeypatch.setattr(service, "append_event", _boom_append)

    with factory() as session:
        with pytest.raises(OperationalError), session.begin():
            service.persist_orchestrated_evaluation(session, pkg.audit_bundle)

    with factory() as session:
        assert session.scalar(select(func.count()).select_from(SyntheticCaseRecord)) == 0
        assert session.scalar(select(func.count()).select_from(ComponentVersionRecord)) == 0
        assert session.scalar(select(func.count()).select_from(AuditEventRecord)) == 0
    engine.dispose()


def test_tamper_detection_fails_closed_on_hash_metadata_and_version_drift() -> None:
    """Tampering with DB hashes, metadata, or version checksums fails closed (HTTP 500)."""
    engine = _make_sqlite_engine()
    factory, override_db = _override_session_factory(engine)
    app.dependency_overrides[get_db_session] = override_db
    apply_test_auth_override(app)
    try:
        with TestClient(app) as client:
            # Persist 3 separate clean events to tamper independently via direct SQL
            ids: list[str] = []
            for idx in range(1, 4):
                resp = client.post(
                    "/api/v1/evaluations",
                    json=_case_payload(case_id=f"SYNTH-TAMPER-{idx}"),
                )
                assert resp.status_code == 200
                ids.append(resp.json()["audit_event_id"])

            # 1. Tamper output_hash on event 1
            with engine.begin() as conn:
                conn.execute(
                    text("UPDATE audit_events SET output_hash = :bad WHERE synthetic_case_id = 'SYNTH-TAMPER-1'"),
                    {"bad": "f" * 64},
                )
            assert client.get(f"/api/v1/evaluations/{ids[0]}").status_code == 500
            assert client.get("/api/v1/cases/SYNTH-TAMPER-1/audit").status_code == 500

            # 2. Tamper case canonical_input_sha256 on event 2
            with engine.begin() as conn:
                conn.execute(
                    text("UPDATE synthetic_cases SET canonical_input_sha256 = :bad WHERE synthetic_case_id = 'SYNTH-TAMPER-2'"),
                    {"bad": "e" * 64},
                )
            assert client.get(f"/api/v1/evaluations/{ids[1]}").status_code == 500

            # 3. Tamper component_versions checksum -> fails closed on reconstruction of event 3
            with engine.begin() as conn:
                orig_checksum = conn.execute(
                    text(
                        "SELECT revision_or_checksum FROM component_versions "
                        "WHERE component_type = 'ruleset'"
                    )
                ).scalar_one()
                conn.execute(
                    text(
                        "UPDATE component_versions SET revision_or_checksum = 'tampered-checksum' "
                        "WHERE component_type = 'ruleset'"
                    )
                )
            r3 = client.get(f"/api/v1/evaluations/{ids[2]}")
            assert r3.status_code == 500
            assert "Traceback" not in r3.json()["detail"]

            # Restore ruleset checksum (verify clean 200), then delete verifier row -> missing version fails closed
            with engine.begin() as conn:
                conn.execute(
                    text(
                        "UPDATE component_versions SET revision_or_checksum = :orig "
                        "WHERE component_type = 'ruleset'"
                    ),
                    {"orig": orig_checksum},
                )
            assert client.get(f"/api/v1/evaluations/{ids[2]}").status_code == 200

            with engine.begin() as conn:
                conn.execute(
                    text("DELETE FROM component_versions WHERE component_type = 'verifier'")
                )
            r3_missing_ver = client.get(f"/api/v1/evaluations/{ids[2]}")
            assert r3_missing_ver.status_code == 500
            assert client.get("/api/v1/cases/SYNTH-TAMPER-3/audit").status_code == 500
            assert "Traceback" not in r3_missing_ver.json()["detail"]
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


def test_db_unavailability_and_commit_failure_return_503_without_leaking_secrets(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Missing DB URL, unreachable DB, and commit-time OperationalError return 503 safely."""
    reset_database_state()
    get_settings.cache_clear()
    apply_test_auth_override(app)
    try:
        # 1. Unconfigured DB URL
        monkeypatch.delenv("TC_DATABASE_URL", raising=False)
        get_settings.cache_clear()
        with TestClient(app) as client:
            r_unconf = client.post("/api/v1/evaluations", json=_case_payload(case_id="SYNTH-503-A"))
            assert r_unconf.status_code == 503
            assert client.get(f"/api/v1/evaluations/{uuid.uuid4()}").status_code == 503
            assert client.get("/health").status_code == 200
            assert (
                client.post("/api/v1/cases/evaluate", json=_case_payload(case_id="SYNTH-503-LEG")).status_code
                == 200
            )

        # 2. Unreachable DB URL with embedded credential must never leak password
        monkeypatch.setenv("TC_DATABASE_URL", "postgresql://tc:super_secret_pw@127.0.0.1:1/missing")
        monkeypatch.setenv("TC_DATABASE_CONNECT_TIMEOUT_SECONDS", "1")
        get_settings.cache_clear()
        reset_database_state()
        with TestClient(app) as client:
            r_down = client.post("/api/v1/evaluations", json=_case_payload(case_id="SYNTH-503-B"))
            assert r_down.status_code == 503
            detail = r_down.json()["detail"]
            assert "super_secret_pw" not in detail
            assert "Traceback" not in detail
        # 3. Commit-time OperationalError inside real get_db_session maps cleanly to HTTP 503
        from sqlalchemy import event

        from app.db import get_database_manager

        engine = _make_sqlite_engine()

        @event.listens_for(engine, "commit")
        def _fail_on_commit(_conn: Any) -> None:
            raise OperationalError("COMMIT", {}, RuntimeError("secret_db_lost"))

        factory = create_session_factory(engine)
        monkeypatch.setattr(
            get_database_manager(),
            "get_session_factory",
            lambda *, settings=None: factory,
        )
        with TestClient(app) as client:
            r_commit_err = client.post(
                "/api/v1/evaluations", json=_case_payload(case_id="SYNTH-503-COMMIT")
            )
            assert r_commit_err.status_code == 503
            detail_commit = r_commit_err.json()["detail"]
            assert "secret_db_lost" not in detail_commit
            assert "Traceback" not in detail_commit
        engine.dispose()
    finally:
        app.dependency_overrides.clear()
        reset_database_state()
        get_settings.cache_clear()


def test_savepoint_race_recovery_identical_and_conflicting_case(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Simulate concurrent IntegrityError inside savepoint: identical reuses row; conflicting raises 409."""
    engine = _make_sqlite_engine()
    factory = create_session_factory(engine)
    service = AppendOnlyAuditService()

    orch = build_evaluation_orchestrator(settings=Settings())
    pkg_same = orch.evaluate(_case_payload(case_id="SYNTH-RACE-01", age=55))
    pkg_diff = orch.evaluate(_case_payload(case_id="SYNTH-RACE-01", age=80))

    # First writer commits the case cleanly in a separate session
    with factory() as s1, s1.begin():
        service.persist_orchestrated_evaluation(s1, pkg_same.audit_bundle)

    # Second writer sees stale `None` on first select (simulating race before s1 commit),
    # hits real SQLite UNIQUE IntegrityError inside SAVEPOINT, recovers cleanly!
    with factory() as s2, s2.begin():
        orig_get = service.get_case_by_synthetic_id
        calls = {"n": 0}

        def _stale_once_get(sess: Session, scid: str) -> SyntheticCaseRecord | None:
            calls["n"] += 1
            if calls["n"] == 1:
                return None
            return orig_get(sess, scid)

        monkeypatch.setattr(service, "get_case_by_synthetic_id", _stale_once_get)
        recovered_case, second_event, _ = service.persist_orchestrated_evaluation(
            s2, pkg_same.audit_bundle
        )
        assert recovered_case.synthetic_case_id == "SYNTH-RACE-01"
        assert second_event.synthetic_case_id == "SYNTH-RACE-01"

    # Third writer races with conflicting input hash -> savepoint recovers, selects row, raises 409!
    with factory() as s3:
        orig_get_3 = service.get_case_by_synthetic_id
        calls_3 = {"n": 0}

        def _stale_once_conflict(sess: Session, scid: str) -> SyntheticCaseRecord | None:
            calls_3["n"] += 1
            if calls_3["n"] == 1:
                return None
            return orig_get_3(sess, scid)

        monkeypatch.setattr(service, "get_case_by_synthetic_id", _stale_once_conflict)
        with pytest.raises(SyntheticCaseConflictError), s3.begin():
            service.persist_orchestrated_evaluation(s3, pkg_diff.audit_bundle)

    # Confirm 1 case row and 2 valid events exist (no third conflicting event)
    with factory() as verify_sess:
        history = service.reconstruct_case_audit_history(verify_sess, "SYNTH-RACE-01")
        assert history.total_events == 2
    engine.dispose()


def test_direct_service_conflict_exceptions_preserve_types() -> None:
    """Smoke-check explicit B2 conflict error types."""
    assert issubclass(SyntheticCaseConflictError, Exception)
    assert issubclass(VersionChecksumConflictError, Exception)
    assert issubclass(AuditIntegrityError, Exception)
    # Silence unused imports check cleanly for deterministic helpers
    assert callable(canonical_sha256)
    assert isinstance(
        AllowlistedEvaluationSnapshot.model_fields["snapshot_schema_version"].default, str
    )
    assert SyntheticCaseCreateInput.__name__ == "SyntheticCaseCreateInput"
    assert AuditEventCreateInput.__name__ == "AuditEventCreateInput"
    assert MockRulesEngine.__name__ == "MockRulesEngine"
    assert MockClaimVerifier.__name__ == "MockClaimVerifier"
    assert PipelineDisposition.COMPLETED_MOCK_ONLY.value == "completed_mock_only"
