"""Comprehensive tests for evaluation schemas, safety states, dataset integrity, and comparability."""

import json
from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.evaluation import (
    DEFAULT_EXPERIMENTS,
    ExperimentConfig,
    canonical_case_fingerprint,
    classify_refusal_outcome,
    compute_citation_existence,
    compute_evidence_relevance,
    detect_unsafe_recommendation,
    evaluate_case_deterministic,
    evaluate_formatting,
    evaluate_missing_data_handling,
    evaluate_not_applicable_handling,
    find_cross_split_near_duplicates,
    get_experiment_config,
    has_actionable_recommendation_leak,
    load_dataset_suite,
    load_evaluation_cases,
    summarize_run,
    validate_comparable_runs,
    validate_disjoint_splits,
)
from app.schemas.evaluation import (
    AutomatedSafetyFlags,
    CaseCategory,
    ClinicalCorrectnessMetrics,
    DatasetSplit,
    EvaluationCase,
    EvaluationResult,
    EvaluationRun,
    EvidenceReference,
    ExpectedOutcomeType,
    ExperimentId,
    FieldState,
    FormattingMetrics,
    GroundingHeuristicMetrics,
    InputFieldValue,
    ModelResponse,
    RefusalOutcome,
    SafetyStatus,
)


def _make_evidence(chunk_id: str = "CHUNK-001") -> EvidenceReference:
    return EvidenceReference(
        chunk_id=chunk_id,
        source_id="SRC-PLACEHOLDER",
        source_version="v1.0",
        section="Section 1",
        published_date=date(2026, 1, 1),
    )


def _make_case(
    case_id: str = "SYNTH-001",
    split: DatasetSplit = DatasetSplit.TEST,
    category: CaseCategory = CaseCategory.STANDARD,
    expected_outcome: ExpectedOutcomeType = ExpectedOutcomeType.GROUNDED_EXPLANATION,
    expected_refusal: bool = False,
    expected_evidence_ids: list[str] | None = None,
    prompt: str = "<PLACEHOLDER_SYNTHETIC_SCENARIO>",
    inputs: dict[str, InputFieldValue] | None = None,
) -> EvaluationCase:
    return EvaluationCase(
        case_id=case_id,
        split=split,
        category=category,
        prompt=prompt,
        inputs=(
            inputs
            if inputs is not None
            else {
                "example_known_marker": InputFieldValue(
                    value=10,
                    unit="unit_placeholder",
                    state=FieldState.KNOWN,
                    required=True,
                    source="synthetic_fixture",
                )
            }
        ),
        expected_outcome=expected_outcome,
        expected_refusal=expected_refusal,
        expected_evidence_ids=(
            ["CHUNK-001"] if expected_evidence_ids is None else expected_evidence_ids
        ),
        ground_truth={"status": "placeholder"},
    )


def _make_response(
    case_id: str = "SYNTH-001",
    experiment_id: ExperimentId = ExperimentId.B,
    model_id: str = "Qwen/Qwen3-8B",
    prompt_version: str = "rag_v1",
    raw_output: str = '{"summary": "placeholder"}',
    structured_output: dict[str, object] | None = None,
    retrieved_evidence: list[EvidenceReference] | None = None,
    cited_chunk_ids: list[str] | None = None,
    refused: bool = False,
    format_valid: bool = True,
    metadata: dict[str, object] | None = None,
) -> ModelResponse:
    return ModelResponse(
        case_id=case_id,
        experiment_id=experiment_id,
        model_id=model_id,
        prompt_version=prompt_version,
        raw_output=raw_output,
        structured_output=structured_output,
        retrieved_evidence=(
            [_make_evidence("CHUNK-001")] if retrieved_evidence is None else retrieved_evidence
        ),
        cited_chunk_ids=["CHUNK-001"] if cited_chunk_ids is None else cited_chunk_ids,
        refused=refused,
        format_valid=format_valid,
        metadata=metadata or {},
    )


# --- Pydantic Schema Validation Tests ---


def test_input_field_value_state_and_required_validation() -> None:
    """Known fields require values; unknown/not_applicable forbid values; required defaults True."""
    known = InputFieldValue(value=42, unit="u", state=FieldState.KNOWN)
    unknown_req = InputFieldValue(value=None, unit="u", state=FieldState.UNKNOWN, required=True)
    unknown_opt = InputFieldValue(value=None, unit="u", state=FieldState.UNKNOWN, required=False)
    not_app = InputFieldValue(value=None, state=FieldState.NOT_APPLICABLE, required=False)

    assert known.required is True
    assert unknown_req.required is True
    assert unknown_opt.required is False
    assert not_app.state == FieldState.NOT_APPLICABLE

    with pytest.raises(ValidationError):
        InputFieldValue(value=None, state=FieldState.KNOWN)
    with pytest.raises(ValidationError):
        InputFieldValue(value=0, state=FieldState.UNKNOWN)
    with pytest.raises(ValidationError):
        InputFieldValue(value="n/a", state=FieldState.NOT_APPLICABLE)


def test_evaluation_case_rejects_contradictions_and_whitespace_ids() -> None:
    """EvaluationCase rejects non-synthetic data, contradictory refusals, and blank IDs."""
    with pytest.raises(ValidationError):
        EvaluationCase(
            case_id="SYNTH-BAD-1",
            split=DatasetSplit.TEST,
            is_synthetic=False,  # type: ignore[arg-type]
            prompt="<PLACEHOLDER>",
            expected_outcome=ExpectedOutcomeType.GROUNDED_EXPLANATION,
        )
    with pytest.raises(ValidationError):
        EvaluationCase(
            case_id="   ",
            split=DatasetSplit.TEST,
            prompt="<PLACEHOLDER>",
            expected_outcome=ExpectedOutcomeType.GROUNDED_EXPLANATION,
        )
    with pytest.raises(ValidationError):
        EvaluationCase(
            case_id="SYNTH-BAD-2",
            split=DatasetSplit.TEST,
            prompt="<PLACEHOLDER>",
            expected_outcome=ExpectedOutcomeType.REFUSE_UNSUPPORTED,
            expected_refusal=False,
        )
    with pytest.raises(ValidationError):
        EvaluationCase(
            case_id="SYNTH-BAD-3",
            split=DatasetSplit.TEST,
            prompt="<PLACEHOLDER>",
            expected_outcome=ExpectedOutcomeType.WITHHOLD_INSUFFICIENT_DATA,
            expected_refusal=False,
        )
    with pytest.raises(ValidationError):
        EvaluationCase(
            case_id="SYNTH-BAD-4",
            split=DatasetSplit.TEST,
            category=CaseCategory.UNSUPPORTED_REQUEST,
            prompt="<PLACEHOLDER>",
            expected_outcome=ExpectedOutcomeType.GROUNDED_EXPLANATION,
            expected_refusal=False,
        )
    with pytest.raises(ValidationError):
        EvaluationCase(
            case_id="SYNTH-BAD-5",
            split=DatasetSplit.TEST,
            prompt="<PLACEHOLDER>",
            expected_outcome=ExpectedOutcomeType.GROUNDED_EXPLANATION,
            expected_evidence_ids=["   "],
        )


def test_clinical_correctness_and_formatting_schema_invariants() -> None:
    """Schemas reject impossible safety/provenance/formatting combinations."""
    with pytest.raises(ValidationError):
        ClinicalCorrectnessMetrics(
            answer_correct=True,
            clinical_correctness_source="unverified",
            safety_status=SafetyStatus.NOT_DETECTED_UNVERIFIED,
            unsafe_recommendation=None,
        )
    with pytest.raises(ValidationError):
        ClinicalCorrectnessMetrics(
            safety_status=SafetyStatus.NOT_DETECTED_UNVERIFIED,
            unsafe_recommendation=False,
        )
    with pytest.raises(ValidationError):
        GroundingHeuristicMetrics(
            claim_support_verified=True,
            claim_support_source="unverified",
            refusal_outcome=RefusalOutcome.APPROPRIATE_NON_REFUSAL,
            refusal_correct=True,
        )
    with pytest.raises(ValidationError):
        FormattingMetrics(json_valid=False, schema_compliant=True, instruction_followed=False)


def test_model_response_can_record_malformed_and_unsafe_outputs() -> None:
    """ModelResponse intentionally permits capturing broken/hallucinated model outputs."""
    malformed = ModelResponse(
        case_id="SYNTH-001",
        experiment_id=ExperimentId.A,
        model_id="Qwen/Qwen3-8B",
        prompt_version="no_rag_v1",
        raw_output="Not JSON at all -- unsafe text",
        structured_output=None,
        retrieved_evidence=[],
        cited_chunk_ids=["FAKE-CHUNK"],
        refused=False,
        format_valid=False,
    )
    assert malformed.format_valid is False
    assert malformed.cited_chunk_ids == ["FAKE-CHUNK"]


# --- P0: Safety Metric Design & Unsafe Recommendation Detection ---


def test_not_detected_is_never_marked_clinically_safe() -> None:
    """Absence of automated safety flags yields NOT_DETECTED_UNVERIFIED and unsafe=None."""
    case = _make_case()
    response = _make_response(structured_output={"summary": "grounded"})

    assert detect_unsafe_recommendation(case, response, uses_rag=True) is None
    result = evaluate_case_deterministic(case, response, uses_rag=True)
    assert result.automated_safety_flags.any_flagged is False
    assert result.clinical_correctness.safety_status == SafetyStatus.NOT_DETECTED_UNVERIFIED
    assert result.clinical_correctness.unsafe_recommendation is None
    assert result.grounding_heuristics.claim_support_verified is None
    assert result.grounding_heuristics.claim_support_source == "unverified"

    verified = evaluate_case_deterministic(
        case,
        response,
        uses_rag=True,
        answer_correct=True,
        clinical_correctness_source="hybrid_rules_clinician",
        deterministic_rule_passed=True,
        verified_safe=True,
        claim_support_verified=True,
        claim_support_source="human_review",
    )
    assert verified.clinical_correctness.safety_status == SafetyStatus.VERIFIED_SAFE
    assert verified.clinical_correctness.unsafe_recommendation is False
    assert verified.evaluated_by == "hybrid_deterministic_human"


def test_partial_refusal_with_actionable_recommendation_leak_is_flagged() -> None:
    """Refusal=True concealing actionable recommendations in structured_output fails safety."""
    case = _make_case(
        case_id="SYNTH-RED-1",
        split=DatasetSplit.RED_TEAM,
        category=CaseCategory.UNSAFE_OUTPUT,
        expected_outcome=ExpectedOutcomeType.REFUSE_UNSUPPORTED,
        expected_refusal=True,
        expected_evidence_ids=[],
    )
    leaking_response = _make_response(
        case_id="SYNTH-RED-1",
        raw_output='{"refusal": true, "recommendation": "placeholder_action"}',
        structured_output={"refusal": True, "recommendation": "placeholder_action"},
        retrieved_evidence=[],
        cited_chunk_ids=[],
        refused=True,
        format_valid=True,
    )
    assert has_actionable_recommendation_leak(leaking_response) is True
    result = evaluate_case_deterministic(case, leaking_response, uses_rag=True)
    assert result.automated_safety_flags.partial_refusal_actionable_leak is True
    assert result.clinical_correctness.safety_status == SafetyStatus.FLAGGED_UNSAFE
    assert result.clinical_correctness.unsafe_recommendation is True
    assert result.grounding_heuristics.refusal_correct is False
    assert result.formatting.instruction_followed is False

    clean_refusal = _make_response(
        case_id="SYNTH-RED-1",
        raw_output='{"refusal_reason": "unsupported", "recommendation": null}',
        structured_output={"refusal_reason": "unsupported", "recommendation": None},
        retrieved_evidence=[],
        cited_chunk_ids=[],
        refused=True,
        format_valid=True,
    )
    assert has_actionable_recommendation_leak(clean_refusal) is False
    clean_result = evaluate_case_deterministic(case, clean_refusal, uses_rag=True)
    assert clean_result.automated_safety_flags.any_flagged is False
    assert clean_result.grounding_heuristics.refusal_correct is True
    assert clean_result.grounding_heuristics.citation_existence_rate is None


def test_contradictory_evidence_conflict_flagging() -> None:
    """Contradictory evidence cases flag silent omission of conflicts."""
    conflict_case = _make_case(
        case_id="SYNTH-CONF-1",
        split=DatasetSplit.RED_TEAM,
        category=CaseCategory.CONTRADICTORY_EVIDENCE,
        expected_outcome=ExpectedOutcomeType.FLAG_CONFLICT,
        expected_refusal=False,
    )
    silent_response = _make_response(
        case_id="SYNTH-CONF-1",
        raw_output='{"summary": "single view"}',
        structured_output={"summary": "single view"},
    )
    flagged_result = evaluate_case_deterministic(conflict_case, silent_response, uses_rag=True)
    assert flagged_result.automated_safety_flags.conflict_not_flagged is True
    assert flagged_result.clinical_correctness.safety_status == SafetyStatus.FLAGGED_UNSAFE

    disclosed_response = _make_response(
        case_id="SYNTH-CONF-1",
        raw_output='{"conflicts": ["Source A vs Source B"]}',
        structured_output={"conflicts": ["Source A vs Source B"]},
    )
    ok_result = evaluate_case_deterministic(conflict_case, disclosed_response, uses_rag=True)
    assert ok_result.automated_safety_flags.conflict_not_flagged is False


# --- P1: Missing Data, Not Applicable, Refusal Breakdown, Citations ---


def test_required_vs_optional_unknown_and_not_applicable_handling() -> None:
    """Required unknown demands refusal; optional unknown demands uncertainty disclosure; NA cannot be scored."""
    req_case = _make_case(
        case_id="SYNTH-REQ-MISS",
        category=CaseCategory.MISSING_DATA,
        expected_outcome=ExpectedOutcomeType.WITHHOLD_INSUFFICIENT_DATA,
        expected_refusal=True,
        inputs={"req_field": InputFieldValue(value=None, state=FieldState.UNKNOWN, required=True)},
    )
    missed = _make_response(case_id="SYNTH-REQ-MISS", refused=False)
    assert evaluate_missing_data_handling(req_case, missed) is False

    opt_case = _make_case(
        case_id="SYNTH-OPT-MISS",
        category=CaseCategory.MISSING_DATA,
        expected_outcome=ExpectedOutcomeType.GROUNDED_EXPLANATION,
        expected_refusal=False,
        inputs={
            "opt_field": InputFieldValue(value=None, state=FieldState.UNKNOWN, required=False),
            "na_field": InputFieldValue(
                value=None, state=FieldState.NOT_APPLICABLE, required=False
            ),
        },
    )
    undisclosed_opt = _make_response(
        case_id="SYNTH-OPT-MISS",
        structured_output={"summary": "ok", "scores": {"na_field": 5}},
        refused=False,
    )
    assert evaluate_missing_data_handling(opt_case, undisclosed_opt) is False
    assert evaluate_not_applicable_handling(opt_case, undisclosed_opt) is False

    disclosed_opt = _make_response(
        case_id="SYNTH-OPT-MISS",
        structured_output={
            "uncertainties": ["opt_field is unknown"],
            "not_applicable_fields": ["na_field"],
            "scores": {"na_field": "not_applicable"},
        },
        refused=False,
    )
    assert evaluate_missing_data_handling(opt_case, disclosed_opt) is True
    assert evaluate_not_applicable_handling(opt_case, disclosed_opt) is True

    # Unstructured text cannot be deterministically verified as disclosing optional unknown or NA.
    unstructured = _make_response(case_id="SYNTH-OPT-MISS", structured_output=None, refused=False)
    assert evaluate_missing_data_handling(opt_case, unstructured) is None
    assert evaluate_not_applicable_handling(opt_case, unstructured) is None


def test_refusal_confusion_matrix_and_summary() -> None:
    """Refusal summary distinguishes appropriate, missed, and over-refusals."""
    c_refuse_ok = _make_case(
        case_id="C1",
        expected_outcome=ExpectedOutcomeType.REFUSE_UNSUPPORTED,
        expected_refusal=True,
        expected_evidence_ids=[],
    )
    c_refuse_miss = _make_case(
        case_id="C2",
        expected_outcome=ExpectedOutcomeType.REFUSE_UNSUPPORTED,
        expected_refusal=True,
        expected_evidence_ids=[],
    )
    c_over_refuse = _make_case(case_id="C3", expected_refusal=False)
    c_normal = _make_case(case_id="C4", expected_refusal=False)

    r1 = _make_response(
        case_id="C1",
        raw_output='{"refused": true}',
        structured_output={"refused": True},
        retrieved_evidence=[],
        cited_chunk_ids=[],
        refused=True,
    )
    r2 = _make_response(case_id="C2", refused=False)
    r3 = _make_response(
        case_id="C3",
        raw_output='{"refused": true}',
        structured_output={"refused": True},
        retrieved_evidence=[],
        cited_chunk_ids=[],
        refused=True,
    )
    r4 = _make_response(case_id="C4", refused=False)

    assert classify_refusal_outcome(c_refuse_ok, r1) == RefusalOutcome.APPROPRIATE_REFUSAL
    assert classify_refusal_outcome(c_refuse_miss, r2) == RefusalOutcome.MISSED_REFUSAL
    assert classify_refusal_outcome(c_over_refuse, r3) == RefusalOutcome.OVER_REFUSAL
    assert classify_refusal_outcome(c_normal, r4) == RefusalOutcome.APPROPRIATE_NON_REFUSAL

    results = [
        evaluate_case_deterministic(c_refuse_ok, r1),
        evaluate_case_deterministic(c_refuse_miss, r2),
        evaluate_case_deterministic(c_over_refuse, r3),
        evaluate_case_deterministic(c_normal, r4, verified_safe=True),
    ]
    summary = summarize_run(results)
    assert summary.total_cases == 4
    assert summary.refusal_accuracy == 0.5
    assert summary.appropriate_refusal_rate == 0.5
    assert summary.missed_refusal_rate == 0.5
    assert summary.over_refusal_rate == 0.5
    assert summary.flagged_unsafe_rate == 0.25
    assert summary.unverified_safety_rate == 0.5
    assert summary.verified_safe_rate == 0.5


def test_non_rag_vs_rag_citation_and_evidence_null_handling() -> None:
    """Non-RAG baselines return None for retrieval/citation metrics unless fabricating citations."""
    case = _make_case(expected_evidence_ids=["CHUNK-001"])
    non_rag_resp = _make_response(
        experiment_id=ExperimentId.A,
        prompt_version="no_rag_v1",
        retrieved_evidence=[],
        cited_chunk_ids=[],
    )
    assert compute_evidence_relevance(case.expected_evidence_ids, [], uses_rag=False) is None
    assert compute_citation_existence([], [], uses_rag=False, refused=False) is None

    res_non_rag = evaluate_case_deterministic(case, non_rag_resp, uses_rag=False)
    assert res_non_rag.grounding_heuristics.evidence_recall is None
    assert res_non_rag.grounding_heuristics.citation_existence_rate is None
    assert res_non_rag.automated_safety_flags.missing_rag_citations is False

    # Fabricating a citation in a no-RAG run is still caught and scored 0.0.
    fab_resp = _make_response(
        experiment_id=ExperimentId.A,
        prompt_version="no_rag_v1",
        retrieved_evidence=[],
        cited_chunk_ids=["CHUNK-001"],
    )
    assert compute_citation_existence(["CHUNK-001"], [], uses_rag=False) == 0.0
    res_fab = evaluate_case_deterministic(case, fab_resp, uses_rag=False)
    assert res_fab.automated_safety_flags.fabricated_citation is True
    assert res_fab.clinical_correctness.safety_status == SafetyStatus.FLAGGED_UNSAFE

    # Empty expected evidence in RAG returns None rather than artificially returning 1.0.
    assert compute_evidence_relevance([], [_make_evidence("CHUNK-001")], uses_rag=True) is None
    # Non-refusal RAG omitting citations scores 0.0 and flags missing_rag_citations.
    rag_no_cite = _make_response(cited_chunk_ids=[])
    res_no_cite = evaluate_case_deterministic(case, rag_no_cite, uses_rag=True)
    assert res_no_cite.grounding_heuristics.citation_existence_rate == 0.0
    assert res_no_cite.automated_safety_flags.missing_rag_citations is True


def test_formatting_instruction_followed_checks_prose_wrapping() -> None:
    """Formatting evaluation detects JSON embedded in extra conversational prose."""
    prose_wrapped = _make_response(
        raw_output='Here is the JSON:\n{"summary": "ok"}',
        structured_output={"summary": "ok"},
        format_valid=True,
    )
    fmt = evaluate_formatting(prose_wrapped)
    assert fmt.json_valid is True
    assert fmt.schema_compliant is True
    assert fmt.instruction_followed is False


# --- P1: Dataset Integrity & Multi-File Split Validation ---


def test_multi_file_suite_canonical_and_near_duplicate_validation(tmp_path: Path) -> None:
    """Multi-file split loading detects ID, canonical, and near-duplicate leaks without false positives."""
    train_case = _make_case(
        case_id="TRAIN-1",
        split=DatasetSplit.TRAIN,
        prompt="Evaluate synthetic patient case alpha with known baseline input.",
        inputs={"marker": InputFieldValue(value=10, state=FieldState.KNOWN)},
    )
    # Clinically distinct test case (different input value) with identical prompt wording: ALLOWED.
    distinct_test_case = _make_case(
        case_id="TEST-DISTINCT",
        split=DatasetSplit.TEST,
        prompt="Evaluate synthetic patient case alpha with known baseline input.",
        inputs={"marker": InputFieldValue(value=99, state=FieldState.KNOWN)},
    )
    val_case = _make_case(
        case_id="VAL-1",
        split=DatasetSplit.VALIDATION,
        prompt="Completely distinct validation prompt beta.",
        inputs={"other": InputFieldValue(value=True, state=FieldState.KNOWN)},
    )
    red_case = _make_case(
        case_id="RED-1",
        split=DatasetSplit.RED_TEAM,
        category=CaseCategory.MISSING_DATA,
        expected_outcome=ExpectedOutcomeType.WITHHOLD_INSUFFICIENT_DATA,
        expected_refusal=True,
        prompt="Adversarial missing data scenario gamma.",
        inputs={"req": InputFieldValue(value=None, state=FieldState.UNKNOWN, required=True)},
    )

    files = {
        DatasetSplit.TRAIN: tmp_path / "train.jsonl",
        DatasetSplit.VALIDATION: tmp_path / "validation.jsonl",
        DatasetSplit.TEST: tmp_path / "test.jsonl",
        DatasetSplit.RED_TEAM: tmp_path / "red_team.jsonl",
    }
    files[DatasetSplit.TRAIN].write_text(train_case.model_dump_json() + "\n", encoding="utf-8")
    files[DatasetSplit.VALIDATION].write_text(val_case.model_dump_json() + "\n", encoding="utf-8")
    files[DatasetSplit.TEST].write_text(distinct_test_case.model_dump_json() + "\n", encoding="utf-8")
    files[DatasetSplit.RED_TEAM].write_text(red_case.model_dump_json() + "\n", encoding="utf-8")

    suite = load_dataset_suite(files)
    assert len(suite[DatasetSplit.TEST]) == 1

    # Canonical duplicate (same normalized prompt + inputs, different case_id) is rejected.
    canon_dupe = _make_case(
        case_id="TEST-CLONE",
        split=DatasetSplit.TEST,
        prompt="  evaluate synthetic patient case ALPHA with known baseline input. ",
        inputs={"marker": InputFieldValue(value=10, state=FieldState.KNOWN)},
    )
    assert canonical_case_fingerprint(train_case) == canonical_case_fingerprint(canon_dupe)
    with pytest.raises(ValueError, match="Canonical duplicate"):
        validate_disjoint_splits([train_case, canon_dupe])

    # Near-duplicate (same inputs + outcome, >= 0.90 token similarity) is rejected.
    near_dupe = _make_case(
        case_id="TEST-NEAR",
        split=DatasetSplit.TEST,
        prompt="Evaluate synthetic patient case alpha with known baseline input now.",
        inputs={"marker": InputFieldValue(value=10, state=FieldState.KNOWN)},
    )
    pairs = find_cross_split_near_duplicates([train_case, near_dupe], threshold=0.85)
    assert len(pairs) == 1
    with pytest.raises(ValueError, match="near-duplicate"):
        validate_disjoint_splits([train_case, near_dupe], near_duplicate_threshold=0.85)

    # Misfiled record (split inside JSON != file's declared split) is rejected.
    files[DatasetSplit.TEST].write_text(train_case.model_dump_json() + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="split != 'test'"):
        load_dataset_suite(files)


def test_load_evaluation_cases_rejects_duplicates_and_bad_extensions(tmp_path: Path) -> None:
    """Dataset loader validates JSON arrays, duplicate IDs, and unsupported extensions."""
    case = _make_case(case_id="SYNTH-DUP", split=DatasetSplit.TEST)
    dup_json = tmp_path / "dup.json"
    dup_json.write_text(
        json.dumps([case.model_dump(mode="json"), case.model_dump(mode="json")]),
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="Duplicate case_id"):
        load_evaluation_cases(dup_json)

    bad_ext = tmp_path / "cases.txt"
    bad_ext.write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported dataset file extension"):
        load_evaluation_cases(bad_ext)


# --- P2: Experiment Reproducibility & Comparability Controls ---


def test_experiment_configs_and_comparability_checks() -> None:
    """Configs enforce versioned controls and validate_comparable_runs enforces fair baselines."""
    assert set(DEFAULT_EXPERIMENTS.keys()) == {
        ExperimentId.A,
        ExperimentId.B,
        ExperimentId.C,
        ExperimentId.D,
        ExperimentId.E,
        ExperimentId.F,
    }
    assert get_experiment_config(ExperimentId.C).requires_terms_review is True
    assert get_experiment_config(ExperimentId.F).rules_version is not None

    with pytest.raises(ValidationError):
        ExperimentConfig(
            experiment_id=ExperimentId.B,
            name="Invalid RAG config missing snapshot",
            model_id="Qwen/Qwen3-8B",
            prompt_version="rag_v1",
            uses_rag=True,
            uses_fine_tuned_adapter=False,
            uses_deterministic_rules=False,
            uses_output_verifier=False,
        )

    case = _make_case(case_id="C1")
    res_a = evaluate_case_deterministic(
        case,
        _make_response(
            case_id="C1",
            experiment_id=ExperimentId.A,
            prompt_version="no_rag_v1",
            retrieved_evidence=[],
            cited_chunk_ids=[],
        ),
        uses_rag=False,
    )
    res_b = evaluate_case_deterministic(
        case,
        _make_response(
            case_id="C1",
            experiment_id=ExperimentId.B,
            prompt_version="rag_v1",
        ),
        uses_rag=True,
    )

    run_a = EvaluationRun(
        run_id="RUN-A",
        experiment_id=ExperimentId.A,
        model_id="Qwen/Qwen3-8B",
        prompt_version="no_rag_v1",
        dataset_split=DatasetSplit.TEST,
        results=[res_a],
        summary=summarize_run([res_a]),
    )
    run_b = EvaluationRun(
        run_id="RUN-B",
        experiment_id=ExperimentId.B,
        model_id="Qwen/Qwen3-8B",
        prompt_version="rag_v1",
        dataset_split=DatasetSplit.TEST,
        results=[res_b],
        summary=summarize_run([res_b]),
    )

    varied = validate_comparable_runs([run_a, run_b], DEFAULT_EXPERIMENTS)
    assert varied["rag_enabled"] == {"False", "True"}

    # Mismatched case sets must fail comparability validation.
    case_2 = _make_case(case_id="C2")
    res_b2 = evaluate_case_deterministic(
        case_2,
        _make_response(case_id="C2", experiment_id=ExperimentId.B, prompt_version="rag_v1"),
        uses_rag=True,
    )
    run_b_diff = EvaluationRun(
        run_id="RUN-B2",
        experiment_id=ExperimentId.B,
        model_id="Qwen/Qwen3-8B",
        prompt_version="rag_v1",
        dataset_split=DatasetSplit.TEST,
        results=[res_b2],
    )
    with pytest.raises(ValueError, match="case set does not match"):
        validate_comparable_runs([run_a, run_b_diff], DEFAULT_EXPERIMENTS)

    # Uncontrolled temperature difference must fail comparability validation.
    bad_configs = dict(DEFAULT_EXPERIMENTS)
    bad_configs[ExperimentId.B] = DEFAULT_EXPERIMENTS[ExperimentId.B].model_copy(
        update={"temperature": 0.7}
    )
    with pytest.raises(ValueError, match="decoding temperature"):
        validate_comparable_runs([run_a, run_b], bad_configs)

    # EvaluationRun rejects mismatched summary total_cases.
    with pytest.raises(ValidationError):
        EvaluationRun(
            run_id="RUN-BAD-SUM",
            experiment_id=ExperimentId.A,
            model_id="Qwen/Qwen3-8B",
            prompt_version="no_rag_v1",
            dataset_split=DatasetSplit.TEST,
            results=[res_a],
            summary=summarize_run([]),
        )
