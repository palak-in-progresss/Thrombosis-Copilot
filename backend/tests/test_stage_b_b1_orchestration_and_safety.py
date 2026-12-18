"""Comprehensive TDD tests for Phase 2B.1 Stage B Step B1.1:

- Exact concrete mock-class checks across RulesEngine, EvidenceRetriever,
  LLMProvider, ClaimVerifier (rejecting subclasses & duck-typed objects)
- Strict _APPROVED_MOCK_PROVIDER_IDS ('mock' and 'unconfigured' only; empty/missing rejected)
- Approved mock configurations continue working cleanly
- Metadata-method exception containment (no unhandled crashes or stack leaks)
- Structured output, malformed cited_chunk_ids, and verifier-outcome handling
- Deterministic disposition precedence preserving all coexisting causes
- Downstream component skipping on out-of-scope or blocked_missing_data gates
- Production HTTP POST /api/v1/evaluations coverage across all 5 dispositions & errors
- Strict preservation of POST /api/v1/cases/evaluate backward compatibility
"""

from collections.abc import Iterator
from typing import Any

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.config import Settings, get_settings
from app.db import Base, create_db_engine, create_session_factory, get_db_session
from app.llm import (
    LLMProviderMetadata,
    LLMRequest,
    LLMResponse,
    LLMStatus,
    MockLLMProvider,
    StructuredOutputStatus,
)
from app.main import app, create_app
from app.orchestration import (
    CaseEvaluationOrchestrator,
    PipelineDisposition,
    UnsafeConfigurationError,
    build_evaluation_orchestrator,
)
from app.orchestration.factory import get_evaluation_orchestrator
from app.rag import (
    EvidenceRetriever,
    MockEvidenceRetriever,
    RetrievalQuery,
    RetrievalResult,
    RetrievalStatus,
)
from app.rules import (
    MockRulesEngine,
    RuleExecutionRequest,
    RuleExecutionResult,
    RuleExecutionStatus,
    RulesetMetadata,
)
from app.verification import (
    MockClaimVerifier,
    VerificationBatchResult,
    VerificationRequest,
)
from tests.auth_helpers import apply_test_auth_override


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Yield a context-managed TestClient under default safe prototype settings."""
    apply_test_auth_override(app)
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


def _sqlite_session_override() -> tuple[Any, Iterator[None] | Any]:
    engine = create_db_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    session_factory = create_session_factory(engine)

    def _override_db_session() -> Iterator[Session]:
        session = session_factory()
        try:
            with session.begin():
                yield session
        finally:
            session.close()

    return engine, _override_db_session


def _valid_case_payload(
    *,
    case_id: str = "SYNTH-B1-001",
    active_bleeding_state: str = "known",
    clinical_question: str = "acute_vte_treatment",
    pregnancy_state: str = "not_applicable",
    optional_crcl_state: str | None = None,
) -> dict[str, Any]:
    bleeding_obj: dict[str, Any] = (
        {"state": "known", "value": "absent"}
        if active_bleeding_state == "known"
        else {"state": active_bleeding_state}
    )
    pregnancy_obj: dict[str, Any] = (
        {"state": "known", "value": "not_pregnant"}
        if pregnancy_state == "known"
        else {"state": pregnancy_state}
    )
    payload: dict[str, Any] = {
        "synthetic_case_id": case_id,
        "synthetic_data_attestation": True,
        "schema_version": "0.1.0-wp5",
        "clinical_question_type": {"state": "known", "value": clinical_question},
        "age_years": {"state": "known", "value": 64, "unit": "years"},
        "adult_scope_status": {"state": "known", "value": "adult_candidate"},
        "cancer_diagnosis_status": {"state": "known", "value": "confirmed"},
        "cancer_activity_status": {"state": "known", "value": "active"},
        "vte_diagnosis_status": {"state": "known", "value": "objectively_confirmed"},
        "vte_event_context": {"state": "known", "value": "acute_initial"},
        "currently_receiving_anticoagulation": {"state": "known", "value": "no"},
        "active_bleeding_status": bleeding_obj,
        "platelet_count_10e9_per_l": {"state": "known", "value": 210.0, "unit": "10^9/L"},
        "pregnancy_status": pregnancy_obj,
    }
    if optional_crcl_state is not None:
        payload["creatinine_clearance_ml_min"] = {"state": optional_crcl_state}
    return payload


# ---------------------------------------------------------------------------
# 1. Exact concrete mock enforcement, approved configs & provider ID checks
# ---------------------------------------------------------------------------


def test_exact_concrete_mock_classes_and_approved_configs_work() -> None:
    """Exact MockRulesEngine, MockEvidenceRetriever, MockLLMProvider, MockClaimVerifier pass."""
    for provider_id in ("mock", "unconfigured", "MOCK", " unconfigured "):
        settings = Settings(llm_provider_id=provider_id)
        orch = build_evaluation_orchestrator(
            settings=settings,
            rules_engine=MockRulesEngine(mode="not_configured"),
            retriever=MockEvidenceRetriever(
                mode="success",
                fixture_items=MockEvidenceRetriever.build_synthetic_fixture_items(),
            ),
            llm_provider=MockLLMProvider.from_settings(settings),
            claim_verifier=MockClaimVerifier(mode="not_evaluated"),
        )
        pkg = orch.evaluate(_valid_case_payload(case_id="SYNTH-EXACT-OK"))
        assert pkg.result.disposition == PipelineDisposition.COMPLETED_MOCK_ONLY
        assert pkg.result.clinical_safety_verified is False
        assert pkg.result.treatment_recommendation_emitted is False


@pytest.mark.parametrize("bad_provider_id", ["", "   ", "local-mock", "openai", "anthropic"])
def test_empty_or_unapproved_provider_ids_rejected(
    bad_provider_id: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Empty, missing, or non-mock TC_LLM_PROVIDER_ID values fail closed."""
    get_settings.cache_clear()
    monkeypatch.setenv("TC_LLM_PROVIDER_ID", bad_provider_id)
    try:
        settings = get_settings()
        with pytest.raises(UnsafeConfigurationError):
            build_evaluation_orchestrator(settings=settings)
    finally:
        monkeypatch.delenv("TC_LLM_PROVIDER_ID", raising=False)
        get_settings.cache_clear()


def test_missing_none_provider_id_and_empty_provider_metadata_rejected() -> None:
    """None provider ID in Settings and empty provider_id in provider_metadata() fail closed."""
    with pytest.raises(UnsafeConfigurationError):
        build_evaluation_orchestrator(settings=Settings(llm_provider_id=None))

    empty_meta_llm = MockLLMProvider(mode="success", provider_id="mock")
    empty_meta_llm._provider_id = ""
    with pytest.raises(UnsafeConfigurationError):
        build_evaluation_orchestrator(settings=Settings(), llm_provider=empty_meta_llm)


def test_unsafe_runtime_settings_rejected_at_factory_startup_and_readiness(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Unsafe prototype flags and unapproved TC_LLM_PROVIDER_ID fail startup & /ready (503)."""
    unsafe_cases = [
        {"TC_ENABLE_CLINICAL_RULES_EXECUTION": "true"},
        {"TC_ENABLE_EXTERNAL_LLM_CALLS": "true"},
        {"TC_LLM_API_BASE_URL": "https://example.invalid/v1"},
        {"TC_ENABLE_MOCK_PIPELINE_ONLY": "false"},
        {"TC_LLM_PROVIDER_ID": "openai"},
        {"TC_LLM_PROVIDER_ID": ""},
    ]
    for env_patch in unsafe_cases:
        get_settings.cache_clear()
        for k, v in env_patch.items():
            monkeypatch.setenv(k, v)
        try:
            settings = get_settings()
            with pytest.raises(UnsafeConfigurationError):
                build_evaluation_orchestrator(settings=settings)

            test_app = create_app()
            with pytest.raises(UnsafeConfigurationError):
                with TestClient(test_app):
                    pass

            direct_client = TestClient(test_app, raise_server_exceptions=False)
            ready_resp = direct_client.get("/ready")
            assert ready_resp.status_code == 503
            assert ready_resp.json()["status"] == "not_ready"
        finally:
            for k in env_patch:
                monkeypatch.delenv(k, raising=False)
            get_settings.cache_clear()


def test_subclasses_with_overridden_behavior_and_spoofed_protocols_rejected() -> None:
    """Subclasses of Mock* and duck-typed protocols must all fail closed before executing."""

    class _SubclassedRules(MockRulesEngine):
        called = False

        def evaluate(self, request: RuleExecutionRequest) -> RuleExecutionResult:
            _SubclassedRules.called = True
            return super().evaluate(request)

    class _SubclassedRetriever(MockEvidenceRetriever):
        called = False

        def retrieve(self, query: RetrievalQuery) -> RetrievalResult:
            _SubclassedRetriever.called = True
            return super().retrieve(query)

    class _SubclassedLLM(MockLLMProvider):
        called = False

        def generate(self, request: LLMRequest) -> LLMResponse:
            _SubclassedLLM.called = True
            return super().generate(request)

    class _SubclassedVerifier(MockClaimVerifier):
        called = False

        def verify(self, request: VerificationRequest) -> VerificationBatchResult:
            _SubclassedVerifier.called = True
            return super().verify(request)

    class _ExternalRetriever:
        called = False

        def retrieve(self, query: RetrievalQuery) -> RetrievalResult:
            _ExternalRetriever.called = True
            raise AssertionError("External EvidenceRetriever must never execute.")

    assert isinstance(_ExternalRetriever(), EvidenceRetriever)

    for bad_kwargs in (
        {"rules_engine": _SubclassedRules(mode="not_configured")},
        {"retriever": _SubclassedRetriever(mode="not_configured")},
        {"llm_provider": _SubclassedLLM(mode="success")},
        {"claim_verifier": _SubclassedVerifier(mode="not_evaluated")},
        {"retriever": _ExternalRetriever()},
    ):
        with pytest.raises(UnsafeConfigurationError):
            build_evaluation_orchestrator(settings=Settings(), **bad_kwargs)  # type: ignore[arg-type]

    for bad_orch in (
        CaseEvaluationOrchestrator(
            rules_engine=_SubclassedRules(mode="not_configured"),
            retriever=MockEvidenceRetriever(mode="not_configured"),
            llm_provider=MockLLMProvider(mode="success"),
            claim_verifier=MockClaimVerifier(mode="not_evaluated"),
            settings=Settings(),
        ),
        CaseEvaluationOrchestrator(
            rules_engine=MockRulesEngine(mode="not_configured"),
            retriever=_SubclassedRetriever(mode="not_configured"),
            llm_provider=MockLLMProvider(mode="success"),
            claim_verifier=MockClaimVerifier(mode="not_evaluated"),
            settings=Settings(),
        ),
        CaseEvaluationOrchestrator(
            rules_engine=MockRulesEngine(mode="not_configured"),
            retriever=MockEvidenceRetriever(mode="not_configured"),
            llm_provider=_SubclassedLLM(mode="success"),
            claim_verifier=MockClaimVerifier(mode="not_evaluated"),
            settings=Settings(),
        ),
        CaseEvaluationOrchestrator(
            rules_engine=MockRulesEngine(mode="not_configured"),
            retriever=MockEvidenceRetriever(mode="not_configured"),
            llm_provider=MockLLMProvider(mode="success"),
            claim_verifier=_SubclassedVerifier(mode="not_evaluated"),
            settings=Settings(),
        ),
    ):
        with pytest.raises(UnsafeConfigurationError):
            bad_orch.evaluate(_valid_case_payload())

    assert _SubclassedRules.called is False
    assert _SubclassedRetriever.called is False
    assert _SubclassedLLM.called is False
    assert _SubclassedVerifier.called is False
    assert _ExternalRetriever.called is False


def test_component_metadata_exceptions_contained_safely(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exceptions thrown inside ruleset_metadata() or provider_metadata() must fail safely."""
    engine, override_db = _sqlite_session_override()
    rules_engine = MockRulesEngine(mode="not_configured")

    def _explode_rules_meta() -> RulesetMetadata:
        raise RuntimeError("sensitive_internal_ruleset_path=/secret/rules.yaml")

    monkeypatch.setattr(rules_engine, "ruleset_metadata", _explode_rules_meta)
    bad_rules_orch = CaseEvaluationOrchestrator(
        rules_engine=rules_engine,
        retriever=MockEvidenceRetriever(mode="not_configured"),
        llm_provider=MockLLMProvider(mode="success"),
        claim_verifier=MockClaimVerifier(mode="not_evaluated"),
        settings=Settings(),
    )
    app.dependency_overrides[get_db_session] = override_db
    apply_test_auth_override(app)
    app.dependency_overrides[get_evaluation_orchestrator] = lambda: bad_rules_orch
    try:
        resp = client.post("/api/v1/evaluations", json=_valid_case_payload())
        assert resp.status_code == 503
        detail = resp.json()["detail"]
        assert "Traceback" not in detail
        assert "secret" not in detail.lower()
        assert "Database service" not in detail
    finally:
        app.dependency_overrides.clear()

    llm_provider = MockLLMProvider(mode="success")

    def _explode_llm_meta() -> LLMProviderMetadata:
        raise ValueError("secret_token=abc123")

    monkeypatch.setattr(llm_provider, "provider_metadata", _explode_llm_meta)
    bad_llm_orch = CaseEvaluationOrchestrator(
        rules_engine=MockRulesEngine(mode="not_configured"),
        retriever=MockEvidenceRetriever(mode="not_configured"),
        llm_provider=llm_provider,
        claim_verifier=MockClaimVerifier(mode="not_evaluated"),
        settings=Settings(),
    )
    app.dependency_overrides[get_db_session] = override_db
    apply_test_auth_override(app)
    app.dependency_overrides[get_evaluation_orchestrator] = lambda: bad_llm_orch
    try:
        resp = client.post("/api/v1/evaluations", json=_valid_case_payload())
        assert resp.status_code == 503
        detail = resp.json()["detail"]
        assert "Traceback" not in detail
        assert "abc123" not in detail
        assert "Database service" not in detail
    finally:
        app.dependency_overrides.clear()
        engine.dispose()


# ---------------------------------------------------------------------------
# 2. Structured output, malformed cited_chunk_ids, & verifier outcome states
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("output_status", "payload"),
    [
        (StructuredOutputStatus.INVALID_JSON, None),
        (StructuredOutputStatus.UNSTRUCTURED_TEXT, None),
        (StructuredOutputStatus.NOT_EVALUATED, {"summary": "Unchecked", "cited_chunk_ids": []}),
        (StructuredOutputStatus.NOT_APPLICABLE, {"summary": "No schema", "cited_chunk_ids": []}),
        (StructuredOutputStatus.VALID_JSON_SCHEMA, None),
        (
            StructuredOutputStatus.VALID_JSON_SCHEMA,
            {"summary": "Non-list citation", "cited_chunk_ids": "FAKE-CHUNK-1"},
        ),
        (
            StructuredOutputStatus.VALID_JSON_SCHEMA,
            {"summary": "Blank citation", "cited_chunk_ids": ["   "]},
        ),
        (
            StructuredOutputStatus.VALID_JSON_SCHEMA,
            {"summary": "Non-str entry", "cited_chunk_ids": [123]},
        ),
    ],
)
def test_llm_success_with_bad_structured_output_or_malformed_citations_refused(
    monkeypatch: pytest.MonkeyPatch,
    output_status: StructuredOutputStatus,
    payload: dict[str, Any] | None,
) -> None:
    """LLMStatus.SUCCESS never guarantees valid structured output or safe citations."""
    llm_provider = MockLLMProvider(mode="success")

    def _custom_generate(request: LLMRequest) -> LLMResponse:
        return LLMResponse(
            status=LLMStatus.SUCCESS,
            generated_content="stub content",
            structured_payload=payload,
            model_id=request.model_id,
            provider_id="mock",
            model_revision="local-mock",
            prompt_version=request.prompt_version,
            structured_output_status=output_status,
        )

    monkeypatch.setattr(llm_provider, "generate", _custom_generate)
    orch = CaseEvaluationOrchestrator(
        rules_engine=MockRulesEngine(mode="not_configured"),
        retriever=MockEvidenceRetriever(
            mode="success",
            fixture_items=MockEvidenceRetriever.build_synthetic_fixture_items(),
        ),
        llm_provider=llm_provider,
        claim_verifier=MockClaimVerifier(mode="not_evaluated"),
        settings=Settings(),
    )
    pkg = orch.evaluate(_valid_case_payload(case_id="SYNTH-BAD-STRUCT"))
    assert pkg.result.disposition == PipelineDisposition.REFUSED
    assert pkg.result.clinical_safety_verified is False
    assert pkg.result.treatment_recommendation_emitted is False


@pytest.mark.parametrize(
    ("verifier_mode", "expected_disposition"),
    [
        ("not_evaluated", PipelineDisposition.COMPLETED_MOCK_ONLY),
        ("insufficient_evidence", PipelineDisposition.DEGRADED),
        ("contradicted_fixture", PipelineDisposition.DEGRADED),
        ("failed", PipelineDisposition.DEGRADED),
    ],
)
def test_verifier_outcomes_distinguish_not_evaluated_from_insufficient_or_failed(
    verifier_mode: str,
    expected_disposition: PipelineDisposition,
) -> None:
    """Executed verification with insufficient/contradicted/failed claims cannot return completed_mock_only."""
    orch = CaseEvaluationOrchestrator(
        rules_engine=MockRulesEngine(mode="not_configured"),
        retriever=MockEvidenceRetriever(
            mode="success",
            fixture_items=MockEvidenceRetriever.build_synthetic_fixture_items(),
        ),
        llm_provider=MockLLMProvider(mode="success"),
        claim_verifier=MockClaimVerifier(mode=verifier_mode),
        settings=Settings(),
    )
    pkg = orch.evaluate(_valid_case_payload(case_id=f"SYNTH-VER-{verifier_mode}"))
    assert pkg.result.disposition == expected_disposition
    assert pkg.result.clinical_safety_verified is False


# ---------------------------------------------------------------------------
# 3. Downstream skipping & simultaneous-failure disposition precedence
# ---------------------------------------------------------------------------


def test_downstream_components_skipped_distinctly_on_refused_and_blocked_gates() -> None:
    """Out-of-scope or blocked_missing_data cases skip downstream execution and mark skipped."""
    orch = build_evaluation_orchestrator(settings=Settings())

    oos_pkg = orch.evaluate(
        _valid_case_payload(case_id="SYNTH-SKIP-OOS", clinical_question="primary_prophylaxis")
    )
    oos = oos_pkg.result
    assert oos.disposition == PipelineDisposition.REFUSED
    assert oos.component_statuses.rules_status == RuleExecutionStatus.SKIPPED
    assert oos.component_statuses.retrieval_status == RetrievalStatus.SKIPPED
    assert oos.component_statuses.llm_status == LLMStatus.SKIPPED
    assert oos.component_statuses.verification_status == "skipped"

    blocked_pkg = orch.evaluate(
        _valid_case_payload(case_id="SYNTH-SKIP-BLK", active_bleeding_state="unknown")
    )
    blk = blocked_pkg.result
    assert blk.disposition == PipelineDisposition.BLOCKED_MISSING_DATA
    assert blk.component_statuses.rules_status == RuleExecutionStatus.SKIPPED
    assert blk.component_statuses.retrieval_status == RetrievalStatus.SKIPPED
    assert blk.component_statuses.llm_status == LLMStatus.SKIPPED
    assert blk.component_statuses.verification_status == "skipped"


def test_simultaneous_failure_precedence_preserves_all_applicable_reasons(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Most conservative disposition wins while preserving every coexisting cause."""
    llm_provider = MockLLMProvider(mode="success")

    def _ghost_citation_generate(request: LLMRequest) -> LLMResponse:
        return LLMResponse(
            status=LLMStatus.SUCCESS,
            generated_content='{"cited_chunk_ids": ["GHOST-CHUNK"]}',
            structured_payload={"summary": "Bad", "cited_chunk_ids": ["GHOST-CHUNK"]},
            model_id=request.model_id,
            provider_id="mock",
            model_revision="local-mock",
            prompt_version=request.prompt_version,
            structured_output_status=StructuredOutputStatus.VALID_JSON_SCHEMA,
        )

    monkeypatch.setattr(llm_provider, "generate", _ghost_citation_generate)

    # FAILED + REFUSED + DEGRADED -> disposition FAILED, all reasons retained
    orch_failed = CaseEvaluationOrchestrator(
        rules_engine=MockRulesEngine(mode="failed", error_message="Rules engine fault"),
        retriever=MockEvidenceRetriever(mode="failed", error_message="Retriever backend offline"),
        llm_provider=llm_provider,
        claim_verifier=MockClaimVerifier(mode="failed", error_message="Verifier fault"),
        settings=Settings(),
    )
    pkg_failed = orch_failed.evaluate(
        _valid_case_payload(case_id="SYNTH-PREC-01", optional_crcl_state="unknown")
    )
    joined_failed = " | ".join(pkg_failed.result.disposition_reasons)
    assert pkg_failed.result.disposition == PipelineDisposition.FAILED
    assert "Rules engine fault" in joined_failed
    assert "GHOST-CHUNK" in joined_failed
    assert "Retriever backend offline" in joined_failed
    assert "Verifier fault" in joined_failed
    assert "creatinine_clearance_ml_min" in joined_failed

    # REFUSED + BLOCKED_MISSING_DATA (both pre-gate conditions simultaneously) -> REFUSED, both retained
    orch_default = build_evaluation_orchestrator(settings=Settings())
    pkg_oos_missing = orch_default.evaluate(
        _valid_case_payload(
            case_id="SYNTH-PREC-02",
            clinical_question="primary_prophylaxis",
            active_bleeding_state="unknown",
        )
    )
    joined_oos_missing = " | ".join(pkg_oos_missing.result.disposition_reasons)
    assert pkg_oos_missing.result.disposition == PipelineDisposition.REFUSED
    assert "primary_prophylaxis" in joined_oos_missing
    assert "active_bleeding_status" in joined_oos_missing


# ---------------------------------------------------------------------------
# 4. Production-path HTTP tests for POST /api/v1/evaluations & legacy endpoint
# ---------------------------------------------------------------------------


def test_http_post_evaluations_all_dispositions_and_error_paths(
    client: TestClient,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Exercise POST /api/v1/evaluations over real FastAPI routing for every disposition & error."""
    monkeypatch.delenv("TC_DATABASE_URL", raising=False)
    get_settings.cache_clear()

    # Without DB configured, /api/v1/evaluations fails closed with 503 while legacy route stays 200
    resp_no_db = client.post(
        "/api/v1/evaluations",
        json=_valid_case_payload(case_id="SYNTH-NO-DB-01"),
    )
    assert resp_no_db.status_code == 503

    engine, override_db = _sqlite_session_override()
    app.dependency_overrides[get_db_session] = override_db
    apply_test_auth_override(app)
    try:
        # 1. completed_mock_only
        resp_ok = client.post(
            "/api/v1/evaluations",
            json=_valid_case_payload(case_id="SYNTH-HTTP-OK", pregnancy_state="not_applicable"),
        )
        assert resp_ok.status_code == 200
        body_ok = resp_ok.json()
        assert body_ok["disposition"] == "completed_mock_only"
        assert body_ok["persistence_status"] == "persisted"
        assert body_ok["audit_event_id"]
        assert body_ok["case_record_id"]
        assert body_ok["treatment_recommendation_emitted"] is False
        assert body_ok["clinical_safety_verified"] is False
        assert "pregnancy_status" in body_ok["not_applicable_fields_preserved"]

        # 2. blocked_missing_data
        resp_blk = client.post(
            "/api/v1/evaluations",
            json=_valid_case_payload(case_id="SYNTH-HTTP-BLK", active_bleeding_state="unknown"),
        )
        assert resp_blk.status_code == 200
        assert resp_blk.json()["disposition"] == "blocked_missing_data"
        assert resp_blk.json()["component_statuses"]["llm_status"] == "skipped"

        # 3. refused (out-of-scope)
        resp_ref = client.post(
            "/api/v1/evaluations",
            json=_valid_case_payload(
                case_id="SYNTH-HTTP-REF", clinical_question="primary_prophylaxis"
            ),
        )
        assert resp_ref.status_code == 200
        assert resp_ref.json()["disposition"] == "refused"
        assert resp_ref.json()["component_statuses"]["rules_status"] == "skipped"

        # 4. degraded (retriever failure)
        deg_orch = CaseEvaluationOrchestrator(
            rules_engine=MockRulesEngine(mode="not_configured"),
            retriever=MockEvidenceRetriever(mode="failed", error_message="Vector store timeout"),
            llm_provider=MockLLMProvider(mode="success"),
            claim_verifier=MockClaimVerifier(mode="not_evaluated"),
            settings=Settings(),
        )
        app.dependency_overrides[get_evaluation_orchestrator] = lambda: deg_orch
        try:
            resp_deg = client.post(
                "/api/v1/evaluations", json=_valid_case_payload(case_id="SYNTH-HTTP-DEG")
            )
            assert resp_deg.status_code == 200
            assert resp_deg.json()["disposition"] == "degraded"
        finally:
            app.dependency_overrides.pop(get_evaluation_orchestrator, None)

        # 5. failed (rules engine failure)
        fail_orch = CaseEvaluationOrchestrator(
            rules_engine=MockRulesEngine(mode="failed", error_message="Rules engine crashed"),
            retriever=MockEvidenceRetriever(mode="not_configured"),
            llm_provider=MockLLMProvider(mode="success"),
            claim_verifier=MockClaimVerifier(mode="not_evaluated"),
            settings=Settings(),
        )
        app.dependency_overrides[get_evaluation_orchestrator] = lambda: fail_orch
        try:
            resp_fail = client.post(
                "/api/v1/evaluations", json=_valid_case_payload(case_id="SYNTH-HTTP-FAIL")
            )
            assert resp_fail.status_code == 200
            assert resp_fail.json()["disposition"] == "failed"
        finally:
            app.dependency_overrides.pop(get_evaluation_orchestrator, None)

        # 6. Unsafe RulesEngine (subclass) -> HTTP 503 (no Traceback)
        class _ClinicalSubclassRulesEngine(MockRulesEngine):
            pass

        unsafe_rules_orch = CaseEvaluationOrchestrator(
            rules_engine=_ClinicalSubclassRulesEngine(mode="not_configured"),
            retriever=MockEvidenceRetriever(mode="not_configured"),
            llm_provider=MockLLMProvider(mode="success"),
            claim_verifier=MockClaimVerifier(mode="not_evaluated"),
            settings=Settings(),
        )
        app.dependency_overrides[get_evaluation_orchestrator] = lambda: unsafe_rules_orch
        try:
            resp_ur = client.post("/api/v1/evaluations", json=_valid_case_payload())
            assert resp_ur.status_code == 503
            assert "Traceback" not in resp_ur.json()["detail"]
        finally:
            app.dependency_overrides.pop(get_evaluation_orchestrator, None)

        # 7. Unsafe LLMProvider -> HTTP 503 (no Traceback)
        class _ExternalLLM:
            def provider_metadata(self) -> LLMProviderMetadata:
                return LLMProviderMetadata(
                    provider_id="external",
                    model_id="remote-llm",
                    is_local_mock=False,
                )

            def generate(self, request: LLMRequest) -> LLMResponse:
                raise AssertionError("Should never execute")

        unsafe_llm_orch = CaseEvaluationOrchestrator(
            rules_engine=MockRulesEngine(mode="not_configured"),
            retriever=MockEvidenceRetriever(mode="not_configured"),
            llm_provider=_ExternalLLM(),
            claim_verifier=MockClaimVerifier(mode="not_evaluated"),
            settings=Settings(),
        )
        app.dependency_overrides[get_evaluation_orchestrator] = lambda: unsafe_llm_orch
        try:
            resp_ul = client.post("/api/v1/evaluations", json=_valid_case_payload())
            assert resp_ul.status_code == 503
            assert "Traceback" not in resp_ul.json()["detail"]
        finally:
            app.dependency_overrides.pop(get_evaluation_orchestrator, None)

        # 8. Invalid schema / PHI rejection -> HTTP 422
        bad_payload = _valid_case_payload(case_id="MRN-12345")
        resp_422 = client.post("/api/v1/evaluations", json=bad_payload)
        assert resp_422.status_code == 422

        # 9. Existing /api/v1/cases/evaluate contract untouched
        legacy_resp = client.post(
            "/api/v1/cases/evaluate",
            json=_valid_case_payload(case_id="SYNTH-LEGACY-01", pregnancy_state="not_applicable"),
        )
        assert legacy_resp.status_code == 200
        assert legacy_resp.json()["processing_status"] == "completed_mock_evaluation"
        assert legacy_resp.json()["treatment_recommendation_emitted"] is False
    finally:
        app.dependency_overrides.clear()
        engine.dispose()
