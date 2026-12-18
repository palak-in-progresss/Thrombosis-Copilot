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
from app.rag.corpus import (
    APPROVED_REUSE_LICENCES,
    DEFAULT_CORPUS_PATH,
    EXCLUDED_UNLICENSED_SOURCE_IDS,
    CorpusIngestionError,
    CorpusPassageRecord,
    ExcludedSourceAuditEntry,
    LicensedCorpusManifest,
    LicensedSourceRecord,
    canonical_passage_checksum,
    compute_deterministic_chunk_id,
    load_licensed_corpus,
)
from app.rag.evaluation import (
    DEFAULT_RETRIEVAL_EVAL_SET_PATH,
    RetrievalEvalQueryOutcome,
    RetrievalEvalQuerySpec,
    RetrievalMiniEvalReport,
    run_retrieval_mini_evaluation,
)
from app.rag.mock import MockEvidenceRetriever
from app.rag.placeholder import RETRIEVAL_VERSION_PLACEHOLDER, run_mock_retrieval
from app.rag.retriever import LicensedCorpusRetriever

__all__ = [
    "APPROVED_REUSE_LICENCES",
    "CorpusIngestionError",
    "CorpusPassageRecord",
    "DEFAULT_CORPUS_PATH",
    "DEFAULT_RETRIEVAL_EVAL_SET_PATH",
    "EXCLUDED_UNLICENSED_SOURCE_IDS",
    "EvidenceChunk",
    "EvidenceDocument",
    "EvidenceRetriever",
    "EvidenceSource",
    "ExcludedSourceAuditEntry",
    "LicensedCorpusManifest",
    "LicensedCorpusRetriever",
    "LicensedSourceRecord",
    "MockEvidenceRetriever",
    "RETRIEVAL_VERSION_PLACEHOLDER",
    "RetrievalConfiguration",
    "RetrievalEvalQueryOutcome",
    "RetrievalEvalQuerySpec",
    "RetrievalMethod",
    "RetrievalMiniEvalReport",
    "RetrievalQuery",
    "RetrievalResult",
    "RetrievalStatus",
    "RetrievedEvidence",
    "canonical_passage_checksum",
    "compute_deterministic_chunk_id",
    "load_licensed_corpus",
    "run_mock_retrieval",
    "run_retrieval_mini_evaluation",
]
