"""Evidence retrieval contracts, mocks, and walking-skeleton placeholder exports."""

from app.rag.contracts import (
    EvidenceChunk,
    EvidenceDocument,
    EvidenceRetriever,
    EvidenceSource,
    RetrievalConfiguration,
    RetrievalMethod,
    RetrievalQuery,
    RetrievalResult,
    RetrievalStatus,
    RetrievedEvidence,
)
from app.rag.mock import MockEvidenceRetriever
from app.rag.placeholder import RETRIEVAL_VERSION_PLACEHOLDER, run_mock_retrieval

__all__ = [
    "EvidenceChunk",
    "EvidenceDocument",
    "EvidenceRetriever",
    "EvidenceSource",
    "MockEvidenceRetriever",
    "RETRIEVAL_VERSION_PLACEHOLDER",
    "RetrievalConfiguration",
    "RetrievalMethod",
    "RetrievalQuery",
    "RetrievalResult",
    "RetrievalStatus",
    "RetrievedEvidence",
    "run_mock_retrieval",
]
