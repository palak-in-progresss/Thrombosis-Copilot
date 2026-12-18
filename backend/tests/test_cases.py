"""Deterministic unit and API tests for WP5 synthetic intake and walking skeleton."""

from collections.abc import Iterator
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from typing import Any

from fastapi.testclient import TestClient
import pytest

from app.audit.metadata import build_case_audit_metadata, canonical_sha256
from app.main import app
from tests.auth_helpers import apply_test_auth_override
from app.rag.placeholder import run_mock_retrieval
from app.rules.placeholder import run_mock_rules
from app.rules.scope import assess_structural_scope, summarize_missing_and_states
from app.schemas.case import SyntheticCaseRequest


@pytest.fixture
def client() -> Iterator[TestClient]:
    """Yield a context-managed TestClient."""
    apply_test_auth_override(app)
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


def _base_valid_payload() -> dict[str, Any]:
    """Return a minimal valid synthetic case payload without clinical rules assumptions."""
    return {
        "synthetic_case_id": "SYNTH-TC-0001",
        "synthetic_data_attestation": True,
        "schema_version": "0.1.0-wp5",
        "clinical_question_type": {
            "state": "known",
            "value": "acute_vte_treatment",
        },
        "age_years": {
            "state": "known",
            "value": 64,
            "unit": "years",
        },
        "adult_scope_status": {
            "state": "known",
            "value": "adult_candidate",
        },
        "cancer_diagnosis_status": {
            "state": "known",
            "value": "confirmed",
        },
        "cancer_activity_status": {
            "state": "known",
            "value": "active",
        },
        "vte_diagnosis_status": {
            "state": "known",
            "value": "objectively_confirmed",
        },
        "vte_event_context": {
            "state": "known",
            "value": "acute_initial",
        },
        "currently_receiving_anticoagulation": {
            "state": "known",
            "value": "no",
        },
        "active_bleeding_status": {
            "state": "known",
            "value": "absent",
        },
        "platelet_count_10e9_per_l": {
            "state": "known",
            "value": 210.0,
            "unit": "10^9/L",
        },
        "pregnancy_status": {
            "state": "known",
            "value": "not_pregnant",
        },
    }


def test_valid_synthetic_request_walking_skeleton(client: TestClient) -> None:
    """Valid synthetic payload passes validation, mock interfaces, and emits audit metadata."""
    payload = _base_valid_payload()
    response = client.post("/api/v1/cases/evaluate", json=payload)
    assert response.status_code == 200
    body = response.json()

    assert body["case_id"] == "SYNTH-TC-0001"
    assert body["processing_status"] == "completed_mock_evaluation"
    assert body["scope_status"] == "provisional_in_scope_pending_rules"
    assert body["human_review_status"] == "pending_clinician_review"
    assert body["treatment_recommendation_emitted"] is False
    assert "not intended for clinical use" in body["research_notice"].lower()

    # Never emit clinical recommendation keys
    for forbidden_key in ("recommended_agent", "recommended_dose", "regimen", "prescription"):
        assert forbidden_key not in body

    # Mock rules never approve clinical safety
    rules = body["mock_rules"]
    assert rules["status"] == "not_configured"
    assert rules["rules_loaded"] is False
    assert rules["clinical_rules_executed"] is False
    assert rules["clinical_safety_status"] == "not_evaluated"
    assert "safe" not in rules["clinical_safety_status"].lower()

    # Mock retrieval never fabricates citations
    retrieval = body["mock_retrieval"]
    assert retrieval["status"] == "not_configured"
    assert retrieval["retrieval_executed"] is False
    assert retrieval["evidence_references"] == []

    # Missing vs omitted separation preserved
    summary = body["missing_unknown_summary"]
    assert "active_bleeding_status" in summary["known_fields"]
    assert summary["unknown_fields"] == []
    assert summary["not_applicable_fields"] == []
    assert "concurrent_medications" in summary["omitted_optional_fields"]
    assert summary["lab_staleness_status"] == "not_evaluated_policy_pending_wp7"


def test_unknown_values_preserved_without_normal_imputation(client: TestClient) -> None:
    """Explicit state='unknown' inputs stay unknown and block silent clearance."""
    payload = _base_valid_payload()
    payload["active_bleeding_status"] = {"state": "unknown"}
    payload["platelet_count_10e9_per_l"] = {"state": "unknown"}
    payload["concurrent_medications"] = {"state": "unknown"}

    response = client.post("/api/v1/cases/evaluate", json=payload)
    assert response.status_code == 200
    body = response.json()

    assert body["processing_status"] == "completed_mock_evaluation_with_missing_data"
    summary = body["missing_unknown_summary"]
    assert set(summary["unknown_fields"]) == {
        "active_bleeding_status",
        "platelet_count_10e9_per_l",
        "concurrent_medications",
    }
    assert "concurrent_medications" not in summary["omitted_optional_fields"]
    assert body["mock_rules"]["clinical_safety_status"] == "not_evaluated"


def test_not_applicable_values_and_score_guard_preserved(client: TestClient) -> None:
    """Explicit pregnancy not_applicable state and Khorana non-applicability guard are preserved."""
    payload = _base_valid_payload()
    payload["pregnancy_status"] = {"state": "not_applicable"}
    payload["external_risk_score_supplied"] = {"state": "known", "value": "khorana"}

    response = client.post("/api/v1/cases/evaluate", json=payload)
    assert response.status_code == 200
    body = response.json()

    summary = body["missing_unknown_summary"]
    assert summary["not_applicable_fields"] == ["pregnancy_status"]
    assert len(summary["non_applicable_scores_flagged"]) == 1
    assert "WP4-NA-001" in summary["non_applicable_scores_flagged"][0]
    assert "khorana" in summary["non_applicable_scores_flagged"][0]


@pytest.mark.parametrize(
    "missing_key",
    [
        "synthetic_case_id",
        "synthetic_data_attestation",
        "active_bleeding_status",
        "platelet_count_10e9_per_l",
        "pregnancy_status",
    ],
)
def test_missing_required_structural_fields_rejected(
    client: TestClient, missing_key: str
) -> None:
    """Omitting required structural or core intake keys fails validation cleanly (422)."""
    payload = _base_valid_payload()
    del payload[missing_key]
    response = client.post("/api/v1/cases/evaluate", json=payload)
    assert response.status_code == 422


def test_invalid_inputs_rejected_strictly(client: TestClient) -> None:
    """Malformed inputs, wrong units, disallowed not_applicable, and PHI markers fail with 422."""
    # 1. Attestation false
    p1 = _base_valid_payload()
    p1["synthetic_data_attestation"] = False
    assert client.post("/api/v1/cases/evaluate", json=p1).status_code == 422

    # 2. PHI-like marker or whitespace in synthetic_case_id
    p2 = _base_valid_payload()
    p2["synthetic_case_id"] = "MRN-12345"
    assert client.post("/api/v1/cases/evaluate", json=p2).status_code == 422

    p2b = _base_valid_payload()
    p2b["synthetic_case_id"] = "case with space"
    assert client.post("/api/v1/cases/evaluate", json=p2b).status_code == 422

    # 3. Wrong numeric unit
    p3 = _base_valid_payload()
    p3["platelet_count_10e9_per_l"] = {"state": "known", "value": 200, "unit": "cells/uL"}
    assert client.post("/api/v1/cases/evaluate", json=p3).status_code == 422

    # 4. Boolean coercion blocked on numeric fields
    p4 = _base_valid_payload()
    p4["age_years"] = {"state": "known", "value": True, "unit": "years"}
    assert client.post("/api/v1/cases/evaluate", json=p4).status_code == 422

    # 5. not_applicable rejected on universal clinical fields (bleeding / platelets)
    p5 = _base_valid_payload()
    p5["active_bleeding_status"] = {"state": "not_applicable"}
    assert client.post("/api/v1/cases/evaluate", json=p5).status_code == 422

    p5b = _base_valid_payload()
    p5b["platelet_count_10e9_per_l"] = {"state": "not_applicable"}
    assert client.post("/api/v1/cases/evaluate", json=p5b).status_code == 422

    # 6. state/value mismatch
    p6 = _base_valid_payload()
    p6["pregnancy_status"] = {"state": "unknown", "value": "not_pregnant"}
    assert client.post("/api/v1/cases/evaluate", json=p6).status_code == 422

    p6b = _base_valid_payload()
    p6b["active_bleeding_status"] = {"state": "known", "value": None}
    assert client.post("/api/v1/cases/evaluate", json=p6b).status_code == 422

    # 7. Empty concurrent_medications without confirmed_complete completeness
    p7 = _base_valid_payload()
    p7["concurrent_medications"] = {"state": "known", "value": []}
    assert client.post("/api/v1/cases/evaluate", json=p7).status_code == 422

    # 8. Extra unknown field forbidden
    p8 = _base_valid_payload()
    p8["unexpected_clinical_rule"] = "override"
    assert client.post("/api/v1/cases/evaluate", json=p8).status_code == 422


def test_provisional_out_of_scope_and_unresolved_overlap_routing(client: TestClient) -> None:
    """Prophylaxis exits as provisional out-of-scope; Topic 2/4 overlaps stay unresolved."""
    prophylaxis_payload = _base_valid_payload()
    prophylaxis_payload["clinical_question_type"] = {
        "state": "known",
        "value": "primary_prophylaxis",
    }
    res_p = client.post("/api/v1/cases/evaluate", json=prophylaxis_payload)
    assert res_p.status_code == 200
    assert res_p.json()["scope_status"] == "provisional_out_of_scope_signal"
    assert res_p.json()["processing_status"] == "out_of_scope_provisional"

    overlap_payload = _base_valid_payload()
    overlap_payload["concurrent_arterial_or_af_overlap"] = {
        "state": "known",
        "value": "atrial_fibrillation",
    }
    res_o = client.post("/api/v1/cases/evaluate", json=overlap_payload)
    assert res_o.status_code == 200
    assert res_o.json()["scope_status"] == "provisional_scope_unresolved_clinician_review"


def test_cross_field_contradictions_flagged_deterministically(client: TestClient) -> None:
    """Contradictory clinical assertions are flagged without dropping audit metadata."""
    payload = _base_valid_payload()
    payload["active_bleeding_status"] = {"state": "known", "value": "absent"}
    payload["suspected_intracranial_haemorrhage"] = {
        "state": "known",
        "value": "active_or_suspected",
    }

    response = client.post("/api/v1/cases/evaluate", json=payload)
    assert response.status_code == 200
    body = response.json()
    assert body["processing_status"] == "completed_mock_evaluation_with_contradictions"
    assert len(body["missing_unknown_summary"]["contradictions_detected"]) == 1
    assert "suspected_intracranial_haemorrhage" in body["missing_unknown_summary"]["contradictions_detected"][0]


def test_audit_metadata_and_deterministic_canonical_hashes(client: TestClient) -> None:
    """Identical payloads produce identical SHA-256 input/response hashes across runs."""
    payload = _base_valid_payload()
    payload_copy = deepcopy(payload)

    res1 = client.post("/api/v1/cases/evaluate", json=payload)
    res2 = client.post("/api/v1/cases/evaluate", json=payload_copy)
    assert res1.status_code == 200 and res2.status_code == 200

    audit1 = res1.json()["audit_metadata"]
    audit2 = res2.json()["audit_metadata"]

    for key in (
        "synthetic_case_id",
        "request_timestamp",
        "input_snapshot_hash",
        "schema_version",
        "app_version",
        "rules_version_placeholder",
        "retrieval_version_placeholder",
        "response_hash",
        "processing_status",
        "raw_payload_logged",
    ):
        assert key in audit1

    assert audit1["raw_payload_logged"] is False
    assert len(audit1["input_snapshot_hash"]) == 64
    assert len(audit1["response_hash"]) == 64
    assert audit1["input_snapshot_hash"] == audit2["input_snapshot_hash"]
    assert audit1["response_hash"] == audit2["response_hash"]

    # Mutating one input field must change both hashes
    modified = deepcopy(payload)
    modified["age_years"]["value"] = 65
    res3 = client.post("/api/v1/cases/evaluate", json=modified)
    assert res3.status_code == 200
    audit3 = res3.json()["audit_metadata"]
    assert audit3["input_snapshot_hash"] != audit1["input_snapshot_hash"]
    assert audit3["response_hash"] != audit1["response_hash"]

    # Canonical helper itself must be order-independent for dict keys
    assert canonical_sha256({"b": 2, "a": 1}) == canonical_sha256({"a": 1, "b": 2})

    # Reversed top-level & nested key order + equivalent UTC offset timestamps -> identical hashes
    reordered = {
        "pregnancy_status": {"value": "not_pregnant", "state": "known"},
        "platelet_count_10e9_per_l": {"unit": "10^9/L", "value": 210.0, "state": "known"},
        "active_bleeding_status": {"value": "absent", "state": "known"},
        "currently_receiving_anticoagulation": {"value": "no", "state": "known"},
        "vte_event_context": {"value": "acute_initial", "state": "known"},
        "vte_diagnosis_status": {"value": "objectively_confirmed", "state": "known"},
        "cancer_activity_status": {"value": "active", "state": "known"},
        "cancer_diagnosis_status": {"value": "confirmed", "state": "known"},
        "adult_scope_status": {"value": "adult_candidate", "state": "known"},
        "age_years": {"unit": "years", "value": 64, "state": "known"},
        "clinical_question_type": {"value": "acute_vte_treatment", "state": "known"},
        "schema_version": "0.1.0-wp5",
        "synthetic_data_attestation": True,
        "synthetic_case_id": "SYNTH-TC-0001",
    }
    res_reordered = client.post("/api/v1/cases/evaluate", json=reordered)
    assert res_reordered.status_code == 200
    assert res_reordered.json()["audit_metadata"]["input_snapshot_hash"] == audit1["input_snapshot_hash"]
    assert res_reordered.json()["audit_metadata"]["response_hash"] == audit1["response_hash"]

    p_z = deepcopy(payload)
    p_z["case_provenance"] = {"recorded_at": "2026-12-17T16:00:00Z"}
    p_off = deepcopy(payload)
    p_off["case_provenance"] = {"recorded_at": "2026-12-17T16:00:00+00:00"}
    r_z = client.post("/api/v1/cases/evaluate", json=p_z)
    r_off = client.post("/api/v1/cases/evaluate", json=p_off)
    assert r_z.status_code == 200 and r_off.status_code == 200
    assert r_z.json()["audit_metadata"]["input_snapshot_hash"] == r_off.json()["audit_metadata"]["input_snapshot_hash"]
    assert r_z.json()["audit_metadata"]["response_hash"] == r_off.json()["audit_metadata"]["response_hash"]

    # Request timestamp variation must not change input_snapshot_hash or response_hash
    req_obj = SyntheticCaseRequest(**payload)
    summary = summarize_missing_and_states(req_obj)
    scope_st, scope_rsn, proc_st = assess_structural_scope(req_obj, summary)
    t1 = datetime(2026, 12, 17, 10, 0, tzinfo=UTC)
    t2 = t1 + timedelta(hours=5)
    a1 = build_case_audit_metadata(
        request=req_obj,
        app_version="0.1.0",
        processing_status=proc_st,
        scope_status=scope_st,
        scope_reasons=scope_rsn,
        missing_unknown_summary=summary,
        mock_rules=run_mock_rules(req_obj),
        mock_retrieval=run_mock_retrieval(req_obj),
        human_review_status="pending_clinician_review",
        research_notice="Research prototype only.",
        request_timestamp=t1,
    )
    a2 = build_case_audit_metadata(
        request=req_obj,
        app_version="0.1.0",
        processing_status=proc_st,
        scope_status=scope_st,
        scope_reasons=scope_rsn,
        missing_unknown_summary=summary,
        mock_rules=run_mock_rules(req_obj),
        mock_retrieval=run_mock_retrieval(req_obj),
        human_review_status="pending_clinician_review",
        research_notice="Research prototype only.",
        request_timestamp=t2,
    )
    assert a1.input_snapshot_hash == a2.input_snapshot_hash
    assert a1.response_hash == a2.response_hash
