"""Deterministic mock evidence retriever for Phase 2A.2 testing."""

from collections.abc import Sequence

from app.rag.contracts import (
    EvidenceChunk,
    RetrievalMethod,
    RetrievalQuery,
    RetrievalResult,
    RetrievalStatus,
    RetrievedEvidence,
)
from app.rag.placeholder import RETRIEVAL_VERSION_PLACEHOLDER


class MockEvidenceRetriever:
    """Deterministic mock retriever supporting success, empty, not_configured, and failed modes.

    Never reads external websites, computes real vector embeddings, or invents citations.
    """

    def __init__(
        self,
        *,
        mode: str = "not_configured",
        corpus_version: str = RETRIEVAL_VERSION_PLACEHOLDER,
        fixture_items: Sequence[RetrievedEvidence] | None = None,
        error_message: str | None = None,
        incomplete_reason: str | None = None,
    ) -> None:
        if mode not in {"success", "empty", "partial", "not_configured", "failed"}:
            raise ValueError(
                "MockEvidenceRetriever mode must be 'success', 'empty', 'partial', "
                "'not_configured', or 'failed'."
            )
        self._mode = mode
        self._corpus_version = corpus_version
        self._fixture_items = list(fixture_items) if fixture_items is not None else []
        self._error_message = error_message or "Simulated evidence retrieval backend failure."
        self._incomplete_reason = incomplete_reason or "Simulated partial retrieval coverage."

    @staticmethod
    def build_synthetic_fixture_items() -> list[RetrievedEvidence]:
        """Build synthetic mock evidence fixtures clearly marked non-clinical for tests."""
        return [
            RetrievedEvidence(
                chunk=EvidenceChunk(
                    chunk_id="MOCK-CHUNK-001",
                    document_id="MOCK-DOC-CH-001",
                    source_id="SRC-CH-001",
                    document_version="mock-fixture-v1",
                    section_path="Synthetic Fixture Section 1",
                    page_label="p. 1",
                    excerpt=(
                        "Synthetic test fixture excerpt referencing ASH Topic 6 placeholder "
                        "passage; does not represent clinical approval."
                    ),
                    content_checksum="sha256:mock-chunk-001",
                    metadata={"fixture_only": True},
                ),
                score=0.95,
                rank=1,
                retrieval_method=RetrievalMethod.MOCK,
            )
        ]

    def retrieve(self, query: RetrievalQuery) -> RetrievalResult:
        """Return deterministic retrieval output preserving source and version identifiers."""
        corpus_version = query.config.corpus_version or self._corpus_version

        if self._mode == "failed":
            return RetrievalResult(
                status=RetrievalStatus.FAILED,
                corpus_version=corpus_version,
                retrieval_method=RetrievalMethod.MOCK,
                executed=False,
                total_candidates=0,
                items=[],
                error_message=self._error_message,
            )

        if self._mode == "not_configured":
            return RetrievalResult(
                status=RetrievalStatus.NOT_CONFIGURED,
                corpus_version=corpus_version,
                retrieval_method=RetrievalMethod.MOCK,
                executed=False,
                total_candidates=0,
                items=[],
            )

        if self._mode == "empty":
            return RetrievalResult(
                status=RetrievalStatus.EMPTY,
                corpus_version=corpus_version,
                retrieval_method=RetrievalMethod.MOCK,
                executed=True,
                total_candidates=0,
                items=[],
            )

        items = self._fixture_items[: query.config.top_k]
        if not items:
            return RetrievalResult(
                status=RetrievalStatus.EMPTY,
                corpus_version=corpus_version,
                retrieval_method=RetrievalMethod.MOCK,
                executed=True,
                total_candidates=0,
                items=[],
            )

        status = RetrievalStatus.PARTIAL if self._mode == "partial" else RetrievalStatus.SUCCESS
        return RetrievalResult(
            status=status,
            corpus_version=corpus_version,
            retrieval_method=RetrievalMethod.MOCK,
            executed=True,
            total_candidates=len(self._fixture_items),
            items=items,
            incomplete_reason=self._incomplete_reason if status == RetrievalStatus.PARTIAL else None,
        )
