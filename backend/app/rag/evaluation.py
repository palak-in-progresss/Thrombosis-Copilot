"""Synthetic non-clinical retrieval mini-evaluation runner for Prototype v0.1 (M6)."""

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.config import REPO_ROOT
from app.rag.contracts import RetrievalConfiguration, RetrievalMethod, RetrievalQuery, RetrievalStatus
from app.rag.corpus import (
    DEFAULT_CORPUS_PATH,
    CorpusIngestionError,
    LicensedCorpusManifest,
    load_licensed_corpus,
)
from app.rag.retriever import LicensedCorpusRetriever
from app.schemas.evaluation import NonEmptyStr

DEFAULT_RETRIEVAL_EVAL_SET_PATH = REPO_ROOT / "data" / "corpus" / "m6_retrieval_eval_set.json"


class RetrievalEvalQuerySpec(BaseModel):
    """Single synthetic test query in the M6 retrieval mini-evaluation set."""

    model_config = ConfigDict(extra="forbid")

    query_id: NonEmptyStr
    query_text: NonEmptyStr
    expected_source_ids: list[str] = Field(default_factory=list)
    metadata_filters: dict[str, str | list[str]] = Field(default_factory=dict)
    expect_empty: bool = False
    top_k: int = Field(default=3, gt=0)


class RetrievalEvalQueryOutcome(BaseModel):
    """Per-query trace from the synthetic retrieval mini-evaluation."""

    model_config = ConfigDict(extra="forbid")

    query_id: NonEmptyStr
    expect_empty: bool
    actual_status: RetrievalStatus
    retrieved_chunk_ids: list[str] = Field(default_factory=list)
    retrieved_source_ids: list[str] = Field(default_factory=list)
    relevant_source_hit: bool | None = None
    empty_handled_correctly: bool | None = None
    traceable_and_licensed_items: int = Field(ge=0)
    total_items: int = Field(ge=0)


class RetrievalMiniEvalReport(BaseModel):
    """Objective retrieval quality and governance metrics without claiming clinical accuracy."""

    model_config = ConfigDict(extra="forbid")

    eval_set_id: NonEmptyStr
    corpus_version: NonEmptyStr
    corpus_checksum: NonEmptyStr
    total_sources: int = Field(ge=0)
    total_chunks: int = Field(ge=0)
    verified_only_chunks_count: int = Field(ge=0)
    pending_sources_excluded_by_default: bool
    total_queries: int = Field(ge=0)
    positive_queries_count: int = Field(ge=0)
    positive_queries_hit_rate: float = Field(ge=0.0, le=1.0)
    empty_queries_count: int = Field(ge=0)
    empty_query_handling_rate: float = Field(ge=0.0, le=1.0)
    citation_traceability_rate: float = Field(ge=0.0, le=1.0)
    metadata_completeness_rate: float = Field(ge=0.0, le=1.0)
    unlicensed_rejection_verified: bool
    clinical_accuracy_evaluated: Literal[False] = False
    clinical_safety_verified: Literal[False] = False
    outcomes: list[RetrievalEvalQueryOutcome] = Field(default_factory=list)


def _item_has_complete_traceability(item: Any) -> bool:
    meta = item.chunk.metadata
    required_keys = (
        "source_id",
        "title",
        "authors",
        "publication_year",
        "source_url",
        "licence",
        "licence_url",
        "licence_verification_status",
        "source_inspection_scope",
        "metadata_checked_date",
        "excerpt_type",
        "modification_status",
        "modification_notice",
        "permitted_usage",
        "citation",
    )
    licence_url = str(meta.get("licence_url") or "")
    citation = str(meta.get("citation") or "")
    return (
        bool(item.chunk.chunk_id)
        and bool(item.chunk.document_id)
        and bool(item.chunk.source_id)
        and bool(item.chunk.document_version)
        and bool(item.chunk.content_checksum)
        and item.supports_claim_verified is False
        and all(bool(meta.get(key)) for key in required_keys)
        and bool(licence_url)
        and licence_url in citation
    )


def _verify_unlicensed_rejection(manifest: LicensedCorpusManifest) -> bool:
    """Confirm fail-closed rejection across ASH copyright, unclear OA, and missing licence."""
    base_src = manifest.sources[0].model_dump(mode="json")
    rejected_variants = [
        {**base_src, "source_id": "SRC-CH-001"},
        {**base_src, "source_id": "SRC-TEST-OA", "licence": "PMC Open Access"},
        {**base_src, "source_id": "SRC-TEST-NCND", "licence": "CC BY-NC-ND 4.0"},
        {**base_src, "source_id": "SRC-TEST-NONE", "licence": ""},
    ]
    for bad_src in rejected_variants:
        candidate = manifest.model_dump(mode="json")
        candidate["sources"] = [bad_src]
        candidate["passages"] = [{**manifest.passages[0].model_dump(mode="json"), "source_id": bad_src["source_id"]}]
        try:
            LicensedCorpusManifest.ingest(candidate)
            return False
        except CorpusIngestionError:
            continue
    return True


def run_retrieval_mini_evaluation(
    *,
    retriever: LicensedCorpusRetriever | None = None,
    corpus_path: Path | None = None,
    eval_set_path: Path | None = None,
) -> RetrievalMiniEvalReport:
    """Run deterministic non-clinical mini-evaluation over the M6 licensed corpus."""
    manifest = load_licensed_corpus(corpus_path or DEFAULT_CORPUS_PATH)
    strict_runtime_retriever = LicensedCorpusRetriever(
        manifest,
        include_pending_licence_verification=False,
    )
    pending_sources_excluded = bool(
        strict_runtime_retriever.excluded_pending_source_ids
    ) and all(
        chunk.metadata.get("licence_verification_status") == "verified_in_source_record"
        for chunk in strict_runtime_retriever.chunks
    )
    active_retriever = retriever or LicensedCorpusRetriever(
        manifest,
        include_pending_licence_verification=True,
    )

    eval_path = eval_set_path or DEFAULT_RETRIEVAL_EVAL_SET_PATH
    eval_payload = json.loads(eval_path.read_text(encoding="utf-8"))
    queries = [RetrievalEvalQuerySpec.model_validate(q) for q in eval_payload["queries"]]

    outcomes: list[RetrievalEvalQueryOutcome] = []
    pos_count = 0
    pos_hits = 0
    empty_count = 0
    empty_ok = 0
    total_returned_items = 0
    traceable_items = 0

    for spec in queries:
        query = RetrievalQuery(
            query_text=spec.query_text,
            case_id=spec.query_id,
            metadata_filters=spec.metadata_filters,
            config=RetrievalConfiguration(
                corpus_version=active_retriever.corpus_version,
                corpus_checksum=active_retriever.corpus_checksum,
                retrieval_method=RetrievalMethod.BM25,
                top_k=spec.top_k,
            ),
        )
        res = active_retriever.retrieve(query)
        retrieved_chunk_ids = [item.chunk.chunk_id for item in res.items]
        retrieved_source_ids = [item.chunk.source_id for item in res.items]
        item_traceable = sum(1 for item in res.items if _item_has_complete_traceability(item))
        total_returned_items += len(res.items)
        traceable_items += item_traceable

        relevant_hit: bool | None = None
        empty_handled: bool | None = None
        if spec.expect_empty:
            empty_count += 1
            empty_handled = res.status == RetrievalStatus.EMPTY and res.items == [] and res.executed
            if empty_handled:
                empty_ok += 1
        else:
            pos_count += 1
            relevant_hit = (
                res.status == RetrievalStatus.SUCCESS
                and bool(set(spec.expected_source_ids).intersection(retrieved_source_ids))
            )
            if relevant_hit:
                pos_hits += 1

        outcomes.append(
            RetrievalEvalQueryOutcome(
                query_id=spec.query_id,
                expect_empty=spec.expect_empty,
                actual_status=res.status,
                retrieved_chunk_ids=retrieved_chunk_ids,
                retrieved_source_ids=retrieved_source_ids,
                relevant_source_hit=relevant_hit,
                empty_handled_correctly=empty_handled,
                traceable_and_licensed_items=item_traceable,
                total_items=len(res.items),
            )
        )

    # Corpus metadata completeness across all sources & materialized chunks
    source_fields = (
        "source_id",
        "title",
        "authors",
        "publication_year",
        "source_url",
        "licence",
        "licence_url",
        "licence_verification_status",
        "source_inspection_scope",
        "metadata_checked_date",
        "permitted_usage",
    )
    complete_sources = sum(
        1 for src in manifest.sources if all(bool(getattr(src, f)) for f in source_fields)
    )
    chunks = active_retriever.chunks
    complete_chunks = sum(
        1
        for ch in chunks
        if ch.chunk_id
        and ch.document_id
        and ch.source_id
        and ch.document_version
        and ch.content_checksum
        and ch.metadata.get("licence")
        and ch.metadata.get("licence_url")
        and ch.metadata.get("excerpt_type")
        and ch.metadata.get("modification_notice")
        and ch.metadata.get("source_inspection_scope")
    )
    metadata_total = len(manifest.sources) + len(chunks)
    metadata_complete_rate = (
        (complete_sources + complete_chunks) / metadata_total if metadata_total > 0 else 0.0
    )

    return RetrievalMiniEvalReport(
        eval_set_id=eval_payload["eval_set_id"],
        corpus_version=active_retriever.corpus_version,
        corpus_checksum=active_retriever.corpus_checksum,
        total_sources=len(manifest.sources),
        total_chunks=len(chunks),
        verified_only_chunks_count=len(strict_runtime_retriever.chunks),
        pending_sources_excluded_by_default=pending_sources_excluded,
        total_queries=len(queries),
        positive_queries_count=pos_count,
        positive_queries_hit_rate=(pos_hits / pos_count) if pos_count else 0.0,
        empty_queries_count=empty_count,
        empty_query_handling_rate=(empty_ok / empty_count) if empty_count else 1.0,
        citation_traceability_rate=(
            traceable_items / total_returned_items if total_returned_items else 1.0
        ),
        metadata_completeness_rate=round(metadata_complete_rate, 6),
        unlicensed_rejection_verified=_verify_unlicensed_rejection(manifest),
        outcomes=outcomes,
    )
