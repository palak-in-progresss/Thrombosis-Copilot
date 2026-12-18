"""Tests for Milestone M6 minimal licence-cleared evidence corpus and retrieval."""

from collections.abc import Iterator
import copy
from typing import Any

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.config import Settings
from app.db import Base, create_db_engine, create_session_factory, get_db_session
from app.main import app
from tests.auth_helpers import apply_test_auth_override
from app.orchestration import (
    PipelineDisposition,
    UnsafeConfigurationError,
    build_evaluation_orchestrator,
)
from app.rag import (
    DEFAULT_CORPUS_PATH,
    CorpusIngestionError,
    EvidenceRetriever,
    LicensedCorpusManifest,
    LicensedCorpusRetriever,
    RetrievalConfiguration,
    RetrievalMethod,
    RetrievalQuery,
    RetrievalStatus,
    compute_deterministic_chunk_id,
    load_licensed_corpus,
    run_retrieval_mini_evaluation,
)


def _sqlite_engine() -> Engine:
    engine = create_db_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    return engine


def _override_db(engine: Engine):
    factory = create_session_factory(engine)

    def _dep() -> Iterator[Session]:
        session = factory()
        try:
            yield session
            if session.in_transaction():
                session.commit()
        except Exception:
            if session.in_transaction():
                session.rollback()
            raise
        finally:
            session.close()

    return factory, _dep


def test_valid_corpus_ingestion_and_ash_exclusion() -> None:
    """Default M6 corpus loads 4 CC BY 4.0 sources, 12 chunks, and excludes ASH/unclear sources."""
    manifest = load_licensed_corpus(DEFAULT_CORPUS_PATH)
    assert len(manifest.sources) == 4
    assert len(manifest.passages) == 12
    source_ids = {s.source_id for s in manifest.sources}
    assert source_ids == {"SRC-ADD-008", "SRC-WP1-028", "SRC-WP6-010", "SRC-WP1-052"}
    assert "SRC-CH-001" not in source_ids

    for src in manifest.sources:
        assert src.licence == "CC BY 4.0"
        assert src.licence_url == "https://creativecommons.org/licenses/by/4.0/"
        assert src.clinical_approved is False
        assert src.licence_url in src.format_citation(excerpt_type="derived_summary")

    src_by_id = manifest.source_map()
    assert src_by_id["SRC-ADD-008"].licence_verification_status == "verified_in_source_record"
    assert src_by_id["SRC-ADD-008"].source_inspection_scope == "full_text_reviewed"
    assert src_by_id["SRC-ADD-008"].full_text_retrieved is True
    assert src_by_id["SRC-ADD-008"].full_text_reviewed is True
    assert str(src_by_id["SRC-ADD-008"].full_text_access_date) == "2026-12-17"

    assert src_by_id["SRC-WP6-010"].licence_verification_status == "pending_human_verification"
    assert src_by_id["SRC-WP6-010"].source_inspection_scope == "full_text_reviewed"
    assert src_by_id["SRC-WP6-010"].full_text_retrieved is True

    for abstract_id in ("SRC-WP1-028", "SRC-WP1-052"):
        assert src_by_id[abstract_id].source_inspection_scope == "abstract_only"
        assert src_by_id[abstract_id].full_text_retrieved is False
        assert src_by_id[abstract_id].full_text_reviewed is False
        assert src_by_id[abstract_id].full_text_access_date is None
        assert str(src_by_id[abstract_id].metadata_checked_date) == "2026-12-17"
        assert src_by_id[abstract_id].licence_verification_status == "pending_human_verification"

    for passage in manifest.passages:
        assert passage.excerpt_type == "derived_summary"
        assert passage.modification_notice.strip()
        if passage.source_id in {"SRC-WP1-028", "SRC-WP1-052"}:
            assert passage.source_inspection_scope == "abstract_only"
            assert "abstract" in passage.page_label.lower()
        else:
            assert passage.source_inspection_scope == "full_text_reviewed"

    excluded_ids = {e.source_id for e in manifest.excluded_sources_audit}
    assert "SRC-CH-001" in excluded_ids
    assert "SRC-ADD-004" in excluded_ids


@pytest.mark.parametrize(
    "source_patch",
    [
        {"licence": ""},
        {"licence": "PMC Open Access"},
        {"licence": "Open Access"},
        {"licence": "All rights reserved"},
        {"licence": "ASH copyright 2025"},
        {"licence": "CC BY-NC-ND 4.0"},
        {"licence_url": ""},
        {"licence_url": "ftp://invalid.example/license"},
        {"permitted_usage": ""},
        {"permitted_usage": "Restricted; unclear reuse terms"},
        {"doi": None, "pmcid": None},
    ],
)
def test_missing_invalid_or_unclear_licence_rejected_fail_closed(
    source_patch: dict[str, Any],
) -> None:
    """Missing, blank, non-approved, or unclear OA/PMC permissions fail closed at ingestion."""
    base = load_licensed_corpus(DEFAULT_CORPUS_PATH).model_dump(mode="json")
    mutated = copy.deepcopy(base)
    mutated["sources"][0].update(source_patch)

    with pytest.raises(CorpusIngestionError):
        LicensedCorpusManifest.ingest(mutated)


def test_unapproved_ash_chapter_rejected_even_with_spoofed_licence() -> None:
    """Explicitly copyright-excluded SRC-CH-001 is rejected even if tagged CC BY 4.0."""
    base = load_licensed_corpus(DEFAULT_CORPUS_PATH).model_dump(mode="json")
    mutated = copy.deepcopy(base)
    mutated["sources"][0]["source_id"] = "SRC-CH-001"
    mutated["passages"] = [
        {**mutated["passages"][0], "source_id": "SRC-CH-001"},
    ]

    with pytest.raises(CorpusIngestionError, match="SRC-CH-001"):
        LicensedCorpusManifest.ingest(mutated)


def test_deterministic_chunk_ids_and_duplicate_rejection() -> None:
    """Chunk IDs are deterministic across repeated loads and reject collisions."""
    cid_a = compute_deterministic_chunk_id(
        source_id="SRC-ADD-008",
        document_id="DOC-1",
        document_version="2026-11-19",
        section_path="Results",
        chunk_index=1,
    )
    cid_b = compute_deterministic_chunk_id(
        source_id="SRC-ADD-008",
        document_id="DOC-1",
        document_version="2026-11-19",
        section_path="Results",
        chunk_index=1,
    )
    assert cid_a == cid_b

    r1 = LicensedCorpusRetriever.from_default_corpus()
    r2 = LicensedCorpusRetriever.from_default_corpus()
    assert [c.chunk_id for c in r1.chunks] == [c.chunk_id for c in r2.chunks]
    assert r1.corpus_checksum == r2.corpus_checksum

    # Duplicate passage coordinates cause duplicate chunk_id rejection
    base = load_licensed_corpus(DEFAULT_CORPUS_PATH).model_dump(mode="json")
    mutated = copy.deepcopy(base)
    mutated["passages"].append(copy.deepcopy(mutated["passages"][0]))
    with pytest.raises(CorpusIngestionError, match="Duplicate deterministic chunk_id"):
        LicensedCorpusManifest.ingest(mutated)


def test_retrieval_ranking_provenance_and_empty_results() -> None:
    """Default retriever excludes pending-licence sources; eval mode indexes all 12 chunks and handles EMPTY."""
    default_retriever = LicensedCorpusRetriever.from_default_corpus()
    assert default_retriever.includes_pending_licence_verification is False
    assert default_retriever.excluded_pending_source_ids == (
        "SRC-WP1-028",
        "SRC-WP1-052",
        "SRC-WP6-010",
    )
    assert len(default_retriever.chunks) == 3
    assert {c.source_id for c in default_retriever.chunks} == {"SRC-ADD-008"}

    pending_filter_res = default_retriever.retrieve(
        RetrievalQuery(
            query_text="DOAC versus LMWH recurrent VTE meta-analysis",
            metadata_filters={"source_id": "SRC-WP1-028"},
            config=RetrievalConfiguration(
                corpus_version=default_retriever.corpus_version,
                retrieval_method=RetrievalMethod.BM25,
                top_k=5,
            ),
        )
    )
    assert pending_filter_res.status == RetrievalStatus.EMPTY
    assert pending_filter_res.items == []

    retriever = LicensedCorpusRetriever.from_default_corpus(
        include_pending_licence_verification=True
    )
    assert isinstance(retriever, EvidenceRetriever)

    q_meta = RetrievalQuery(
        query_text="DOAC versus LMWH recurrent VTE meta-analysis CRNMB",
        case_id="SYNTH-M6-RANK",
        config=RetrievalConfiguration(
            corpus_version=retriever.corpus_version,
            retrieval_method=RetrievalMethod.BM25,
            top_k=3,
        ),
    )
    res = retriever.retrieve(q_meta)
    assert res.status == RetrievalStatus.SUCCESS
    assert res.executed is True
    assert 1 <= len(res.items) <= 3
    assert res.items[0].chunk.source_id == "SRC-WP1-028"
    assert res.items[0].rank == 1
    assert res.items[0].score > 0.0
    assert res.items[0].supports_claim_verified is False
    assert res.items[0].chunk.metadata["licence"] == "CC BY 4.0"
    assert res.items[0].chunk.metadata["licence_url"] == "https://creativecommons.org/licenses/by/4.0/"
    assert res.items[0].chunk.metadata["clinical_approved"] is False

    # Stopword-only and unrelated queries return explicit EMPTY without fabricating citations
    for query_text, filters in (
        ("the and for with", {}),
        ("tibial arthroplasty osteotomy implant", {}),
        ("DOAC CAT consensus", {"source_id": "SRC-CH-001"}),
        ("DOAC VTE", {"pathway": "unrelated_pathway"}),
    ):
        empty_res = retriever.retrieve(
            RetrievalQuery(
                query_text=query_text,
                metadata_filters=filters,
                config=RetrievalConfiguration(
                    corpus_version=retriever.corpus_version,
                    retrieval_method=RetrievalMethod.BM25,
                    top_k=5,
                ),
            )
        )
        assert empty_res.status == RetrievalStatus.EMPTY
        assert empty_res.executed is True
        assert empty_res.items == []


def test_malformed_evidence_and_runtime_safety_subclass_rejection() -> None:
    """Malformed corpus files/passages/queries fail closed; subclasses of LicensedCorpusRetriever rejected."""
    base = load_licensed_corpus(DEFAULT_CORPUS_PATH).model_dump(mode="json")
    bad_passage = copy.deepcopy(base)
    bad_passage["passages"][0]["text"] = "   "
    with pytest.raises(CorpusIngestionError):
        LicensedCorpusManifest.ingest(bad_passage)

    unknown_src = copy.deepcopy(base)
    unknown_src["passages"][0]["source_id"] = "SRC-UNKNOWN-999"
    with pytest.raises(CorpusIngestionError, match="unknown or excluded source_id"):
        LicensedCorpusManifest.ingest(unknown_src)

    retriever = LicensedCorpusRetriever.from_default_corpus()
    bad_query_res = retriever.retrieve({"not": "a-RetrievalQuery"})  # type: ignore[arg-type]
    assert bad_query_res.status == RetrievalStatus.FAILED
    assert bad_query_res.items == []

    class _SubclassedLicensedRetriever(LicensedCorpusRetriever):
        pass

    with pytest.raises(UnsafeConfigurationError):
        build_evaluation_orchestrator(
            settings=Settings(),
            retriever=_SubclassedLicensedRetriever(load_licensed_corpus()),
        )

    # Pending-licence corpus retriever is rejected from runtime orchestration even on exact class
    with pytest.raises(UnsafeConfigurationError, match="pending-licence"):
        build_evaluation_orchestrator(
            settings=Settings(),
            retriever=LicensedCorpusRetriever.from_default_corpus(
                include_pending_licence_verification=True
            ),
        )


def test_factory_translates_corpus_ingestion_error_to_unsafe_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Factory & HTTP /evaluations fail closed with UnsafeConfigurationError/503 if corpus fails load."""
    from app.config import get_settings

    def _corrupt_corpus(*_a: Any, **_kw: Any) -> Any:
        raise CorpusIngestionError("simulated missing/corrupt manifest")

    monkeypatch.setattr(LicensedCorpusRetriever, "from_default_corpus", _corrupt_corpus)
    with pytest.raises(UnsafeConfigurationError, match="Licensed corpus initialization failed"):
        build_evaluation_orchestrator(
            settings=Settings(enable_licensed_corpus_retrieval=True),
        )

    engine = _sqlite_engine()
    _, dep = _override_db(engine)
    app.dependency_overrides[get_db_session] = dep
    apply_test_auth_override(app)
    get_settings.cache_clear()
    monkeypatch.setenv("TC_ENABLE_LICENSED_CORPUS_RETRIEVAL", "true")
    get_settings.cache_clear()
    try:
        with TestClient(app) as client:
            resp = client.post(
                "/api/v1/evaluations",
                json={
                    "synthetic_case_id": "SYNTH-M6-CORRUPT-LOAD",
                    "synthetic_data_attestation": True,
                    "schema_version": "0.1.0-wp5",
                    "clinical_question_type": {"state": "known", "value": "acute_vte_treatment"},
                    "age_years": {"state": "known", "value": 63, "unit": "years"},
                    "adult_scope_status": {"state": "known", "value": "adult_candidate"},
                    "cancer_diagnosis_status": {"state": "known", "value": "confirmed"},
                    "cancer_activity_status": {"state": "known", "value": "active"},
                    "vte_diagnosis_status": {"state": "known", "value": "objectively_confirmed"},
                    "currently_receiving_anticoagulation": {"state": "known", "value": "no"},
                    "active_bleeding_status": {"state": "known", "value": "absent"},
                    "platelet_count_10e9_per_l": {"state": "known", "value": 195.0, "unit": "10^9/L"},
                    "pregnancy_status": {"state": "not_applicable"},
                },
            )
            assert resp.status_code == 503
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        engine.dispose()


def test_orchestration_and_persistence_compatibility_with_licensed_corpus(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Settings-driven factory wires verified-only corpus cleanly through API persistence & reconstruction."""
    from app.config import get_settings
    from app.rag import MockEvidenceRetriever

    # Default Settings keeps MockEvidenceRetriever (not_configured)
    default_orch = build_evaluation_orchestrator(settings=Settings())
    assert isinstance(default_orch._retriever, MockEvidenceRetriever)

    # Explicit TC_ENABLE_LICENSED_CORPUS_RETRIEVAL=true wires active verified-only LicensedCorpusRetriever
    get_settings.cache_clear()
    monkeypatch.setenv("TC_ENABLE_LICENSED_CORPUS_RETRIEVAL", "true")
    get_settings.cache_clear()

    engine = _sqlite_engine()
    _, dep = _override_db(engine)
    app.dependency_overrides[get_db_session] = dep
    apply_test_auth_override(app)

    payload = {
        "synthetic_case_id": "SYNTH-M6-ORCH-01",
        "synthetic_data_attestation": True,
        "schema_version": "0.1.0-wp5",
        "clinical_question_type": {"state": "known", "value": "acute_vte_treatment"},
        "age_years": {"state": "known", "value": 63, "unit": "years"},
        "adult_scope_status": {"state": "known", "value": "adult_candidate"},
        "cancer_diagnosis_status": {"state": "known", "value": "confirmed"},
        "cancer_activity_status": {"state": "known", "value": "active"},
        "vte_diagnosis_status": {"state": "known", "value": "objectively_confirmed"},
        "vte_event_context": {"state": "known", "value": "acute_initial"},
        "currently_receiving_anticoagulation": {"state": "known", "value": "no"},
        "active_bleeding_status": {"state": "known", "value": "absent"},
        "platelet_count_10e9_per_l": {"state": "known", "value": 195.0, "unit": "10^9/L"},
        "pregnancy_status": {"state": "not_applicable"},
        "hepatic_function_status": {"state": "unknown"},
    }
    try:
        with TestClient(app) as client:
            resp = client.post("/api/v1/evaluations", json=payload)
            assert resp.status_code == 200
            body = resp.json()
            assert body["disposition"] == PipelineDisposition.DEGRADED.value
            assert body["persistence_status"] == "persisted"
            assert body["retrieval_result"]["status"] == RetrievalStatus.SUCCESS.value
            assert body["retrieval_result"]["items"]
            # Pending sources are excluded; only verified_in_source_record SRC-ADD-008 is served
            assert all(
                item["chunk"]["source_id"] == "SRC-ADD-008"
                for item in body["retrieval_result"]["items"]
            )
            assert body["retrieval_result"]["items"][0]["supports_claim_verified"] is False
            assert body["treatment_recommendation_emitted"] is False
            assert body["clinical_safety_verified"] is False
            assert "hepatic_function_status" in body["unknown_fields_preserved"]
            assert "pregnancy_status" in body["not_applicable_fields_preserved"]

            complete_payload = dict(payload)
            complete_payload["synthetic_case_id"] = "SYNTH-M6-ORCH-02"
            complete_payload.pop("hepatic_function_status")
            resp_ok = client.post("/api/v1/evaluations", json=complete_payload)
            assert resp_ok.status_code == 200
            ok_body = resp_ok.json()
            assert ok_body["disposition"] == PipelineDisposition.COMPLETED_MOCK_ONLY.value
            assert ok_body["retrieval_result"]["status"] == RetrievalStatus.SUCCESS.value
            assert ok_body["retrieval_result"]["corpus_version"] == "m6-ccby4-v0.1.0"
            assert ok_body["retrieval_result"]["retrieval_method"] == "bm25"
            assert ok_body["versions"]["evidence_corpus"]["version_identifier"] == "m6-ccby4-v0.1.0"

            # REFUSED & BLOCKED_MISSING_DATA preserve m6 corpus version & method while skipped
            refused_payload = dict(complete_payload)
            refused_payload["synthetic_case_id"] = "SYNTH-M6-ORCH-REFUSED"
            refused_payload["clinical_question_type"] = {
                "state": "known",
                "value": "primary_prophylaxis",
            }
            resp_refused = client.post("/api/v1/evaluations", json=refused_payload)
            assert resp_refused.status_code == 200
            refused_body = resp_refused.json()
            assert refused_body["disposition"] == PipelineDisposition.REFUSED.value
            assert refused_body["retrieval_result"]["status"] == RetrievalStatus.SKIPPED.value
            assert refused_body["retrieval_result"]["executed"] is False
            assert refused_body["retrieval_result"]["items"] == []
            assert refused_body["retrieval_result"]["corpus_version"] == "m6-ccby4-v0.1.0"
            assert refused_body["retrieval_result"]["retrieval_method"] == "bm25"
            assert (
                refused_body["versions"]["evidence_corpus"]["version_identifier"]
                == "m6-ccby4-v0.1.0"
            )

            blocked_payload = dict(complete_payload)
            blocked_payload["synthetic_case_id"] = "SYNTH-M6-ORCH-BLOCKED"
            blocked_payload["active_bleeding_status"] = {"state": "unknown"}
            resp_blocked = client.post("/api/v1/evaluations", json=blocked_payload)
            assert resp_blocked.status_code == 200
            blocked_body = resp_blocked.json()
            assert blocked_body["disposition"] == PipelineDisposition.BLOCKED_MISSING_DATA.value
            assert blocked_body["retrieval_result"]["status"] == RetrievalStatus.SKIPPED.value
            assert blocked_body["retrieval_result"]["executed"] is False
            assert blocked_body["retrieval_result"]["items"] == []
            assert blocked_body["retrieval_result"]["corpus_version"] == "m6-ccby4-v0.1.0"
            assert blocked_body["retrieval_result"]["retrieval_method"] == "bm25"
            assert (
                blocked_body["versions"]["evidence_corpus"]["version_identifier"]
                == "m6-ccby4-v0.1.0"
            )

            rec = client.get(f"/api/v1/evaluations/{body['audit_event_id']}")
            assert rec.status_code == 200
            rec_body = rec.json()
            assert rec_body["integrity_verified"] is True
            assert rec_body["reconstructed_without_reexecution"] is True
            provenance_item = rec_body["snapshot"]["retrieval_provenance"]["items"][0]
            assert provenance_item["source_id"] == "SRC-ADD-008"
            assert provenance_item["licence_verification_status"] == "verified_in_source_record"
            assert provenance_item["title"]
            assert provenance_item["authors"]
            assert provenance_item["source_url"]
            assert provenance_item["licence"] == "CC BY 4.0"
            assert provenance_item["licence_url"] == "https://creativecommons.org/licenses/by/4.0/"
            assert provenance_item["excerpt_type"] == "derived_summary"
            assert provenance_item["modification_status"] == "modified_derived_summary"
            assert provenance_item["modification_notice"]
            assert "https://creativecommons.org/licenses/by/4.0/" in provenance_item["citation"]
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        engine.dispose()


def test_provenance_consistency_and_allowlist_attribution_enforcement() -> None:
    """Fail closed on contradictory inspection scope, modification metadata, or arbitrary allowlist keys."""
    from app.audit import MetadataAllowlistError, validate_allowlisted_metadata

    base = load_licensed_corpus(DEFAULT_CORPUS_PATH).model_dump(mode="json")

    # 1. Abstract-only source cannot claim full-text retrieval or access date
    bad_abstract = copy.deepcopy(base)
    bad_abstract["sources"][1]["full_text_retrieved"] = True
    with pytest.raises(CorpusIngestionError, match="abstract_only"):
        LicensedCorpusManifest.ingest(bad_abstract)

    # 2. Abstract-only source cannot host a passage marked full_text_reviewed
    bad_passage_scope = copy.deepcopy(base)
    for passage in bad_passage_scope["passages"]:
        if passage["source_id"] == "SRC-WP1-028":
            passage["source_inspection_scope"] = "full_text_reviewed"
            break
    with pytest.raises(CorpusIngestionError, match="disagrees with source"):
        LicensedCorpusManifest.ingest(bad_passage_scope)

    # 3. Derived summary cannot omit adaptation wording or falsely claim verbatim
    bad_mod = copy.deepcopy(base)
    bad_mod["passages"][0]["modification_notice"] = "Copied text from article."
    with pytest.raises(CorpusIngestionError, match="modification_notice"):
        LicensedCorpusManifest.ingest(bad_mod)

    bad_verbatim = copy.deepcopy(base)
    bad_verbatim["passages"][0]["modification_notice"] = "Derived verbatim quote from article."
    with pytest.raises(CorpusIngestionError, match="verbatim"):
        LicensedCorpusManifest.ingest(bad_verbatim)

    # 4. Retriever fails closed if runtime chunk lacks modification/licence attribution fields
    retriever = LicensedCorpusRetriever.from_default_corpus()
    retriever._chunks[0].metadata.pop("modification_notice")
    failed_res = retriever.retrieve(
        RetrievalQuery(
            query_text="DOAC CAT consensus bleeding",
            config=RetrievalConfiguration(
                corpus_version=retriever.corpus_version,
                retrieval_method=RetrievalMethod.BM25,
                top_k=5,
            ),
        )
    )
    assert failed_res.status == RetrievalStatus.FAILED
    assert failed_res.items == []

    # 5. Historical snapshot allowlist rejects arbitrary keys & PHI markers inside provenance items
    orch = build_evaluation_orchestrator(
        settings=Settings(),
        retriever=LicensedCorpusRetriever.from_default_corpus(),
    )
    pkg = orch.evaluate(
        {
            "synthetic_case_id": "SYNTH-M6-ALLOW-01",
            "synthetic_data_attestation": True,
            "schema_version": "0.1.0-wp5",
            "clinical_question_type": {"state": "known", "value": "acute_vte_treatment"},
            "age_years": {"state": "known", "value": 61, "unit": "years"},
            "adult_scope_status": {"state": "known", "value": "adult_candidate"},
            "cancer_diagnosis_status": {"state": "known", "value": "confirmed"},
            "cancer_activity_status": {"state": "known", "value": "active"},
            "vte_diagnosis_status": {"state": "known", "value": "objectively_confirmed"},
            "vte_event_context": {"state": "known", "value": "acute_initial"},
            "currently_receiving_anticoagulation": {"state": "known", "value": "no"},
            "active_bleeding_status": {"state": "known", "value": "absent"},
            "platelet_count_10e9_per_l": {"state": "known", "value": 180.0, "unit": "10^9/L"},
            "pregnancy_status": {"state": "not_applicable"},
        }
    )
    snap = copy.deepcopy(pkg.audit_bundle.audit_event_input.structured_metadata)
    validate_allowlisted_metadata(snap)

    bad_extra = copy.deepcopy(snap)
    bad_extra["retrieval_provenance"]["items"][0]["arbitrary_extra_field"] = "blocked"
    with pytest.raises(MetadataAllowlistError):
        validate_allowlisted_metadata(bad_extra)

    bad_phi = copy.deepcopy(snap)
    bad_phi["retrieval_provenance"]["items"][0]["modification_notice"] = "Patient MRN-12345 summary"
    with pytest.raises(MetadataAllowlistError):
        validate_allowlisted_metadata(bad_phi)


def test_retrieval_mini_evaluation_metrics_and_invariants() -> None:
    """M6 synthetic retrieval mini-evaluation verifies relevance, traceability, and rejection."""
    report = run_retrieval_mini_evaluation()
    assert report.total_sources == 4
    assert report.total_chunks == 12
    assert report.verified_only_chunks_count == 3
    assert report.pending_sources_excluded_by_default is True
    assert report.positive_queries_count == 6
    assert report.empty_queries_count == 3
    assert report.positive_queries_hit_rate == 1.0
    assert report.empty_query_handling_rate == 1.0
    assert report.citation_traceability_rate == 1.0
    assert report.metadata_completeness_rate == 1.0
    assert report.unlicensed_rejection_verified is True
    assert report.clinical_accuracy_evaluated is False
    assert report.clinical_safety_verified is False
