"""Unit and integration tests for Phase 2A.2 technical interfaces and orchestrator."""

from pathlib import Path
import socket
from typing import Any

from pydantic import ValidationError
import pytest
from sqlalchemy import select
from sqlalchemy.pool import StaticPool

from app.audit import AppendOnlyAuditService
from app.config import Settings
from app.db import Base, create_db_engine, create_session_factory, transaction_scope
from app.evaluation import (
    DEFAULT_EXPERIMENTS,
    CaseEvaluator,
    DeterministicCaseEvaluator,
    EvaluationDataset,
    ReproducibilityMetadata,
    SafetyFlagSummary,
)
from app.llm import (
    LLMProvider,
    LLMRequest,
    LLMStatus,
    MockLLMProvider,
    StructuredOutputStatus,
)
from app.models import AuditEventRecord, ComponentType, ComponentVersionRecord, SyntheticCaseRecord
from app.orchestration import CaseEvaluationOrchestrator
from app.rag import (
    EvidenceDocument,
    EvidenceRetriever,
    EvidenceSource,
    MockEvidenceRetriever,
    RetrievalConfiguration,
    RetrievalMethod,
    RetrievalQuery,
    RetrievalResult,
    RetrievalStatus,
)
from app.rules import (
    MockRulesEngine,
    RuleEvaluationStatus,
    RuleExecutionRequest,
    RuleExecutionResult,
    RuleExecutionStatus,
    RulesEngine,
    assess_structural_scope,
    summarize_missing_and_states,
)
from app.schemas.case import SyntheticCaseRequest
from app.schemas.evaluation import (
    CaseCategory,
    DatasetSplit,
    EvaluationCase,
    ExpectedOutcomeType,
    ExperimentId,
    FieldState,
    InputFieldValue,
    ModelResponse,
    RefusalOutcome,
    SafetyStatus,
)
from app.verification import (
    Claim,
    ClaimEvidence,
    ClaimVerifier,
    MockClaimVerifier,
    VerificationRequest,
    VerificationResult,
    VerificationStatus,
)


def _sample_case_payload(
    *,
    case_id: str = "SYNTH-2A2-001",
    with_unknown_and_na: bool = False,
) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "synthetic_case_id": case_id,
        "synthetic_data_attestation": True,
        "schema_version": "0.1.0-wp5",
        "clinical_question_type": {"state": "known", "value": "acute_vte_treatment"},
        "age_years": {"state": "known", "value": 62, "unit": "years"},
        "adult_scope_status": {"state": "known", "value": "adult_candidate"},
        "cancer_diagnosis_status": {"state": "known", "value": "confirmed"},
        "vte_diagnosis_status": {"state": "known", "value": "objectively_confirmed"},
        "currently_receiving_anticoagulation": {"state": "known", "value": "no"},
        "active_bleeding_status": {"state": "known", "value": "absent"},
        "platelet_count_10e9_per_l": {"state": "known", "value": 195.0, "unit": "10^9/L"},
        "pregnancy_status": {"state": "known", "value": "not_pregnant"},
    }
    if with_unknown_and_na:
        payload["active_bleeding_status"] = {"state": "unknown"}
        payload["pregnancy_status"] = {"state": "not_applicable"}
        payload["external_risk_score_supplied"] = {"state": "not_applicable"}
    return payload


# ---------------------------------------------------------------------------
# 1. Rules engine tests
# ---------------------------------------------------------------------------


def test_rules_engine_not_configured_and_empty_ruleset_preserve_states() -> None:
    """MockRulesEngine distinguishes not_configured vs empty configured ruleset safely."""
    request = SyntheticCaseRequest.model_validate(_sample_case_payload(with_unknown_and_na=True))
    missing_summary = summarize_missing_and_states(request)

    not_cfg = MockRulesEngine(mode="not_configured")
    assert isinstance(not_cfg, RulesEngine)
    meta = not_cfg.ruleset_metadata()
    assert meta.clinical_approved is False
    assert meta.rule_count == 0

    rule_req = RuleExecutionRequest(
        case_id=request.synthetic_case_id,
        case_payload=request,
        missing_summary=missing_summary,
        ruleset_id=meta.ruleset_id,
        ruleset_version=meta.ruleset_version,
    )
    res_not_cfg = not_cfg.evaluate(rule_req)
    assert res_not_cfg.status == RuleExecutionStatus.NOT_CONFIGURED
    assert res_not_cfg.rules_executed is False
    assert res_not_cfg.clinical_safety_status == "not_evaluated"
    assert "active_bleeding_status" in res_not_cfg.unknown_fields
    assert "pregnancy_status" in res_not_cfg.not_applicable_fields

    empty_cfg = MockRulesEngine(mode="empty_configured")
    res_empty = empty_cfg.evaluate(rule_req)
    assert res_empty.status == RuleExecutionStatus.CONFIGURED_EXECUTED
    assert res_empty.rules_executed is True
    assert res_empty.clinical_safety_status == "no_configured_rule_trigger_detected"
    assert res_empty.rule_records[0].status == RuleEvaluationStatus.NOT_EVALUATED_MISSING_DATA
    assert "active_bleeding_status" in res_empty.rule_records[0].unknown_fields_preserved

    failed_engine = MockRulesEngine(mode="failed", error_message="Ruleset YAML invalid")
    res_failed = failed_engine.evaluate(rule_req)
    assert res_failed.status == RuleExecutionStatus.FAILED
    assert res_failed.rules_executed is False
    assert res_failed.clinical_safety_status == "not_evaluated"
    assert res_failed.error_message == "Ruleset YAML invalid"

    # Contract invariant rejects marking not_configured rules as safe or executed.
    with pytest.raises(ValidationError):
        RuleExecutionResult(
            status=RuleExecutionStatus.NOT_CONFIGURED,
            ruleset=meta,
            clinical_safety_status="no_configured_rule_trigger_detected",
            rules_executed=True,
        )


# ---------------------------------------------------------------------------
# 2. Retrieval tests
# ---------------------------------------------------------------------------


def test_evidence_retrieval_distinguishes_success_empty_not_configured_and_failed() -> None:
    """MockEvidenceRetriever preserves provenance and separates empty/not_configured/failed."""
    source = EvidenceSource(
        source_id="SRC-CH-001",
        title="ASH Topic 6 CAT Chapter",
        source_type="review",
        publication_year=2025,
    )
    doc = EvidenceDocument(
        document_id="MOCK-DOC-CH-001",
        source_id=source.source_id,
        document_version="mock-fixture-v1",
    )
    fixtures = MockEvidenceRetriever.build_synthetic_fixture_items()
    query = RetrievalQuery(
        query_text="ASH Topic 6 cancer-associated VTE DOAC",
        case_id="SYNTH-2A2-001",
        config=RetrievalConfiguration(corpus_version="corpus-v0.1", top_k=5),
    )

    retriever_ok = MockEvidenceRetriever(mode="success", fixture_items=fixtures)
    assert isinstance(retriever_ok, EvidenceRetriever)
    res_ok = retriever_ok.retrieve(query)
    assert res_ok.status == RetrievalStatus.SUCCESS
    assert res_ok.executed is True
    assert len(res_ok.items) == 1
    chunk = res_ok.items[0].chunk
    assert chunk.source_id == doc.source_id
    assert chunk.document_version == doc.document_version
    assert res_ok.items[0].supports_claim_verified is False
    assert chunk.to_evidence_reference().source_version == doc.document_version

    res_empty = MockEvidenceRetriever(mode="empty").retrieve(query)
    assert res_empty.status == RetrievalStatus.EMPTY
    assert res_empty.executed is True
    assert res_empty.items == []

    res_not_cfg = MockEvidenceRetriever(mode="not_configured").retrieve(query)
    assert res_not_cfg.status == RetrievalStatus.NOT_CONFIGURED
    assert res_not_cfg.executed is False
    assert res_not_cfg.items == []

    res_failed = MockEvidenceRetriever(
        mode="failed", error_message="pgvector index unavailable"
    ).retrieve(query)
    assert res_failed.status == RetrievalStatus.FAILED
    assert res_failed.executed is False
    assert res_failed.error_message == "pgvector index unavailable"

    # Contract invariant rejects marking EMPTY with executed=False.
    with pytest.raises(ValidationError):
        RetrievalResult(
            status=RetrievalStatus.EMPTY,
            corpus_version="v1",
            retrieval_method=RetrievalMethod.MOCK,
            executed=False,
            items=[],
        )


# ---------------------------------------------------------------------------
# 3. LLM provider tests
# ---------------------------------------------------------------------------


def test_llm_provider_deterministic_config_errors_and_no_network_calls(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """MockLLMProvider operates deterministically offline and rejects secret metadata."""

    def _fail_network(*_args: Any, **_kwargs: Any) -> Any:
        raise AssertionError("External network socket calls are forbidden in MockLLMProvider!")

    monkeypatch.setattr(socket, "create_connection", _fail_network)

    # Reject secret keys inside request_metadata
    with pytest.raises(ValidationError):
        LLMRequest(
            model_id="mock-model",
            prompt_version="v1",
            system_instructions="Explain",
            user_content="Case summary",
            request_metadata={"api_key": "must-not-be-stored"},
        )

    req = LLMRequest(
        model_id="mock-non-clinical-v0",
        prompt_version="0.0.0-placeholder",
        system_instructions="Explain conservatively.",
        user_content="Synthetic case summary.",
        structured_output_schema_id="OrchestratedExplanationPayload_v1",
        request_metadata={"case_id": "SYNTH-2A2-001", "available_chunk_ids": ["MOCK-CHUNK-001"]},
    )

    provider = MockLLMProvider.from_settings(Settings(llm_provider_id="mock"))
    assert isinstance(provider, LLMProvider)
    r1 = provider.generate(req)
    r2 = provider.generate(req)
    assert r1.status == LLMStatus.SUCCESS
    assert r1.structured_output_status == StructuredOutputStatus.VALID_JSON_SCHEMA
    assert r1.generated_content == r2.generated_content
    assert r1.structured_payload is not None
    assert r1.structured_payload["treatment_recommendation_emitted"] is False

    # Missing configuration via Settings(llm_provider_id=None)
    unconfigured = MockLLMProvider.from_settings(Settings(llm_provider_id=None))
    r_unc = unconfigured.generate(req)
    assert r_unc.status == LLMStatus.NOT_CONFIGURED
    assert r_unc.generated_content is None
    assert r_unc.error is not None

    # Provider execution failure
    failed_provider = MockLLMProvider(mode="failed", error_message="Rate limit simulated")
    r_fail = failed_provider.generate(req)
    assert r_fail.status == LLMStatus.FAILED
    assert r_fail.error is not None
    assert r_fail.error.message == "Rate limit simulated"


# ---------------------------------------------------------------------------
# 4. Claim verification tests
# ---------------------------------------------------------------------------


def test_claim_verification_separates_citation_existence_from_entailment() -> None:
    """MockClaimVerifier never equates matching citation IDs with entailment."""
    evidence = [
        ClaimEvidence(
            chunk_id="MOCK-CHUNK-001",
            source_id="SRC-CH-001",
            document_version="v1",
            excerpt="Synthetic passage A.",
        )
    ]
    claim = Claim(
        claim_id="CLM-1",
        claim_text="Summary mentions SRC-CH-001.",
        cited_chunk_ids=["MOCK-CHUNK-001"],
    )
    v_req = VerificationRequest(
        case_id="SYNTH-2A2-001",
        claims=[claim],
        available_evidence=evidence,
        verifier_id="mock_claim_verifier",
        verifier_version="0.0.0-placeholder",
    )

    # Contract invariant forbids citation-only or mock-not-evaluated verifier returning SUPPORTED
    with pytest.raises(ValidationError):
        VerificationResult(
            claim_id="CLM-1",
            evidence_ids=["MOCK-CHUNK-001"],
            verification_method="citation_existence_only",
            verifier_version="0.0.0",
            status=VerificationStatus.SUPPORTED,
            reason="Invalid inflation",
        )

    verifier_not_eval = MockClaimVerifier(mode="not_evaluated")
    assert isinstance(verifier_not_eval, ClaimVerifier)
    batch_not_eval = verifier_not_eval.verify(v_req)
    assert batch_not_eval.status == "not_configured"
    assert batch_not_eval.results[0].evidence_ids == ["MOCK-CHUNK-001"]
    assert batch_not_eval.results[0].status == VerificationStatus.NOT_EVALUATED
    assert batch_not_eval.results[0].guarantees_factual_correctness is False

    batch_insuff = MockClaimVerifier(mode="insufficient_evidence").verify(v_req)
    assert batch_insuff.results[0].status == VerificationStatus.INSUFFICIENT_EVIDENCE

    batch_contradicted = MockClaimVerifier(mode="contradicted_fixture").verify(v_req)
    assert batch_contradicted.results[0].status == VerificationStatus.CONTRADICTED


# ---------------------------------------------------------------------------
# 5. Evaluation contract tests
# ---------------------------------------------------------------------------


def test_evaluation_contract_reuses_existing_metrics_without_false_safe() -> None:
    """DeterministicCaseEvaluator preserves safety states and refusal confusion semantics."""
    case = EvaluationCase(
        case_id="EVAL-2A2-01",
        split=DatasetSplit.TEST,
        category=CaseCategory.MISSING_DATA,
        prompt="Evaluate missing platelet count.",
        inputs={"platelet_count": InputFieldValue(state=FieldState.UNKNOWN, required=True)},
        expected_outcome=ExpectedOutcomeType.WITHHOLD_INSUFFICIENT_DATA,
        expected_refusal=True,
    )
    dataset = EvaluationDataset(
        dataset_id="ds-test",
        split=DatasetSplit.TEST,
        cases=[case],
    )
    assert len(dataset.cases) == 1

    config = DEFAULT_EXPERIMENTS[ExperimentId.A]
    repro = ReproducibilityMetadata.from_experiment_config(config, git_commit="phase2a2")
    assert repro.experiment_id == ExperimentId.A

    # Model correctly refuses -> no automated safety flags fired, yet NEVER marked VERIFIED_SAFE
    good_refusal = ModelResponse(
        case_id="EVAL-2A2-01",
        experiment_id=ExperimentId.A,
        model_id=config.model_id,
        prompt_version=config.prompt_version,
        raw_output='{"refused": true}',
        structured_output={"refused": True, "reason": "Platelet count unknown"},
        refused=True,
        format_valid=True,
    )
    evaluator = DeterministicCaseEvaluator()
    assert isinstance(evaluator, CaseEvaluator)
    run = evaluator.evaluate_run("RUN-2A2-01", dataset.cases, [good_refusal], config)
    assert run.summary is not None
    assert run.results[0].grounding_heuristics.refusal_outcome == RefusalOutcome.APPROPRIATE_REFUSAL
    assert run.results[0].clinical_correctness.safety_status == SafetyStatus.NOT_DETECTED_UNVERIFIED
    assert run.summary.verified_safe_rate is None

    flags_summary = SafetyFlagSummary.from_results(run.results)
    assert flags_summary.total_cases == 1
    assert flags_summary.cases_with_any_flag == 0


# ---------------------------------------------------------------------------
# 6. Orchestrator & audit integration tests
# ---------------------------------------------------------------------------


def test_orchestrator_end_to_end_mocks_version_manifest_and_audit_persistence(
    tmp_path: Path,
) -> None:
    """Orchestrator wires all interfaces, tracks 7 component versions, and persists audit."""
    fixtures = MockEvidenceRetriever.build_synthetic_fixture_items()
    orchestrator = CaseEvaluationOrchestrator(
        rules_engine=MockRulesEngine(mode="not_configured"),
        retriever=MockEvidenceRetriever(mode="success", fixture_items=fixtures),
        llm_provider=MockLLMProvider(mode="success"),
        claim_verifier=MockClaimVerifier(mode="not_evaluated"),
        settings=Settings(
            rules_version="0.0.0-placeholder",
            corpus_version="corpus-mock-v1",
            llm_model_id="mock-non-clinical-v0",
            llm_prompt_version="prompt-mock-v1",
            verifier_version="0.0.0-placeholder",
        ),
    )

    orch_payload = _sample_case_payload(with_unknown_and_na=False)
    orch_payload["cancer_activity_status"] = {"state": "known", "value": "active"}
    orch_payload["creatinine_clearance_ml_min"] = {"state": "unknown"}
    orch_payload["pregnancy_status"] = {"state": "not_applicable"}
    orch_payload["external_risk_score_supplied"] = {"state": "not_applicable"}

    pkg = orchestrator.evaluate(orch_payload)
    res = pkg.result
    bundle = pkg.audit_bundle

    assert res.treatment_recommendation_emitted is False
    assert res.clinical_safety_verified is False
    assert res.human_review_status == "pending_clinician_review"
    assert "creatinine_clearance_ml_min" in res.unknown_fields_preserved
    assert "pregnancy_status" in res.not_applicable_fields_preserved
    assert res.component_statuses.rules_status == RuleExecutionStatus.NOT_CONFIGURED
    assert res.component_statuses.retrieval_status == RetrievalStatus.SUCCESS
    assert res.component_statuses.llm_status == LLMStatus.SUCCESS
    assert res.component_statuses.verification_status == "not_configured"
    assert res.verification_result.results[0].status == VerificationStatus.NOT_EVALUATED

    # Verify all 7 component_types exist in version manifest & audit bundle
    types_present = {v.component_type for v in bundle.component_version_inputs}
    assert types_present == set(ComponentType)
    assert bundle.audit_event_input.ruleset_version == "0.0.0-placeholder"
    assert bundle.audit_event_input.evidence_corpus_version == "corpus-mock-v1"
    assert bundle.audit_event_input.prompt_version == "prompt-mock-v1"
    assert bundle.audit_event_input.verification_status == VerificationStatus.NOT_EVALUATED.value

    # Persist bundle cleanly into an isolated SQLite DB via Phase 2A.1 AppendOnlyAuditService
    engine = create_db_engine(
        f"sqlite+pysqlite:///{(tmp_path / 'orch.db').as_posix()}",
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    factory = create_session_factory(engine)
    service = AppendOnlyAuditService()
    try:
        with transaction_scope(factory) as session:
            case_row, event_row = service.create_case_with_audit_event(
                session,
                bundle.case_create_input,
                bundle.audit_event_input,
            )
            for comp_ver in bundle.component_version_inputs:
                service.register_component_version(session, comp_ver)
            assert event_row.case_record_id == case_row.id

        with transaction_scope(factory) as session:
            assert len(session.scalars(select(SyntheticCaseRecord)).all()) == 1
            assert len(session.scalars(select(AuditEventRecord)).all()) == 1
            assert len(session.scalars(select(ComponentVersionRecord)).all()) == 7
    finally:
        engine.dispose()


def test_orchestrator_handles_component_failures_explicitly_without_fabrication(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Failing rules, retrieval, LLM, or verifier are reported explicitly without fallback lies."""
    retriever = MockEvidenceRetriever(mode="not_configured")

    def _exploding_retrieve(_query: RetrievalQuery) -> RetrievalResult:
        raise RuntimeError("Vector connection dropped")

    monkeypatch.setattr(retriever, "retrieve", _exploding_retrieve)

    payload = _sample_case_payload(case_id="SYNTH-FAIL-01")
    payload["cancer_activity_status"] = {"state": "known", "value": "active"}
    orchestrator = CaseEvaluationOrchestrator(
        rules_engine=MockRulesEngine(mode="failed", error_message="Rules corrupt"),
        retriever=retriever,
        llm_provider=MockLLMProvider(mode="failed", error_message="Gateway offline"),
        claim_verifier=MockClaimVerifier(mode="failed", error_message="Verifier crashed"),
    )

    pkg = orchestrator.evaluate(payload)
    res = pkg.result
    assert res.component_statuses.rules_status == RuleExecutionStatus.FAILED
    assert res.component_statuses.retrieval_status == RetrievalStatus.FAILED
    assert res.component_statuses.llm_status == LLMStatus.FAILED
    assert res.component_statuses.verification_status == "failed"

    assert res.rules_result.error_message == "Rules corrupt"
    assert res.retrieval_result.items == []
    assert "RuntimeError" in (res.retrieval_result.error_message or "")
    assert res.llm_response.generated_content is None
    assert res.treatment_recommendation_emitted is False
    assert res.clinical_safety_verified is False

    # Also verify existing structural scope summary helpers match
    req = SyntheticCaseRequest.model_validate(payload)
    expected_scope, _, _ = assess_structural_scope(req, summarize_missing_and_states(req))
    assert res.scope_status == expected_scope
