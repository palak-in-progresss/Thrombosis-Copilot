# Thrombosis Copilot — Phase 2B.1 Stage B Technical Design (`M2`–`M5`)

**Document Status:** `DESIGN ONLY — PENDING USER APPROVAL BEFORE IMPLEMENTATION`  
**Date:** `18 December 2026`  
**Baseline Commit:** `1081fea6f52d7e9ce7e42b1cde10734c545de90e` (`Phase 2B.1 Stage A PASS`, CI Run `50129791507`)  
**Scope:** Milestones `M2` (End-to-End Pipeline & Status Taxonomy), `M3` (Failure-Injection & Fail-Closed Testing), `M4` (Persistent Audit Trail & Reconstruction), and `M5` (Configuration, Readiness, Deployment Contract & Clean-Checkout Setup)  
**Core Architectural Principle:** *"The LLM explains, the rules engine decides, and the system refuses when it cannot do either safely."*

> **Strict Non-Clinical Boundary:** Stage B implements a **persistence-backed non-clinical mock pipeline** using synthetic data only. It introduces zero clinical eligibility rules, dosing logic, external LLM network calls, or clinical safety claims, and leaves `Phase 2B.2` (`M6`–`M8`) and `Original Phases 3–10` unstarted.

---

## 1. Proposed Architecture and Data Flow

### Current Gap
`POST /api/v1/cases/evaluate` (`backend/app/api/cases.py`) currently calls WP5 placeholder functions (`run_mock_rules`, `run_mock_retrieval`) and returns `SyntheticCaseEvaluationResponse` without invoking `CaseEvaluationOrchestrator`, enforcing `TC_ENABLE_*` safety flags, persisting to PostgreSQL, or supporting audit reconstruction.

### Stage B Target Flow

```text
Client (Synthetic Case JSON)
   │
   ▼
FastAPI Route Layer (app/api/cases.py & app/api/evaluations.py)
   │  ├─ Validates SyntheticCaseRequest (known / unknown / not_applicable + synthetic attestation + PHI regex check)
   │  └─ Resolves RuntimePipelineContainer via DI factory (app/orchestration/factory.py)
   │       └─ Enforces TC_ENABLE_* safety gates BEFORE executing components (fail-closed -> HTTP 503)
   ▼
CaseEvaluationOrchestrator.evaluate(request)  [app/orchestration/orchestrator.py]
   ├─ 1. Structural Scope & Missingness     -> app/rules/scope.py (reused)
   ├─ 2. RulesEngine Protocol               -> MockRulesEngine / configured RulesEngine
   ├─ 3. EvidenceRetriever Protocol         -> MockEvidenceRetriever / configured EvidenceRetriever
   ├─ 4. LLMProvider Protocol               -> MockLLMProvider / configured LLMProvider
   ├─ 5. ClaimVerifier Protocol             -> MockClaimVerifier + citation/fabrication checks
   ├─ 6. PipelineDisposition Mapper         -> computes top-level disposition from Scope + ComponentStatuses + Citations
   └─ 7. SanitizedSnapshot + SHA-256 hashes -> OrchestratedAuditBundle (zero raw PHI keys)
   │
   ▼
Persistence & Transaction Boundary (app/audit/persistence.py + AppendOnlyAuditService)
   └─ Single ACID managed_transaction / transaction_scope:
        ├─ 1. Idempotent ensure_component_versions() -> detects revision_or_checksum drift (fails closed on mismatch)
        ├─ 2. get_or_create_synthetic_case()         -> handles initial & repeated evaluations cleanly
        └─ 3. append_event()                         -> immutable AuditEventRecord w/ canonical hashes + sanitized reconstruction snapshot
   │
   ▼
HTTP Response (persistent event UUID + canonical hashes + explicit safety/mock disclaimers)
   │
   ▼
Audit Reconstruction Read Path (GET /api/v1/evaluations/{audit_event_id}, GET /api/v1/cases/{synthetic_case_id}/audit)
   └─ Reads strictly from PostgreSQL -> recomputes canonical SHA-256 digests -> flags hash/version mismatch explicitly
```

---

## 2. Exact Files to Modify or Create (Upon Approval)

### Modify
1. `backend/app/orchestration/orchestrator.py` — Add `PipelineDisposition` enum, disposition resolver, multi-claim/citation-fabrication checks (explicitly refusing fabricated citations on `EMPTY`/`FAILED` retrieval), `evaluate_and_persist(...)` helper or clean bundle snapshot builder, and pre-flight runtime safety-flag validation.
2. `backend/app/audit/service.py` — Add `ensure_component_version()` (idempotent lookup + checksum-mismatch error), `get_or_create_case()` / repeated-evaluation handling, `get_case_by_synthetic_id()`, and `AuditReconstructionService` (reconstruct evaluation + verify `input_hash`, `output_hash`, and registered component versions without mutating rows).
3. `backend/app/db/session.py` — Optional `TC_REQUIRE_PGVECTOR=true` check inside `check_database_readiness()` verifying `pg_extension` contains `'vector'` alongside Alembic heads; helper to map SQLAlchemy/persistence failures to clean `503`/error responses without credential leakage.
4. `backend/app/api/cases.py` — Preserve `POST /api/v1/cases/evaluate` contract compatibility (or configurable additive persistence hook when `TC_DATABASE_URL` is configured; see Design Decision D1) and expose/wire orchestrator dependency provider cleanly.
5. `backend/app/main.py` — Register new router (`app/api/evaluations.py`) and any Stage B domain error handlers (`UnsafeConfigurationError`, `VersionMismatchError`, `AuditReconstructionError`).
6. `backend/tests/test_interfaces_and_orchestration.py`, `backend/tests/test_database_and_audit.py`, `backend/tests/test_cases.py`, `backend/tests/test_health.py`, `backend/tests/test_postgres_integration.py` — Add unit, failure-injection, fail-closed, reconstruction, API, and PostgreSQL integration tests.
7. `docs/deployment_contract.md` — Update clean-checkout verification notes (`TC_TEST_DATABASE_URL` usage vs local skips) and new GET endpoints.
8. `README.md` — Refresh setup commands (`alembic upgrade head`, `.env.example`, `/ready`, orchestrated/audit endpoints) while preserving prominent non-clinical mock notices.

### Create
1. `backend/app/orchestration/factory.py` — Settings-driven DI provider builder + fail-closed `assert_runtime_safety_gates(settings, components)` guard.
2. `backend/app/api/evaluations.py` — Persisted orchestrated evaluation & read-only reconstruction endpoints (`POST /api/v1/evaluations`, `GET /api/v1/evaluations/{audit_event_id}`, `GET /api/v1/cases/{synthetic_case_id}`, `GET /api/v1/cases/{synthetic_case_id}/audit`).
3. `backend/app/schemas/reconstruction.py` *(or extend `backend/app/schemas/versions.py` / `audit`)* — Pydantic v2 DTOs for persisted evaluation response, reconstruction report, hash integrity verification (`input_hash_valid`, `output_snapshot_valid`, `version_consistency_status`), and repeated-evaluation timeline.
4. `docs/phase2/phase2b1_failure_injection_matrix.csv` — Formal test traceability matrix covering every fault injection case, expected top-level disposition, expected audit behaviour, and automated test ID.
5. `backend/tests/test_stage_b_failure_injection_and_reconstruction.py` — Dedicated M3/M4 failure-injection, determinism, and DB reconstruction test suite.

*(Note: No Alembic schema migration is required for Stage B unless Decision D2 selects a new column over `audit_events.structured_metadata`; the existing `0001_initial_phase2a1_foundation.py` `JSONB` `structured_metadata` column + `audit_events` FKs were specifically designed to support Stage B non-PHI snapshots without breaking Phase 2A.1 migrations.)*

---

## 3. Unified Status Taxonomy & Transition Table (`M2`)

Separate **technical execution state** from **clinical safety/validation** at every layer:

### Top-Level `PipelineDisposition` (Technical State Machine)

| Top-Level Disposition | Trigger Condition(s) | `treatment_recommendation_emitted` | `clinical_safety_verified` | Audit Persistence Outcome |
|---|---|---|---|---|
| `completed_mock_only` *(mapped cleanly to Stage B `completed` role)* | All configured mock components succeed (or `not_configured` placeholders under `TC_ENABLE_MOCK_PIPELINE_ONLY=true`), `scope_status = provisional_in_scope_pending_rules`, zero missing critical structural data, zero errors, zero fabricated citations. | `False` | `False` | Persisted (`SyntheticCaseRecord` + `AuditEventRecord` + `ComponentVersionRecord[]`). |
| `blocked_missing_data` | `scope_status == INSUFFICIENT_DATA` (`missing_unknown_summary.unknown_fields` contains required intake gates such as `active_bleeding_status` or `platelet_count_10e9_per_l`), or `rules_status == INSUFFICIENT_DATA`. | `False` | `False` | Persisted with explicit list of missing/unknown fields preserved; downstream explanation marked withheld/insufficient. |
| `refused` | `scope_status == PROVISIONAL_OUT_OF_SCOPE_SIGNAL`, OR **citation fabrication / unsupported-output gate triggered** (LLM emits invalid JSON or cites chunk IDs absent from `retrieval_result.items` on `EMPTY`/`FAILED` retrieval), OR runtime `TC_ENABLE_*` safety gate rejects unsafe component injection. | `False` | `False` | Persisted if case request was valid (or HTTP `503` if pre-flight config gate rejected startup/request). |
| `degraded` | Non-fatal partial failure or unresolved scope: `scope_status == PROVISIONAL_UNRESOLVED_CLINICIAN_REVIEW`, OR retrieval `EMPTY`/`PARTIAL`/`FAILED` while request itself was valid and safe fallback withheld citations, OR `llm_status in {FAILED, TIMEOUT}` with non-clinical structural summary preserved, OR `verification_status in {"partial", "failed"}` with explicit conflict/unverified banner. | `False` | `False` | Persisted with exact component error types (`error_message`), never masked as `completed`. |
| `failed` | Unhandled critical invariant failure, `rules_status == FAILED`, `AuditValidationError` / version checksum drift, or database commit failure during persistence. | `False` | `False` | Rolled back atomically if DB write fails; HTTP `500`/`503`/`409` without credential/PHI leak. |

**Key Epistemic Invariants:**
1. `completed_mock_only` **never** sets `clinical_safety_verified=True` or `human_review_status="approved"`.
2. `unknown` fields remain in `unknown_fields_preserved` and **never** silently downgrade to `"normal"`; `not_applicable` stays in `not_applicable_fields_preserved`.
3. Every non-`completed_mock_only` status must propagate the exact causal flags (`degraded_reasons`, `refusal_reasons`, `blocking_missing_fields`).

---

## 4. Runtime Safety Enforcement Design (`M3` & `M5`)

`Settings` in [`backend/app/config.py`](file:///c:/Users/Pramod/Thrombosis%20Copilot/backend/app/config.py) declares:
- `enable_mock_pipeline_only: bool = True` (`TC_ENABLE_MOCK_PIPELINE_ONLY`)
- `enable_clinical_rules_execution: bool = False` (`TC_ENABLE_CLINICAL_RULES_EXECUTION`)
- `enable_external_llm_calls: bool = False` (`TC_ENABLE_EXTERNAL_LLM_CALLS`)

Currently nothing enforces them at runtime. Stage B introduces a **fail-closed `assert_runtime_safety_gates(settings, rules_engine, llm_provider)` validator** invoked inside BOTH `factory.build_pipeline_components(settings)` AND `CaseEvaluationOrchestrator.evaluate(...)`:

1. **Clinical rules lock (`TC_ENABLE_CLINICAL_RULES_EXECUTION=false`):**
   - Inspects `rules_engine.ruleset_metadata()`. If `ruleset_metadata.clinical_approved` or `ruleset_metadata.rule_count > 0` or `not isinstance(rules_engine, MockRulesEngine)` (or explicit `is_clinical_executable` attribute) while `enable_clinical_rules_execution=False`, raise `UnsafeConfigurationError` (mapped to HTTP `503` — fail closed; zero rules executed).
2. **External LLM lock (`TC_ENABLE_EXTERNAL_LLM_CALLS=false`):**
   - Inspects `llm_provider.provider_metadata()` AND `settings.llm_api_base_url`. If `not provider_meta.is_local_mock` or `settings.llm_api_base_url is not None` while `enable_external_llm_calls=False`, raise `UnsafeConfigurationError` (never falls back silently to network or mock).
3. **Mock-only prototype lock (`TC_ENABLE_MOCK_PIPELINE_ONLY=true`):**
   - Requires local mock / non-clinical configuration (`provider_meta.is_local_mock=True`, `ruleset_metadata.clinical_approved=False`). Attempting to inject a non-mock component while `TC_ENABLE_MOCK_PIPELINE_ONLY=True` raises `UnsafeConfigurationError`.
4. **Conflict / startup tests:** Dedicated unit + FastAPI tests inject a fake non-mock `LLMProvider(is_local_mock=False)` and a fake `RulesEngine(rule_count=1)` under default settings and assert HTTP `503` + `0` calls to `.generate()` / `.evaluate()`.

---

## 5. Database Transaction & Audit Lifecycle (`M4`)

### 5.1 Synthetic Case Creation & Repeated Evaluation Semantics
- `synthetic_cases.synthetic_case_id` has a `UNIQUE` index (`ix_synthetic_cases_synthetic_case_id`), whereas `audit_events` is `1:N` (`case_record_id FK -> synthetic_cases.id ON DELETE RESTRICT`).
- **Behavior on repeated evaluation of an existing `synthetic_case_id`:**
  - Look up `SyntheticCaseRecord` by `synthetic_case_id`:
    - **Not found:** Insert `SyntheticCaseRecord` (`is_synthetic_only=True`, `canonical_input_sha256`, `input_schema_version`, `processing_status`) + flush.
    - **Found:** Check `canonical_input_sha256`:
      - If **identical** to stored hash: keep existing `SyntheticCaseRecord`, append a new immutable `AuditEventRecord` linked to `case_record.id` (`event_type="orchestrated_case_re_evaluated"`), recording repeated run provenance cleanly.
      - If **different** `canonical_input_sha256` (caller reused an existing `synthetic_case_id` with modified synthetic inputs): **Design Decision D3** — either *(recommended)* **reject with HTTP `409 Conflict` (`SyntheticCaseIdHashConflictError`)** to prevent silently mutating or overwriting an existing case identity's canonical input baseline, OR update `processing_status` + log `input_changed=True` in `audit_events`. Rejecting mismatched input reuse on the same `synthetic_case_id` with `409` preserves strict immutability of each case ID's baseline input!

### 5.2 Idempotent Component Version Registration & Checksum Mismatch Handling
- Current `AppendOnlyAuditService.register_component_version()` performs unconditional `INSERT`, crashing on the 2nd evaluation with `IntegrityError` (`UNIQUE type_identifier_version`).
- Replace raw insert during pipeline runs with **`ensure_component_versions(session, version_inputs)`**:
  - Query existing `ComponentVersionRecord` by `(component_type, component_identifier, version_identifier)`.
  - If absent: insert new row.
  - If present and both `revision_or_checksum` values are equal (or both `None`): reuse cleanly without duplicate insert.
  - If present and `existing.revision_or_checksum != incoming.revision_or_checksum`: **abort transaction immediately** raising `VersionChecksumMismatchError` (HTTP `409` / `500`), leaving zero partial `synthetic_cases` or `audit_events` rows!

### 5.3 Minimum Non-PHI Reconstruction Data & Hash Verification
To reconstruct an evaluation strictly from PostgreSQL without storing raw patient text/PII/PHI:
- **Zero raw request payloads** (`SyntheticCaseRequest` raw text notes, demographic/medication free-text) are ever persisted (`raw_payload_logged = False` enforced by `_FORBIDDEN_METADATA_KEYS`).
- Store a sanitized, non-PHI **`reconstructable_result_snapshot`** inside `audit_events.structured_metadata` containing only:
  - `disposition`, `scope_status`, `scope_reasons`
  - Field-state name lists (`known_fields`, `unknown_fields`, `not_applicable_fields`, `omitted_optional_fields`, `contradictions_detected`, `non_applicable_scores_flagged`) — **field identifiers only, zero clinical field values!**
  - Component execution statuses (`ComponentStatusSummary`), sanitized error types/messages, `rules_result` status/IDs, `retrieval_result` chunk provenance IDs (`chunk_id`, `source_id`, `document_version`, `rank`, `score`), `llm_response` structural status & token counts (`structured_output_status`, `usage`, `latency_ms`), `verification_result` per-claim statuses & limitations, and `versions` (`PipelineVersionManifest`).
- **Hash verification on `OrchestratedCaseResult` and `AuditReconstructionService`:**
  - `input_hash` = `canonical_sha256(request.model_dump(mode="json"))` (verifiable when caller supplies a candidate input or via persisted case hash match `audit_event.input_hash == case_record.canonical_input_sha256`).
  - `output_hash` = `canonical_sha256(result_snapshot)` computed from a deterministic canonical representation excluding volatile timestamps/UUIDs (`output_hash` matches `audit_events.output_hash` **exactly** when recomputed from the reconstructed DB payload!).
  - Reconstruction returns explicit booleans:
    - `case_input_hash_matches_event: bool`
    - `reconstructed_output_hash_matches_event: bool` (`False` triggers explicit `integrity_mismatch` alert — never silent!).
    - `registered_versions_present: bool` & `version_checksum_matches: bool`.

### 5.4 Transaction Boundary
- All writes for one evaluation (`ensure_component_versions` + `get_or_create_synthetic_case` + `append_event`) execute inside **one `with managed_transaction(session):` block** committed at request completion (`get_db_session`). Any validation, checksum, or constraint error rolls back the entire unit atomically.

---

## 6. Proposed API Endpoints & Request/Response Examples

### Endpoint Summary
1. **`POST /api/v1/cases/evaluate`** *(Existing WP5 contract — backward compatible)*: Kept DB-independent by default for zero-DB local smoke tests and existing `test_cases.py` assertions; optionally delegates through orchestrator internals without breaking `SyntheticCaseEvaluationResponse` (see **Decision D1**).
2. **`POST /api/v1/evaluations`** *(New persisted Stage B endpoint)*: Accepts `SyntheticCaseRequest`, executes fail-closed guards + `CaseEvaluationOrchestrator`, persists atomically to PostgreSQL via `get_db_session`, and returns `PersistedEvaluationResponse` (`HTTP 200` on valid evaluation incl. `blocked_missing_data`/`refused`/`degraded`; `HTTP 503` if DB unavailable or unsafe config gate triggered; `HTTP 409` on `synthetic_case_id` hash conflict or version checksum mismatch).
3. **`GET /api/v1/evaluations/{audit_event_id}`**: Reconstructs one persisted evaluation strictly from PostgreSQL, verifies hashes & version integrity, returns `ReconstructedEvaluationResponse` (`404` if unknown UUID, `503` if DB down).
4. **`GET /api/v1/cases/{synthetic_case_id}`** & **`GET /api/v1/cases/{synthetic_case_id}/audit`**: Returns the synthetic case metadata summary (`canonical_input_sha256`, `is_synthetic_only=true`) and chronological append-only `AuditEventRecord` timeline + hash verification status.

### Example `POST /api/v1/evaluations` Request (abbreviated valid synthetic payload)
```json
{
  "synthetic_case_id": "SYNTH-STAGEB-001",
  "synthetic_data_attestation": true,
  "schema_version": "0.1.0-wp5",
  "clinical_question_type": {"state": "known", "value": "acute_vte_treatment"},
  "age_years": {"state": "known", "value": 64, "unit": "years"},
  "adult_scope_status": {"state": "known", "value": "adult_candidate"},
  "cancer_diagnosis_status": {"state": "known", "value": "confirmed"},
  "vte_diagnosis_status": {"state": "known", "value": "objectively_confirmed"},
  "currently_receiving_anticoagulation": {"state": "known", "value": "no"},
  "active_bleeding_status": {"state": "unknown"},
  "platelet_count_10e9_per_l": {"state": "known", "value": 210.0, "unit": "10^9/L"},
  "pregnancy_status": {"state": "not_applicable"}
}
```

### Example `POST /api/v1/evaluations` Response (`blocked_missing_data`)
```json
{
  "audit_event_id": "3f9a8d2c-1c23-4b5a-9e8f-111122223333",
  "case_record_id": "7a1b2c3d-4e5f-6789-abcd-444455556666",
  "case_id": "SYNTH-STAGEB-001",
  "disposition": "blocked_missing_data",
  "blocking_reasons": ["Required safety field 'active_bleeding_status' has explicit state='unknown'."],
  "scope_status": "insufficient_data",
  "unknown_fields_preserved": ["active_bleeding_status"],
  "not_applicable_fields_preserved": ["pregnancy_status"],
  "component_statuses": {
    "rules_status": "not_configured",
    "retrieval_status": "not_configured",
    "llm_status": "success",
    "verification_status": "not_configured"
  },
  "input_hash": "e3b0c442...",
  "output_hash": "9f86d081...",
  "treatment_recommendation_emitted": false,
  "clinical_safety_verified": false,
  "human_review_status": "pending_clinician_review",
  "mock_pipeline_notice": "Non-clinical mock pipeline execution only; clinical rules and validation are not active."
}
```

### Example `GET /api/v1/evaluations/{audit_event_id}` Reconstruction Response
```json
{
  "audit_event_id": "3f9a8d2c-1c23-4b5a-9e8f-111122223333",
  "case_record_id": "7a1b2c3d-4e5f-6789-abcd-444455556666",
  "synthetic_case_id": "SYNTH-STAGEB-001",
  "event_type": "orchestrated_case_evaluated",
  "event_timestamp": "2026-12-18T00:25:00Z",
  "disposition": "blocked_missing_data",
  "reconstructed_from_db": true,
  "raw_payload_logged": false,
  "integrity": {
    "case_input_hash_matches_event": true,
    "reconstructed_output_hash_matches_event": true,
    "version_checksum_matches": true,
    "tamper_or_drift_detected": false
  },
  "versions": {
    "ruleset": "mock_placeholder@0.0.0-placeholder",
    "evidence_corpus": "ash_topic6_cat_corpus@0.0.0-placeholder",
    "model": "mock-non-clinical-v0@local-mock",
    "prompt": "case_explanation_prompt@0.0.0-placeholder",
    "verifier": "mock_claim_verifier@0.0.0-placeholder",
    "input_schema": "SyntheticCaseRequest@0.1.0-wp5",
    "output_schema": "OrchestratedCaseResult@0.2.0-stageb"
  },
  "treatment_recommendation_emitted": false,
  "clinical_safety_verified": false,
  "human_review_status": "pending_clinician_review"
}
```

---

## 7. Failure Handling Matrix (`9` Required Scenarios)

| Failure Scenario | Expected Behaviour & Safeguard | Top-Level Disposition / HTTP | False `supported`/`verified`/`safe` Possible? |
|---|---|---|---|
| **1. Component exception (`rules`/`retrieval`/`llm`/`verifier` raises)** | Caught inside orchestrator; sanitized exception class name stored in `error_message` (no secrets/stack trace); downstream safety marked `not_evaluated`. | `degraded` (or `failed` if `rules_status == FAILED`) / HTTP `200` | No (`clinical_safety_verified=False`). |
| **2. Partial failure (`rules=not_configured`, `retrieval=failed`, `llm=success`)** | Exact failed/not_configured flags propagated; `degraded` disposition overrides `llm=success`. | `degraded` / HTTP `200` | No. |
| **3. Database unavailable (`TC_DATABASE_URL` missing or server down)** | `get_db_session` raises `DatabaseUnavailableError` -> `503` handler (`{"detail": "..."}`); `/health` stays `200`; `/ready` returns `503`. | HTTP `503` (zero credentials leaked) | No. |
| **4. Audit persistence failure (constraint/commit failure)** | Single ACID `transaction_scope` rolls back `synthetic_cases`, `component_versions`, and `audit_events` atomically; zero orphan rows. | HTTP `503` / `409` / `500` | No. |
| **5. Missing or mismatched versions (`revision_or_checksum` drift)** | `ensure_component_versions` detects conflict and aborts transaction; `/ready` flags revision `mismatch` (`503`). | HTTP `409` / `503` | No. |
| **6. Invalid structured output (`INVALID_JSON` / `UNSTRUCTURED_TEXT`)** | Orchestrator marks `disposition = refused`, does not extract unverified JSON fields as claims, records explicit schema failure in audit snapshot. | `refused` / HTTP `200` | No. |
| **7. Empty or failed retrieval (`EMPTY` / `FAILED`)** | `retrieval_result.items == []`; LLM gets empty `available_chunk_ids=[]`; zero fallback placeholder citations emitted. | `degraded` / HTTP `200` | No. |
| **8. Fabricated citation identifiers (LLM cites `FAKE-CHUNK-999` absent from `retrieval_result.items`)** | Pre-verifier / verifier guard detects `unlisted_cited_chunk_ids = cited - available`; promotes to `disposition = refused` (`VerificationStatus.INSUFFICIENT_EVIDENCE`), never `SUPPORTED`. | `refused` / HTTP `200` | **Blocked explicitly.** |
| **9. Tampered audit snapshot or forbidden PHI key** | `_validate_metadata_dict` rejects raw/PHI keys pre-insert (`AuditValidationError`); reconstruction sets `tamper_or_drift_detected=True`. | Rollback on write / flagged mismatch on read | No. |

---

## 8. Test Plan (Unit, Failure-Injection, API & PostgreSQL Integration)

1. **Unit & Determinism Tests (`backend/tests/`):**
   - Canonical serialization invariance (`output_hash` and `input_hash` identical across repeated runs with fixed payload).
   - Every row of `docs/phase2/phase2b1_failure_injection_matrix.csv` executed deterministically.
   - Runtime safety gate negative tests (`TC_ENABLE_CLINICAL_RULES_EXECUTION=false`, `TC_ENABLE_EXTERNAL_LLM_CALLS=false`, `TC_ENABLE_MOCK_PIPELINE_ONLY=true`).
2. **API Integration Tests (`TestClient` + isolated SQLite & FastAPI overrides):**
   - Backward-compatible `POST /api/v1/cases/evaluate` unchanged (`test_cases.py` still passes without DB).
   - `POST /api/v1/evaluations` → `200`, `GET /api/v1/evaluations/{id}` → `200` (`integrity.tamper_or_drift_detected=false`), `GET /api/v1/cases/{case_id}/audit` → chronological list.
   - Repeated same-input `synthetic_case_id` succeeds (`2` audit events, `1` case row, `7` version rows); conflicting input on existing `synthetic_case_id` → `409`.
   - `POST /api/v1/evaluations` with `TC_DATABASE_URL` unset/unreachable → `503` without credentials.
3. **PostgreSQL Integration Tests (`backend/tests/test_postgres_integration.py` — CI zero-skip enforced):**
   - Full `POST /api/v1/evaluations` → PostgreSQL commit → `GET /api/v1/evaluations/{id}` reconstruction round-trip using real `psycopg` + PG 16 (`UUID`, `JSONB`, `TIMESTAMPTZ`).
   - Repeated evaluation + `ensure_component_versions` checksum mismatch rollback check on PostgreSQL.
   - Tamper simulation (direct SQL test on a disposable row verifying `AuditReconstructionService` detects `reconstructed_output_hash_matches_event=false`).
   - `/ready` verifying `pg_extension` `'vector'` when `TC_REQUIRE_PGVECTOR=true`.

---

## 9. Backward Compatibility Considerations

- Existing `POST /api/v1/cases/evaluate` (`SyntheticCaseEvaluationResponse` with `extra="forbid"`) is asserted by `backend/tests/test_cases.py` (`14` test executions) and `docs/deployment_contract.md` §8 item 5, both expecting DB-independent `200 OK` with `processing_status="completed_mock_evaluation"`.
- Introducing persisted Stage B orchestration under **`POST /api/v1/evaluations`** + **`GET /api/v1/evaluations/{id}`** + **`GET /api/v1/cases/{id}/audit`** keeps existing `POST /api/v1/cases/evaluate` 100% intact while cleanly exposing full persistence, state taxonomy, and reconstruction.

---

## 10. Risks, Unresolved Questions & Stage B Acceptance Criteria

### Risks & Unresolved Questions
1. **Hash stability vs. timestamp fields:** `SyntheticCaseEvaluationResponse.audit_metadata` includes `request_timestamp`, while `OrchestratedCaseResult` does not embed volatile timestamps. Keeping `output_hash` computed exclusively over deterministic payload fields guarantees reproducible hash verification on DB reconstruction.
2. **Repeated `synthetic_case_id` policy:** Confirm `409 Conflict` when a modified payload reuses an existing `synthetic_case_id` vs allowing new case versions.
3. **Storage of sanitized `unknown_fields` list size:** Bounded to WP5's `57` field names (`~1–2 KB` JSONB) — verify max JSONB metadata hygiene and zero free-text leakage.

### Stage B Exit Acceptance Criteria
1. All `5` Stage A + new Stage B PostgreSQL integration tests pass in CI (`0` skipped) plus full unit/failure-injection suite, `pip check`, and `ruff check`.
2. `POST /api/v1/evaluations` persists `synthetic_cases`, `audit_events`, and idempotent `component_versions` atomically; zero raw PHI stored.
3. `GET /api/v1/evaluations/{id}` and `GET /api/v1/cases/{id}/audit` reconstruct outputs strictly from PostgreSQL and verify canonical hashes.
4. Runtime `TC_ENABLE_*` safety flags fail closed (`503`) if unsafe providers/rules are injected.
5. All rows of `phase2b1_failure_injection_matrix.csv` pass without false `supported`/`verified`/`safe` claims.
6. Determinism tests verify identical canonical hashes across repeated runs, and existing `/`, `/health`, `/ready`, and `/api/v1/cases/evaluate` behaviour remains intact.

---

## 11. Recommended Implementation Order

1. **Step B1 (`M4` Core DB Helpers + `M2` Status Taxonomy):** Implement `PipelineDisposition`, fabrication/citation checks, `ensure_component_version`, and `AuditReconstructionService`.
2. **Step B2 (`M3`/`M5` Safety Gates + `M2` Factory/API):** Implement `factory.py`, fail-closed `assert_runtime_safety_gates`, optional `pgvector` `/ready` check, and `app/api/evaluations.py` endpoints.
3. **Step B3 (`M3`/`M4` Failure Matrix & Tests):** Author `phase2b1_failure_injection_matrix.csv` and all unit, API, determinism, and PostgreSQL integration tests.
4. **Step B4 (`M5` Docs & CI Closure):** Refresh `docs/deployment_contract.md` and `README.md`, run local checks, commit cleanly, and verify green remote CI on GitHub Actions.
