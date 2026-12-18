"""Provider-independent deterministic rules engine contracts (non-clinical phase).

Contracts define execution boundaries, unknown/not_applicable preservation, and
rule-coverage reporting without inventing clinical thresholds or recommendations.
"""

from enum import Enum
from typing import Literal, Protocol, runtime_checkable

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.schemas.case import MissingUnknownSummary, SyntheticCaseRequest
from app.schemas.evaluation import NonEmptyStr


class RuleExecutionStatus(str, Enum):
    """Execution lifecycle status of a rules engine invocation."""

    CONFIGURED_EXECUTED = "configured_executed"
    NOT_CONFIGURED = "not_configured"
    SKIPPED = "skipped"
    FAILED = "failed"
    INSUFFICIENT_DATA = "insufficient_data"


class RuleEvaluationStatus(str, Enum):
    """Per-rule outcome preserving explicit missing/not_applicable semantics."""

    EVALUATED_TRIGGERED = "evaluated_triggered"
    EVALUATED_NOT_TRIGGERED = "evaluated_not_triggered"
    NOT_EVALUATED_MISSING_DATA = "not_evaluated_missing_data"
    NOT_EVALUATED_NOT_APPLICABLE = "not_evaluated_not_applicable"
    NOT_EVALUATED_NOT_CONFIGURED = "not_evaluated_not_configured"
    EXECUTION_ERROR = "execution_error"


class RulesetMetadata(BaseModel):
    """Metadata describing a configured or placeholder ruleset."""

    model_config = ConfigDict(extra="forbid")

    ruleset_id: NonEmptyStr
    ruleset_version: NonEmptyStr
    checksum: str | None = None
    clinical_approved: bool = False
    rule_count: int = Field(default=0, ge=0)
    configured_rule_ids: list[str] = Field(default_factory=list)


class RuleEvaluationRecord(BaseModel):
    """Traceable per-rule execution outcome without emitting prescribing decisions."""

    model_config = ConfigDict(extra="forbid")

    rule_id: NonEmptyStr
    status: RuleEvaluationStatus
    affected_fields: list[str] = Field(default_factory=list)
    unknown_fields_preserved: list[str] = Field(default_factory=list)
    not_applicable_fields_preserved: list[str] = Field(default_factory=list)
    reason: NonEmptyStr
    error_detail: str | None = None


class RuleExecutionRequest(BaseModel):
    """Input envelope passed to any deterministic RulesEngine implementation."""

    model_config = ConfigDict(extra="forbid")

    case_id: NonEmptyStr
    case_payload: SyntheticCaseRequest
    missing_summary: MissingUnknownSummary
    ruleset_id: NonEmptyStr
    ruleset_version: NonEmptyStr
    target_agents: list[str] = Field(default_factory=list)


class RuleExecutionResult(BaseModel):
    """Structured rules execution output (never claims patient safety or eligibility)."""

    model_config = ConfigDict(extra="forbid")

    status: RuleExecutionStatus
    ruleset: RulesetMetadata
    clinical_safety_status: Literal[
        "not_evaluated",
        "no_configured_rule_trigger_detected",
        "rules_flagged_issues",
    ]
    rules_executed: bool
    coverage_ratio: float | None = Field(default=None, ge=0.0, le=1.0)
    evaluated_rule_ids: list[str] = Field(default_factory=list)
    not_evaluated_rule_ids: list[str] = Field(default_factory=list)
    rule_records: list[RuleEvaluationRecord] = Field(default_factory=list)
    unknown_fields: list[str] = Field(default_factory=list)
    not_applicable_fields: list[str] = Field(default_factory=list)
    error_message: str | None = None

    @model_validator(mode="after")
    def _validate_status_invariants(self) -> "RuleExecutionResult":
        if self.status in {
            RuleExecutionStatus.NOT_CONFIGURED,
            RuleExecutionStatus.SKIPPED,
            RuleExecutionStatus.FAILED,
        }:
            if self.rules_executed:
                raise ValueError(
                    f"status='{self.status.value}' cannot report rules_executed=True."
                )
            if self.clinical_safety_status != "not_evaluated":
                raise ValueError(
                    f"status='{self.status.value}' requires clinical_safety_status='not_evaluated'."
                )
        if self.status == RuleExecutionStatus.FAILED and not self.error_message:
            raise ValueError("status='failed' must include an explicit error_message.")
        return self


@runtime_checkable
class RulesEngine(Protocol):
    """Protocol implemented by deterministic clinical rules engines (and mocks)."""

    def ruleset_metadata(self) -> RulesetMetadata:
        """Return version and coverage metadata for the active ruleset."""
        ...

    def evaluate(self, request: RuleExecutionRequest) -> RuleExecutionResult:
        """Execute deterministic checks on a validated synthetic case request."""
        ...
