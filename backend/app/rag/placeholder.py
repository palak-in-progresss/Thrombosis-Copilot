"""Non-clinical mock retrieval interface for the walking skeleton."""

from app.schemas.case import MockRetrievalResult, SyntheticCaseRequest

RETRIEVAL_VERSION_PLACEHOLDER = "0.0.0-placeholder"


def run_mock_retrieval(request: SyntheticCaseRequest) -> MockRetrievalResult:
    """Return an empty placeholder retrieval result without fabricating citations."""
    _ = request.synthetic_case_id
    return MockRetrievalResult(
        status="not_configured",
        retrieval_executed=False,
        retrieval_version=RETRIEVAL_VERSION_PLACEHOLDER,
        evidence_references=[],
        message=(
            "RAG evidence retrieval is not configured; returning an empty evidence list "
            "without fabricating citations."
        ),
    )
