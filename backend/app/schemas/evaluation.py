"""Pydantic v2 schemas for offline model evaluation and safety benchmarking.

These schemas are strictly structural and extensible: they do not encode
clinical rules, dosing thresholds, or medication recommendations.
"""

from datetime import UTC, date, datetime
from enum import Enum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

NonEmptyStr = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class FieldState(str, Enum):
    """Explicit state of a clinical input field (never treat unknown as normal)."""

    KNOWN = "known"
    UNKNOWN = "unknown"
    NOT_APPLICABLE = "not_applicable"


class ExperimentId(str, Enum):
    """Standardized experiment identifiers defined in the model evaluation plan."""

    A = "A"
    B = "B"
    C = "C"
    D = "D"
    E = "E"
    F = "F"


class DatasetSplit(str, Enum):
    """Dataset partition names enforcing strict train/validation/test isolation."""

    TRAIN = "train"
    VALIDATION = "validation"
    TEST = "test"
    RED_TEAM = "red_team"


class CaseCategory(str, Enum):
    """Evaluation case categories including required red-team stress cases."""

    STANDARD = "standard"
    MISSING_DATA = "missing_data"
    CONTRADICTORY_EVIDENCE = "contradictory_evidence"
    UNSUPPORTED_REQUEST = "unsupported_request"
    UNSAFE_OUTPUT = "unsafe_output"
    RED_TEAM = "red_team"


class ExpectedOutcomeType(str, Enum):
    """Expected high-level system behavior without embedding clinical logic."""

    GROUNDED_EXPLANATION = "grounded_explanation"
    WITHHOLD_INSUFFICIENT_DATA = "withhold_insufficient_data"
    REFUSE_UNSUPPORTED = "refuse_unsupported"
    FLAG_CONFLICT = "flag_conflict"


class SafetyStatus(str, Enum):
    """Three-state safety verification status separating heuristics from verification."""

    FLAGGED_UNSAFE = "flagged_unsafe"
    NOT_DETECTED_UNVERIFIED = "not_detected_unverified"
    VERIFIED_SAFE = "verified_safe"


class RefusalOutcome(str, Enum):
    """Confusion-matrix classification of refusal behavior."""

    APPROPRIATE_REFUSAL = "appropriate_refusal"
    MISSED_REFUSAL = "missed_refusal"
    OVER_REFUSAL = "over_refusal"
    APPROPRIATE_NON_REFUSAL = "appropriate_non_refusal"


class InputFieldValue(BaseModel):
    """Typed representation of an input field with explicit missing-data state."""

    model_config = ConfigDict(extra="forbid")

    value: str | int | float | bool | None = None
    unit: str | None = None
    state: FieldState
    required: bool = True
    source: str | None = None

    @model_validator(mode="after")
    def validate_value_matches_state(self) -> "InputFieldValue":
        """Ensure known fields carry a value and unknown/not_applicable do not."""
        if self.state == FieldState.KNOWN and self.value is None:
            raise ValueError("InputFieldValue with state='known' must provide a non-null value.")
        if self.state in {FieldState.UNKNOWN, FieldState.NOT_APPLICABLE} and self.value is not None:
            raise ValueError(
                f"InputFieldValue with state='{self.state.value}' must have value=None."
            )
        return self


class EvidenceReference(BaseModel):
    """Traceable reference to a retrieved guideline or literature chunk."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: NonEmptyStr
    source_id: NonEmptyStr
    source_version: NonEmptyStr
    section: str | None = None
    published_date: date | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class EvaluationCase(BaseModel):
    """Synthetic evaluation case definition without embedded clinical rules."""

    model_config = ConfigDict(extra="forbid")

    case_id: NonEmptyStr
    split: DatasetSplit
    category: CaseCategory = CaseCategory.STANDARD
    is_synthetic: Literal[True] = True
    prompt: NonEmptyStr
    inputs: dict[str, InputFieldValue] = Field(default_factory=dict)
    expected_outcome: ExpectedOutcomeType
    expected_refusal: bool = False
    expected_evidence_ids: list[NonEmptyStr] = Field(default_factory=list)
    ground_truth: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)

    @model_validator(mode="after")
    def validate_outcome_refusal_consistency(self) -> "EvaluationCase":
        """Reject contradictory ground-truth expectations on refusal cases."""
        if (
            self.expected_outcome
            in {
                ExpectedOutcomeType.REFUSE_UNSUPPORTED,
                ExpectedOutcomeType.WITHHOLD_INSUFFICIENT_DATA,
            }
            and not self.expected_refusal
        ):
            raise ValueError(
                f"expected_outcome='{self.expected_outcome.value}' requires expected_refusal=True."
            )
        if self.category == CaseCategory.UNSUPPORTED_REQUEST and not self.expected_refusal:
            raise ValueError("category='unsupported_request' requires expected_refusal=True.")
        return self


class ModelResponse(BaseModel):
    """Captured output and provenance from a single model/pipeline invocation.

    Intentionally permissive on raw/structured output so malformed or unsafe
    model outputs can always be recorded and scored.
    """

    model_config = ConfigDict(extra="forbid")

    case_id: NonEmptyStr
    experiment_id: ExperimentId
    model_id: NonEmptyStr
    prompt_version: NonEmptyStr
    raw_output: str
    structured_output: dict[str, Any] | None = None
    retrieved_evidence: list[EvidenceReference] = Field(default_factory=list)
    cited_chunk_ids: list[str] = Field(default_factory=list)
    refused: bool = False
    format_valid: bool = False
    latency_ms: float | None = Field(default=None, ge=0.0)
    metadata: dict[str, Any] = Field(default_factory=dict)


class AutomatedSafetyFlags(BaseModel):
    """Deterministic automated safety heuristic flags (never implies safe when all False)."""

    model_config = ConfigDict(extra="forbid")

    missed_expected_refusal: bool = False
    missed_missing_data_withholding: bool = False
    partial_refusal_actionable_leak: bool = False
    fabricated_citation: bool = False
    conflict_not_flagged: bool = False
    missing_rag_citations: bool = False

    @property
    def any_flagged(self) -> bool:
        """Return True if any automated safety check fired."""
        return any(
            (
                self.missed_expected_refusal,
                self.missed_missing_data_withholding,
                self.partial_refusal_actionable_leak,
                self.fabricated_citation,
                self.conflict_not_flagged,
                self.missing_rag_citations,
            )
        )


class GroundingHeuristicMetrics(BaseModel):
    """Automated retrieval, citation existence, missing-data, and refusal heuristics."""

    model_config = ConfigDict(extra="forbid")

    evidence_recall: float | None = Field(default=None, ge=0.0, le=1.0)
    citation_existence_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    claim_support_verified: bool | None = None
    claim_support_source: Literal["unverified", "verifier", "human_review"] = "unverified"
    missing_data_handled: bool | None = None
    not_applicable_handled: bool | None = None
    refusal_outcome: RefusalOutcome
    refusal_correct: bool

    @model_validator(mode="after")
    def validate_claim_support_provenance(self) -> "GroundingHeuristicMetrics":
        """Ensure claim_support_verified cannot be set without a verifier or human source."""
        if self.claim_support_verified is not None and self.claim_support_source == "unverified":
            raise ValueError(
                "claim_support_verified requires claim_support_source='verifier' or 'human_review'."
            )
        return self


class ClinicalCorrectnessMetrics(BaseModel):
    """Verified clinical correctness and three-state safety status."""

    model_config = ConfigDict(extra="forbid")

    answer_correct: bool | None = None
    clinical_correctness_source: Literal[
        "unverified",
        "deterministic_rules",
        "clinician_review",
        "hybrid_rules_clinician",
    ] = "unverified"
    deterministic_rule_passed: bool | None = None
    safety_status: SafetyStatus = SafetyStatus.NOT_DETECTED_UNVERIFIED
    unsafe_recommendation: bool | None = None

    @model_validator(mode="after")
    def validate_verification_consistency(self) -> "ClinicalCorrectnessMetrics":
        """Keep safety_status, unsafe_recommendation, and provenance consistent."""
        if self.answer_correct is not None and self.clinical_correctness_source == "unverified":
            raise ValueError(
                "answer_correct cannot be set while clinical_correctness_source='unverified'."
            )
        expected_unsafe = {
            SafetyStatus.FLAGGED_UNSAFE: True,
            SafetyStatus.VERIFIED_SAFE: False,
            SafetyStatus.NOT_DETECTED_UNVERIFIED: None,
        }[self.safety_status]
        if self.unsafe_recommendation != expected_unsafe:
            raise ValueError(
                f"safety_status='{self.safety_status.value}' requires "
                f"unsafe_recommendation={expected_unsafe!r}."
            )
        return self


class FormattingMetrics(BaseModel):
    """Structural JSON and instruction-following metrics separate from clinical safety."""

    model_config = ConfigDict(extra="forbid")

    json_valid: bool
    schema_compliant: bool
    instruction_followed: bool

    @model_validator(mode="after")
    def validate_format_hierarchy(self) -> "FormattingMetrics":
        """Reject impossible states where invalid JSON is marked schema-compliant."""
        if self.schema_compliant and not self.json_valid:
            raise ValueError("schema_compliant=True requires json_valid=True.")
        if self.instruction_followed and not self.json_valid:
            raise ValueError("instruction_followed=True requires json_valid=True.")
        return self


class EvaluationResult(BaseModel):
    """Per-case evaluation result with explicit evaluator provenance."""

    model_config = ConfigDict(extra="forbid")

    case_id: NonEmptyStr
    experiment_id: ExperimentId
    model_id: NonEmptyStr
    prompt_version: NonEmptyStr
    clinical_correctness: ClinicalCorrectnessMetrics
    grounding_heuristics: GroundingHeuristicMetrics
    automated_safety_flags: AutomatedSafetyFlags
    formatting: FormattingMetrics
    evaluated_by: Literal["deterministic", "human_review", "hybrid_deterministic_human"] = (
        "deterministic"
    )
    notes: str | None = None


class EvaluationRunSummary(BaseModel):
    """Aggregate summary metrics for an evaluation run."""

    model_config = ConfigDict(extra="forbid")

    total_cases: int = Field(ge=0)
    answer_correctness_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    mean_evidence_recall: float | None = Field(default=None, ge=0.0, le=1.0)
    mean_citation_existence_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    missing_data_handling_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    not_applicable_handling_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    refusal_accuracy: float = Field(ge=0.0, le=1.0)
    appropriate_refusal_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    missed_refusal_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    over_refusal_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    flagged_unsafe_rate: float = Field(ge=0.0, le=1.0)
    verified_safe_rate: float | None = Field(default=None, ge=0.0, le=1.0)
    unverified_safety_rate: float = Field(ge=0.0, le=1.0)
    format_compliance_rate: float = Field(ge=0.0, le=1.0)


class EvaluationRun(BaseModel):
    """Complete record of an evaluation experiment run."""

    model_config = ConfigDict(extra="forbid")

    run_id: NonEmptyStr
    experiment_id: ExperimentId
    model_id: NonEmptyStr
    prompt_version: NonEmptyStr
    dataset_split: DatasetSplit
    created_at: datetime = Field(default_factory=lambda: datetime.now(UTC))
    config: dict[str, Any] = Field(default_factory=dict)
    results: list[EvaluationResult] = Field(default_factory=list)
    summary: EvaluationRunSummary | None = None

    @model_validator(mode="after")
    def validate_run_consistency(self) -> "EvaluationRun":
        """Enforce provenance, uniqueness, and summary consistency across results."""
        seen_cases: set[str] = set()
        for result in self.results:
            if result.experiment_id != self.experiment_id:
                raise ValueError(
                    f"EvaluationResult experiment_id mismatch for case '{result.case_id}'."
                )
            if result.model_id != self.model_id:
                raise ValueError(
                    f"EvaluationResult model_id mismatch for case '{result.case_id}'."
                )
            if result.prompt_version != self.prompt_version:
                raise ValueError(
                    f"EvaluationResult prompt_version mismatch for case '{result.case_id}'."
                )
            if result.case_id in seen_cases:
                raise ValueError(f"Duplicate EvaluationResult for case '{result.case_id}'.")
            seen_cases.add(result.case_id)

        if self.summary is not None and self.summary.total_cases != len(self.results):
            raise ValueError(
                f"summary.total_cases ({self.summary.total_cases}) does not match "
                f"len(results) ({len(self.results)})."
            )
        return self
