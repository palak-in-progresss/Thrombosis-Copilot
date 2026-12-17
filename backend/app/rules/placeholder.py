"""Non-clinical mock rules interface for the walking skeleton."""

from app.schemas.case import MockRulesResult, SyntheticCaseRequest

RULES_VERSION_PLACEHOLDER = "0.0.0-placeholder"


def run_mock_rules(request: SyntheticCaseRequest) -> MockRulesResult:
    """Return a neutral placeholder response without performing clinical checks.

    Clinical eligibility rules, dosing logic, and contraindications belong to a
    later clinician-approved phase and are explicitly absent here.
    """
    _ = request.synthetic_case_id
    return MockRulesResult(
        status="not_configured",
        rules_loaded=False,
        clinical_rules_executed=False,
        rules_version=RULES_VERSION_PLACEHOLDER,
        clinical_safety_status="not_evaluated",
        message=(
            "Deterministic clinical rules engine is not configured; no DOAC eligibility, "
            "dosing, contraindication, or clinical safety check was executed."
        ),
    )
