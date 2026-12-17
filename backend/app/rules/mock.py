"""Deterministic mock rules engine implementation for Phase 2A.2 testing."""

from app.rules.contracts import (
    RuleEvaluationRecord,
    RuleEvaluationStatus,
    RuleExecutionRequest,
    RuleExecutionResult,
    RuleExecutionStatus,
    RulesetMetadata,
)
from app.rules.placeholder import RULES_VERSION_PLACEHOLDER


class MockRulesEngine:
    """Mock deterministic rules engine supporting not_configured, empty_configured, and error modes.

    Does not implement clinical eligibility, contraindication thresholds, or dosing logic.
    """

    def __init__(
        self,
        *,
        mode: str = "not_configured",
        ruleset_id: str = "ash_topic6_cat_placeholder",
        ruleset_version: str = RULES_VERSION_PLACEHOLDER,
        error_message: str | None = None,
    ) -> None:
        if mode not in {"not_configured", "empty_configured", "failed"}:
            raise ValueError(
                "MockRulesEngine mode must be 'not_configured', 'empty_configured', or 'failed'."
            )
        self._mode = mode
        self._ruleset_id = ruleset_id
        self._ruleset_version = ruleset_version
        self._error_message = error_message or "Simulated deterministic rules engine failure."

    def ruleset_metadata(self) -> RulesetMetadata:
        """Return metadata for the mock/empty ruleset (clinical_approved=False)."""
        return RulesetMetadata(
            ruleset_id=self._ruleset_id,
            ruleset_version=self._ruleset_version,
            checksum="sha256:placeholder-empty-ruleset",
            clinical_approved=False,
            rule_count=0,
            configured_rule_ids=[],
        )

    def evaluate(self, request: RuleExecutionRequest) -> RuleExecutionResult:
        """Preserve unknown/not_applicable fields explicitly without making clinical claims."""
        metadata = self.ruleset_metadata()
        unknown_fields = list(request.missing_summary.unknown_fields)
        not_applicable_fields = list(request.missing_summary.not_applicable_fields)

        if self._mode == "failed":
            return RuleExecutionResult(
                status=RuleExecutionStatus.FAILED,
                ruleset=metadata,
                clinical_safety_status="not_evaluated",
                rules_executed=False,
                coverage_ratio=None,
                evaluated_rule_ids=[],
                not_evaluated_rule_ids=[],
                rule_records=[],
                unknown_fields=unknown_fields,
                not_applicable_fields=not_applicable_fields,
                error_message=self._error_message,
            )

        if self._mode == "empty_configured":
            return RuleExecutionResult(
                status=RuleExecutionStatus.CONFIGURED_EXECUTED,
                ruleset=metadata,
                clinical_safety_status="no_configured_rule_trigger_detected",
                rules_executed=True,
                coverage_ratio=None,
                evaluated_rule_ids=[],
                not_evaluated_rule_ids=[],
                rule_records=[
                    RuleEvaluationRecord(
                        rule_id="MOCK-EMPTY-RULESET",
                        status=RuleEvaluationStatus.NOT_EVALUATED_MISSING_DATA
                        if unknown_fields
                        else RuleEvaluationStatus.NOT_EVALUATED_NOT_CONFIGURED,
                        unknown_fields_preserved=unknown_fields,
                        not_applicable_fields_preserved=not_applicable_fields,
                        reason=(
                            "Configured empty ruleset executed cleanly with 0 clinical rules; "
                            "does not establish clinical safety or eligibility."
                        ),
                    )
                ],
                unknown_fields=unknown_fields,
                not_applicable_fields=not_applicable_fields,
            )

        return RuleExecutionResult(
            status=RuleExecutionStatus.NOT_CONFIGURED,
            ruleset=metadata,
            clinical_safety_status="not_evaluated",
            rules_executed=False,
            coverage_ratio=None,
            evaluated_rule_ids=[],
            not_evaluated_rule_ids=[],
            rule_records=[],
            unknown_fields=unknown_fields,
            not_applicable_fields=not_applicable_fields,
        )
