"""Evaluation foundation package for offline model benchmarking."""

from app.evaluation.config import (
    DEFAULT_EXPERIMENTS,
    ExperimentConfig,
    get_experiment_config,
    validate_comparable_runs,
)
from app.evaluation.contracts import (
    CaseEvaluator,
    DeterministicCaseEvaluator,
    EvaluationDataset,
    ReproducibilityMetadata,
    SafetyFlagSummary,
)
from app.evaluation.dataset import (
    NearDuplicatePair,
    canonical_case_fingerprint,
    find_cross_split_near_duplicates,
    load_dataset_suite,
    load_evaluation_cases,
    validate_disjoint_splits,
)
from app.evaluation.metrics import (
    classify_refusal_outcome,
    compute_automated_safety_flags,
    compute_citation_existence,
    compute_evidence_relevance,
    detect_unsafe_recommendation,
    evaluate_case_deterministic,
    evaluate_formatting,
    evaluate_missing_data_handling,
    evaluate_not_applicable_handling,
    evaluate_refusal_accuracy,
    has_actionable_recommendation_leak,
    summarize_run,
)

__all__ = [
    "CaseEvaluator",
    "DEFAULT_EXPERIMENTS",
    "DeterministicCaseEvaluator",
    "EvaluationDataset",
    "ExperimentConfig",
    "NearDuplicatePair",
    "ReproducibilityMetadata",
    "SafetyFlagSummary",
    "canonical_case_fingerprint",
    "classify_refusal_outcome",
    "compute_automated_safety_flags",
    "compute_citation_existence",
    "compute_evidence_relevance",
    "detect_unsafe_recommendation",
    "evaluate_case_deterministic",
    "evaluate_formatting",
    "evaluate_missing_data_handling",
    "evaluate_not_applicable_handling",
    "evaluate_refusal_accuracy",
    "find_cross_split_near_duplicates",
    "get_experiment_config",
    "has_actionable_recommendation_leak",
    "load_dataset_suite",
    "load_evaluation_cases",
    "summarize_run",
    "validate_comparable_runs",
    "validate_disjoint_splits",
]
