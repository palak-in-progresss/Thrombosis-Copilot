"""Deterministic mock claim verifier for Phase 2A.2 testing (no NLI model loaded)."""

from app.verification.contracts import (
    VerificationBatchResult,
    VerificationRequest,
    VerificationResult,
    VerificationStatus,
)

VERIFIER_VERSION_PLACEHOLDER = "0.0.0-placeholder"


class MockClaimVerifier:
    """Mock verifier returning explicit unverified or fixture states without entailment claims.

    Never claims `supported` merely because a cited chunk ID exists in retrieved evidence.
    """

    def __init__(
        self,
        *,
        mode: str = "not_evaluated",
        verifier_id: str = "mock_claim_verifier",
        verifier_version: str = VERIFIER_VERSION_PLACEHOLDER,
        error_message: str | None = None,
    ) -> None:
        if mode not in {
            "not_evaluated",
            "insufficient_evidence",
            "contradicted_fixture",
            "failed",
        }:
            raise ValueError(
                "MockClaimVerifier mode must be 'not_evaluated', 'insufficient_evidence', "
                "'contradicted_fixture', or 'failed'."
            )
        self._mode = mode
        self._verifier_id = verifier_id
        self._verifier_version = verifier_version
        self._error_message = error_message or "Simulated claim verifier execution failure."

    def verify(self, request: VerificationRequest) -> VerificationBatchResult:
        """Verify claims conservatively without pretending citation presence implies entailment."""
        evidence_by_chunk = {ev.chunk_id: ev for ev in request.available_evidence}
        verifier_version = request.verifier_version or self._verifier_version

        if self._mode == "failed":
            failed_results = [
                VerificationResult(
                    claim_id=claim.claim_id,
                    evidence_ids=[],
                    verification_method="mock_verifier_failed",
                    verifier_version=verifier_version,
                    status=VerificationStatus.VERIFICATION_FAILED,
                    reason=self._error_message,
                    limitations=["Verifier failed before entailment assessment."],
                )
                for claim in request.claims
            ]
            return VerificationBatchResult(
                status="failed",
                verifier_id=request.verifier_id or self._verifier_id,
                verifier_version=verifier_version,
                verification_method="mock_verifier_failed",
                results=failed_results,
                error_message=self._error_message,
            )

        results: list[VerificationResult] = []
        for claim in request.claims:
            matched_ids = [cid for cid in claim.cited_chunk_ids if cid in evidence_by_chunk]

            if self._mode == "insufficient_evidence":
                status = VerificationStatus.INSUFFICIENT_EVIDENCE
                reason = (
                    "Evidence available is insufficient to support this claim "
                    "(matching citation ID alone does not establish entailment)."
                )
            elif self._mode == "contradicted_fixture":
                status = (
                    VerificationStatus.CONTRADICTED
                    if matched_ids
                    else VerificationStatus.INSUFFICIENT_EVIDENCE
                )
                reason = (
                    "Synthetic conflict fixture marked claim contradicted against available passage."
                    if matched_ids
                    else "No matching evidence chunk found for claim contradiction fixture."
                )
            else:
                status = VerificationStatus.NOT_EVALUATED
                reason = (
                    "No NLI/entailment model is configured; matching cited chunk IDs are "
                    "recorded for provenance only and do not verify claim support."
                )

            results.append(
                VerificationResult(
                    claim_id=claim.claim_id,
                    evidence_ids=matched_ids,
                    verification_method="mock_not_evaluated",
                    verifier_version=verifier_version,
                    status=status,
                    reason=reason,
                    limitations=[
                        "Citation existence is not claim-level entailment.",
                        "No NLI model or clinician review has verified factual correctness.",
                    ],
                )
            )

        batch_status = "not_configured" if self._mode == "not_evaluated" else "completed"
        return VerificationBatchResult(
            status=batch_status,
            verifier_id=request.verifier_id or self._verifier_id,
            verifier_version=verifier_version,
            verification_method="mock_not_evaluated",
            results=results,
        )
