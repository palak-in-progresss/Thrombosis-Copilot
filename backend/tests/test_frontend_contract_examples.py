"""Validate JSON payloads documented in docs/frontend_api_contract.md against live FastAPI routes."""

from collections.abc import Iterator
import json
import re

from fastapi.testclient import TestClient
import pytest
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.config import REPO_ROOT, get_settings
from app.db import Base, create_db_engine, create_session_factory, get_db_session
from app.main import app
from tests.auth_helpers import apply_test_auth_override


def _extract_contract_json_blocks() -> list[dict]:
    contract_path = REPO_ROOT / "docs" / "frontend_api_contract.md"
    markdown = contract_path.read_text(encoding="utf-8")
    blocks = re.findall(r"```json\s*(\{.*?\})\s*```", markdown, flags=re.DOTALL)
    return [json.loads(block) for block in blocks]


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

    return _dep


def test_frontend_api_contract_example_requests_match_live_api(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Every JSON request example in docs/frontend_api_contract.md executes cleanly against live routes."""
    blocks = _extract_contract_json_blocks()
    case_requests = [b for b in blocks if "synthetic_case_id" in b]
    assert len(case_requests) == 3

    get_settings.cache_clear()
    monkeypatch.setenv("TC_ENABLE_LICENSED_CORPUS_RETRIEVAL", "true")
    get_settings.cache_clear()

    engine = _sqlite_engine()
    app.dependency_overrides[get_db_session] = _override_db(engine)
    apply_test_auth_override(app)

    expected_dispositions = {
        "SYNTH-DEMO-COMPLETE-01": "completed_mock_only",
        "SYNTH-DEMO-BLOCKED-01": "blocked_missing_data",
        "SYNTH-DEMO-REFUSED-01": "refused",
    }

    try:
        with TestClient(app) as client:
            for req_payload in case_requests:
                case_id = req_payload["synthetic_case_id"]
                resp = client.post("/api/v1/evaluations", json=req_payload)
                assert resp.status_code == 200
                body = resp.json()
                assert body["disposition"] == expected_dispositions[case_id]
                assert body["clinical_safety_verified"] is False
                assert body["treatment_recommendation_emitted"] is False
                assert body["human_review_status"] == "pending_clinician_review"

                if case_id == "SYNTH-DEMO-COMPLETE-01":
                    assert body["retrieval_result"]["status"] == "success"
                    assert all(
                        it["chunk"]["source_id"] == "SRC-ADD-008"
                        for it in body["retrieval_result"]["items"]
                    )
                    rec = client.get(f"/api/v1/evaluations/{body['audit_event_id']}")
                    assert rec.status_code == 200
                    assert rec.json()["integrity_verified"] is True

                    case_meta = client.get(f"/api/v1/cases/{case_id}")
                    assert case_meta.status_code == 200
                    assert case_meta.json()["audit_event_count"] == 1

                    case_hist = client.get(f"/api/v1/cases/{case_id}/audit")
                    assert case_hist.status_code == 200
                    assert case_hist.json()["integrity_verified_all"] is True

            # Verify Example D derived degraded variant cleanly
            degraded_payload = {
                **case_requests[0],
                "synthetic_case_id": "SYNTH-DEMO-DEGRADED-01",
                "hepatic_function_status": {"state": "unknown"},
            }
            resp_deg = client.post("/api/v1/evaluations", json=degraded_payload)
            assert resp_deg.status_code == 200
            deg_body = resp_deg.json()
            assert deg_body["disposition"] == "degraded"
            assert "hepatic_function_status" in deg_body["unknown_fields_preserved"]
    finally:
        app.dependency_overrides.clear()
        get_settings.cache_clear()
        engine.dispose()
