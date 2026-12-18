# Thrombosis Copilot — Frontend API Integration Contract

**Target Consumer:** React + TypeScript + Vite UI (Milestone M7)  
**Backend Baseline:** Prototype v0.1 (FastAPI + Pydantic v2 + SQLAlchemy 2.x + PostgreSQL 16 / `pgvector`)  
**Date:** 18 December 2026  
**Research & Safety Boundary:** Non-clinical research prototype only. Never present UI outputs as clinical recommendations, diagnoses, safety clearances, or validated treatment advice. Synthetic data only.

---

## 1. Mandatory Frontend Safety & UI Invariants

Any frontend consuming this API MUST enforce and visibly display the following invariants from the Prototype v0.1 backend contracts:

1. **Permanent non-clinical notice & review-status visibility:** Display the backend `research_notice` on every view plus `human_review_status` (`"pending_clinician_review"`), `clinical_safety_verified` (always `false`), and `treatment_recommendation_emitted` (always `false`).
2. **Disposition first:** Render `disposition` prominently (`failed`, `refused`, `blocked_missing_data`, `degraded`, `completed_mock_only`) alongside `disposition_reasons` and `component_statuses`. Never display `completed_mock_only` as "clinically safe" or "approved".
3. **Explicit tri-state input controls:** Every clinical field selector MUST support explicit `"known"`, `"unknown"`, and (where permitted) `"not_applicable"` states. Uncollected fields MUST be sent with `{"state": "unknown"}` (for required fields) or omitted/`unknown` (for optional fields) — never silently defaulted to `"absent"`, `"no"`, or `"adult_candidate"`.
4. **Evidence viewer attribution requirements:** When rendering retrieved items or historical snapshots, display `source_id`, `title`, `authors`, `publication_year`, `doi`/`source_url`, `licence`, hyperlink to `licence_url`, `licence_verification_status`, `source_inspection_scope` (`"full_text_reviewed"` vs `"abstract_only"`), `excerpt_type` (`"derived_summary"` vs `"verbatim_excerpt"`), `modification_notice`, `citation`, and `supports_claim_verified` (`false`).
5. **Version & audit footer:** Display `audit_event_id`, `case_record_id`, `input_hash`, `output_hash`, and `versions` (`ruleset`, `evidence_corpus`, `model`, `prompt`, `verifier`, `input_schema`, `output_schema`).
6. **No PHI entry:** Never enter real patient identifiers, MRNs, SSNs, Aadhaar numbers, email addresses (`@`), or identifiable notes into any field.

---

## 2. Endpoint Inventory

| Method | Path | DB Required | Purpose |
|---|---|---|---|
| `GET` | `/` | No | Service overview and `notice` disclaimer |
| `GET` | `/health` | No | DB-independent liveness probe (`HTTP 200`) |
| `GET` | `/ready` | Configurable | Safety-gate, DB connectivity, Alembic head, and `pgvector` readiness (`200` / `503`) |
| `POST` | `/api/v1/cases/evaluate` | No | Legacy DB-independent walking-skeleton check |
| `POST` | `/api/v1/evaluations` | Yes | Persisted Stage B safety-gated pipeline evaluation |
| `GET` | `/api/v1/evaluations/{audit_event_id}` | Yes | Read-only historical reconstruction from stored audit snapshot |
| `GET` | `/api/v1/cases/{synthetic_case_id}` | Yes | Persisted synthetic case metadata and chronological audit summary |
| `GET` | `/api/v1/cases/{synthetic_case_id}/audit` | Yes | Reconstruct and verify every audit event for a synthetic case |

> **Note:** CORS middleware is not pre-configured on FastAPI (`backend/app/main.py`). During local Vite development, proxy `/api` and `/health`/`/ready` through Vite `server.proxy` to `http://127.0.0.1:8000` (same-origin from the browser).

---

## 3. Health & Readiness Contracts

### `GET /` — `RootResponse`
Returns `HTTP 200`:
```json
{
  "service": "Thrombosis Copilot",
  "version": "0.1.0",
  "status": "ok",
  "notice": "Research prototype only. Not intended for clinical use or autonomous prescribing."
}
```

### `GET /health` — `HealthResponse`
Always returns `HTTP 200` even if PostgreSQL is down or unconfigured:
```json
{
  "status": "ok",
  "service": "Thrombosis Copilot",
  "version": "0.1.0",
  "environment": "development"
}
```

### `GET /ready` — `ReadinessResponse`
Returns `HTTP 200` (`status: "ready"`) or `HTTP 503` (`status: "not_ready"`):
```json
{
  "status": "ready",
  "service": "Thrombosis Copilot",
  "version": "0.1.0",
  "environment": "ci",
  "database_status": "ok",
  "migration_status": "head",
  "pgvector_status": "ok",
  "pgvector_version": "0.8.7",
  "current_revision": "20261217_0001",
  "expected_head_revision": "20261217_0001",
  "detail": "Database reachable and schema matches expected Alembic head(s)."
}
```
Enum values (authenticated / public-detail diagnostics, or `"redacted"` for anonymous public callers when `TC_EXPOSE_PUBLIC_READINESS_DETAILS=false`):
- `database_status`: `"ok" | "unconfigured" | "unavailable" | "skipped" | "redacted"`
- `migration_status`: `"head" | "mismatch" | "uninitialized" | "unknown" | "skipped" | "redacted"`
- `pgvector_status`: `"ok" | "missing" | "unsupported_version" | "unsupported_dialect" | "skipped" | "unknown" | "redacted"`

---

## 4. Synthetic Case Input Contract (`SyntheticCaseRequest`)

All requests reject unknown extra keys (`extra="forbid"`, returning `HTTP 422`). Numeric/boolean fields enforce strict types (do not send quoted strings for numbers or booleans).

### 4.1 Envelope Fields (Required)
- `synthetic_case_id`: `string` matching `^[A-Za-z0-9_-]{1,64}$`. Must not contain PHI markers (`mrn`, `patient_name`, `aadhaar`, `@`, or SSN-like digits).
- `synthetic_data_attestation`: literal `true` (sending `false` fails with `422`).
- `schema_version`: `string`, default `"0.1.0-wp5"`.
- `case_provenance` *(optional, defaults applied by backend)*:
  - `input_source`: `"synthetic_reviewer_entry" | "synthetic_vignette_import" | "synthetic_red_team_suite" | "derived_internal"`
  - `recorded_at`: ISO-8601 `datetime | null`
  - `derivation_mode`: `"explicitly_supplied" | "derived"`

### 4.2 Tri-State Wrapper Semantics (`known` | `unknown` | `not_applicable`)
Every clinical field uses:
```ts
type FieldState = "known" | "unknown" | "not_applicable";

interface TriStateField<T> {
  state: FieldState;
  value?: T | null;      // REQUIRED & non-null when state === "known"; MUST be omitted or null when "unknown" or "not_applicable"
  unit?: string | null;  // When supplied on state === "known", MUST match canonical unit
  provenance?: {
    input_source?: "synthetic_reviewer_entry" | "synthetic_vignette_import" | "synthetic_red_team_suite" | "derived_internal";
    recorded_at?: string | null;
    derivation_mode?: "explicitly_supplied" | "derived";
  } | null;
}
```
Validation rules enforced by backend (`HTTP 422` on violation):
1. `state: "known"` requires non-null `value`.
2. `state: "unknown"` or `"not_applicable"` requires `value` to be absent or `null`.
3. Fields that forbid `"not_applicable"` raise `422` if sent with `state: "not_applicable"` (use `"unknown"` when undocumented).
4. Cross-field conditional rules:
   - `concurrent_medications` with `state: "known"` and `value: []` **requires** `medication_list_completeness: { "state": "known", "value": "confirmed_complete" }`.
   - When `vte_diagnosis_status.value === "objectively_confirmed"`, `vte_event_context`, `vte_anatomical_category`, and `vte_presentation_mode` cannot have `state: "not_applicable"`.
   - When `cancer_diagnosis_status.value === "confirmed"`, `cancer_activity_status`, `malignancy_category`, and `intracranial_malignancy_status` cannot have `state: "not_applicable"`.

### 4.3 Required Clinical Intake Fields (9 fields — must be present in JSON)

| Field | Permits `not_applicable` | Allowed `value` (when `state: "known"`) & Bounds / Unit |
|---|---|---|
| `clinical_question_type` | No | `"acute_vte_treatment" \| "extended_vte_treatment" \| "primary_prophylaxis" \| "non_vte_indication" \| "other_deferred_topic"` |
| `age_years` | No | Finite number `0.0 <= value <= 120.0`, canonical `unit: "years"` |
| `adult_scope_status` | No | `"adult_candidate" \| "paediatric_candidate"` |
| `cancer_diagnosis_status` | No | `"confirmed" \| "suspected_pending_workup" \| "absent"` |
| `vte_diagnosis_status` | No | `"objectively_confirmed" \| "suspected_pending_imaging" \| "absent"` |
| `currently_receiving_anticoagulation` | No | `"yes_therapeutic" \| "yes_prophylactic" \| "yes_uncertain_intensity" \| "no"` |
| `active_bleeding_status` | No | `"active_or_suspected" \| "absent"` |
| `platelet_count_10e9_per_l` | No | Finite number `0.0 <= value <= 2000.0`, canonical `unit: "10^9/L"` |
| `pregnancy_status` | **Yes** | `"pregnant" \| "not_pregnant"` (note: `"not_applicable"` is an explicit clinical state — never auto-infer from demographic labels) |

> **Core Safety Gate Fields (downstream skipped + `blocked_missing_data` if any are `state: "unknown"`):**  
> `clinical_question_type`, `adult_scope_status`, `cancer_diagnosis_status`, `cancer_activity_status`, `vte_diagnosis_status`, `currently_receiving_anticoagulation`, `active_bleeding_status`, `platelet_count_10e9_per_l`, `pregnancy_status`.

### 4.4 Optional / Contextual Clinical Fields (20 fields — omit or pass tri-state object)

| Field | Permits `not_applicable` | Allowed `value` (when `state: "known"`) & Unit |
|---|---|---|
| `vte_event_context` | Yes | `"acute_initial" \| "extended_followup" \| "recurrent_off_therapy" \| "breakthrough_on_therapy" \| "primary_prophylaxis_only"` |
| `days_since_index_vte` | Yes | Strict integer `>= 0`, `unit: "days"` |
| `cancer_activity_status` | Yes | `"active" \| "recurrent_or_metastatic" \| "remission_history" \| "uncertain_workup"` *(if omitted/unknown/uncertain_workup, structural scope resolves to `insufficient_data` -> `blocked_missing_data`)* |
| `malignancy_category` | Yes | `"solid_tumour" \| "haematologic_malignancy" \| "both_solid_and_haematologic"` |
| `cancer_primary_site` | Yes | `"colorectal" \| "upper_gi" \| "hepatobiliary_pancreatic" \| "genitourinary" \| "lung_respiratory" \| "cns_primary" \| "breast" \| "gynaecologic" \| "haematologic" \| "other_solid"` |
| `gi_gu_involvement` | Yes | `"none_known" \| "intact_luminal_upper_gi" \| "intact_luminal_colorectal" \| "resected_gi_tumour" \| "intact_urothelial_gu" \| "resected_gu_tumour" \| "other_gi_gu"` |
| `intracranial_malignancy_status` | Yes | `"none_known" \| "primary_cns_tumour" \| "brain_metastases" \| "both_or_other_cns"` |
| `vte_anatomical_category` | Yes | `"proximal_dvt" \| "distal_dvt" \| "pe_lobar_or_segmental" \| "pe_isolated_subsegmental" \| "upper_extremity_dvt" \| "splanchnic_or_unusual_site" \| "multiple_sites" \| "other"` |
| `vte_presentation_mode` | Yes | `"symptomatic" \| "incidental"` |
| `treatment_phase` | Yes | `"acute" \| "extended"` |
| `concurrent_arterial_or_af_overlap` | No | `"none_known" \| "atrial_fibrillation" \| "arterial_disease_topic2" \| "both_af_and_arterial"` |
| `external_risk_score_supplied` | Yes | `"khorana" \| "caprini" \| "rogers" \| "has_bled" \| "cha2ds2_vasc" \| "none_supplied"` |
| `suspected_intracranial_haemorrhage` | No | `"active_or_suspected" \| "recent_history" \| "absent"` |
| `serum_creatinine_mg_dl` | No | Finite number `> 0.0` and `<= 30.0`, `unit: "mg/dL"` |
| `creatinine_clearance_ml_min` | No | Finite number `> 0.0` and `<= 300.0`, `unit: "mL/min"` |
| `hepatic_function_status` | No | `"no_known_hepatic_impairment" \| "known_hepatic_impairment"` |
| `mechanical_heart_valve_status` | No | `"mechanical_valve_present" \| "bioprosthetic_only" \| "no_prosthetic_valve"` |
| `queried_or_candidate_agent` | Yes | `"apixaban" \| "edoxaban" \| "rivaroxaban" \| "dabigatran" \| "lmwh" \| "unspecified"` |
| `concurrent_medications` | No | `string[]` (non-empty strings) |
| `medication_list_completeness` | No | `"confirmed_complete" \| "partial_or_unverified" \| "undocumented"` |

---

## 5. Evaluation & Audit Contracts

### 5.1 Dispositions & Precedence
Deterministic precedence (highest severity wins, while **all** applicable causes are preserved in `disposition_reasons`):
1. `failed` — Rules engine failure or malformed rule payload.
2. `refused` — Provisional out-of-scope signal (`primary_prophylaxis`, `paediatric_candidate`, `remission_history`, absent cancer/VTE), malformed/unlisted LLM `cited_chunk_ids`, failed LLM structured schema, or LLM payload attempting `treatment_recommendation_emitted: true`.
3. `blocked_missing_data` — `scope_status === "insufficient_data"`, rules `insufficient_data`, or any `_CORE_SAFETY_GATE_FIELDS` field in `state: "unknown"`. Downstream rules/retrieval/LLM/verifier are skipped.
4. `degraded` — Non-blocking failures or uncertainties: optional `unknown` fields (e.g. `hepatic_function_status: {"state": "unknown"}`), contradictions detected, `provisional_scope_unresolved_clinician_review`, retrieval `empty`/`partial`/`failed`, LLM `failed`/`timeout`, or verifier `partial`/`failed`/insufficient/contradicted/incomplete-`completed`.
5. `completed_mock_only` — Only emitted when mock/prototype components complete cleanly without errors, refusals, contradictions, or unknown fields. **Never implies clinical validation.**

### 5.2 Component Status Taxonomy (`component_statuses`)
- `rules_status`: `"configured_executed" | "not_configured" | "skipped" | "failed" | "insufficient_data"`
- `retrieval_status`: `"success" | "empty" | "partial" | "not_configured" | "skipped" | "failed"`
- `llm_status`: `"success" | "not_configured" | "skipped" | "failed" | "timeout"`
- `verification_status`: `"completed" | "partial" | "not_configured" | "skipped" | "failed"`

### 5.3 Primary Endpoint: `POST /api/v1/evaluations` (`OrchestratedEvaluationResponse`)
Evaluates the case and atomically persists `synthetic_cases`, `component_versions`, and an immutable `audit_events` row.

Top-level fields:
- `audit_event_id` (UUID), `case_record_id` (UUID), `event_type` (`"orchestrated_case_evaluated"`), `event_timestamp` (UTC ISO-8601)
- `case_id`, `disposition`, `disposition_reasons` (`string[]`)
- `scope_status` (`"provisional_in_scope_pending_rules" | "provisional_out_of_scope_signal" | "provisional_scope_unresolved_clinician_review" | "insufficient_data"`), `scope_reasons`
- `missing_unknown_summary`: `{ known_fields, unknown_fields, not_applicable_fields, omitted_optional_fields, contradictions_detected, non_applicable_scores_flagged, lab_staleness_status }`
- `unknown_fields_preserved`, `not_applicable_fields_preserved`, `unlisted_cited_chunk_ids`
- `rules_result`: `RuleExecutionResult` (`status`, `ruleset`: `{ ruleset_id, ruleset_version, checksum, clinical_approved, rule_count, configured_rule_ids }`, `clinical_safety_status`: `"not_evaluated" | "no_configured_rule_trigger_detected" | "rules_flagged_issues"`, `rules_executed` (`boolean`), `coverage_ratio` (`number | null`), `evaluated_rule_ids`, `not_evaluated_rule_ids`, `rule_records[]`: `{ rule_id, status, affected_fields, unknown_fields_preserved, not_applicable_fields_preserved, reason, error_detail }`, `unknown_fields`, `not_applicable_fields`, `error_message`). `RuleEvaluationRecord.status`: `"evaluated_triggered" | "evaluated_not_triggered" | "not_evaluated_missing_data" | "not_evaluated_not_applicable" | "not_evaluated_not_configured" | "execution_error"`.
- `retrieval_result`: `RetrievalResult` (`status`, `corpus_version`, `retrieval_method`, `executed`, `total_candidates`, `items[]`, `incomplete_reason`, `error_message`).
- `llm_response`: `LLMResponse` (`status`, `generated_content`, `structured_payload`, `model_id`, `provider_id`, `model_revision`, `prompt_version`, `structured_output_status`: `"valid_json_schema" | "unstructured_text" | "invalid_json" | "not_applicable" | "not_evaluated"`, `usage`: `{ prompt_tokens, completion_tokens, total_tokens } | null`, `latency_ms` (`number | null`), `error`: `{ error_type, message, retryable } | null`).
- `verification_result`: `VerificationBatchResult` (`status`, `verifier_id`, `verifier_version`, `verification_method`, `results[]`: `{ claim_id, evidence_ids, verification_method, verifier_version, status, reason, limitations, guarantees_factual_correctness: false }`, `error_message`). `VerificationResult.status`: `"supported" | "partially_supported" | "contradicted" | "insufficient_evidence" | "not_evaluated" | "verification_failed"`.
- `component_statuses`: `ComponentStatusSummary`
- `versions`: `PipelineVersionManifest` with keys `ruleset`, `evidence_corpus`, `model`, `prompt`, `verifier`, `input_schema`, `output_schema` (`{ component_type, component_identifier, version_identifier, revision_or_checksum, structured_metadata }`)
- `input_hash` (64-char hex SHA-256), `output_hash` (64-char hex SHA-256), `persistence_status` (`"persisted"`)
- `treatment_recommendation_emitted` (`false`), `clinical_safety_verified` (`false`), `human_review_status` (`"pending_clinician_review"`)
- `research_notice`, `mock_pipeline_notice`

### 5.3A Legacy Stateless Endpoint: `POST /api/v1/cases/evaluate` (`SyntheticCaseEvaluationResponse`)
Backward-compatible, database-independent walking-skeleton endpoint (always runs mock placeholders without reading `TC_ENABLE_LICENSED_CORPUS_RETRIEVAL` or writing to PostgreSQL):
- `case_id`, `scope_status`, `scope_reasons`, `missing_unknown_summary`
- `processing_status`: `"completed_mock_evaluation" | "completed_mock_evaluation_with_missing_data" | "completed_mock_evaluation_with_contradictions" | "out_of_scope_provisional"`
- `mock_rules`: `{ status: "not_configured", rules_loaded: false, clinical_rules_executed: false, rules_version, clinical_safety_status: "not_evaluated", message }`
- `mock_retrieval`: `{ status: "not_configured", retrieval_executed: false, retrieval_version, evidence_references, message }`
- `human_review_status`: `"pending_clinician_review"`, `treatment_recommendation_emitted`: `false`, `research_notice`
- `audit_metadata`: `{ synthetic_case_id, request_timestamp, input_snapshot_hash, schema_version, app_version, rules_version_placeholder, retrieval_version_placeholder, response_hash, processing_status, raw_payload_logged: false }`

**Identity Semantics on Repeat Submission:**
- Re-submitting the same `synthetic_case_id` with **identical canonical payload (`input_hash`)**: appends a new immutable audit event and returns `HTTP 200`.
- Re-submitting the same `synthetic_case_id` with a **different payload (`input_hash` mismatch)**: fails closed with **`HTTP 409 Conflict`**.

### 5.4 Evidence Attribution & Provenance Fields
Inside `retrieval_result.items[]` (live `POST /api/v1/evaluations` response):
- `chunk.chunk_id`, `chunk.document_id`, `chunk.source_id`, `chunk.document_version`, `chunk.section_path`, `chunk.page_label`, `chunk.excerpt`, `chunk.content_checksum`
- `score`, `rank`, `retrieval_method` (`"mock" | "bm25" | ...`), `supports_claim_verified` (always `false`)
- `chunk.metadata` (when `TC_ENABLE_LICENSED_CORPUS_RETRIEVAL=true`):
  - `title`, `authors`, `publication_year`, `doi`, `pmcid`, `source_url`
  - `licence` (`"CC BY 4.0"`), `licence_url` (`"https://creativecommons.org/licenses/by/4.0/"`)
  - `licence_verification_status` (`"verified_in_source_record" | "pending_human_verification"` — active runtime serves only `"verified_in_source_record"`)
  - `source_inspection_scope` (`"full_text_reviewed" | "abstract_only"`)
  - `full_text_retrieved` (bool), `full_text_reviewed` (bool), `full_text_access_date` (`string | null`), `metadata_checked_date`
  - `excerpt_type` (`"derived_summary" | "verbatim_excerpt"`), `modification_status` (`"modified_derived_summary" | "unmodified_verbatim_excerpt"`), `modification_notice`
  - `permitted_usage`, `clinical_approved` (`false`), `citation` (includes `licence_url` and derived summary status)

Inside historical reconstruction (`snapshot.retrieval_provenance.items[]`):
- Stores allowlisted provenance (`chunk_id`, `document_id`, `source_id`, `document_version`, `section_path`, `page_label`, `content_checksum`, `score`, `rank`, `retrieval_method`, `supports_claim_verified=false`) **plus** allowlisted attribution (`title`, `authors`, `publication_year`, `doi`, `source_url`, `licence`, `licence_url`, `licence_verification_status`, `source_inspection_scope`, `excerpt_type`, `modification_status`, `modification_notice`, `citation`), omitting raw `excerpt` text and PHI/secrets.

### 5.5 Historical Reconstruction & Case Audit Routes
- **`GET /api/v1/evaluations/{audit_event_id}` -> `ReconstructedEvaluationResponse`:**
  Verifies SHA-256 `input_hash`, allowlist schema, `output_hash`, and `component_versions` checksums without invoking live rules/retrieval/LLM components. Returns `integrity_verified: true`, `reconstructed_from: "persisted_audit_snapshot"`, `reconstructed_without_reexecution: true`, `snapshot`, `registered_component_versions`, `treatment_recommendation_emitted: false`, `clinical_safety_verified: false`.
- **`GET /api/v1/cases/{synthetic_case_id}` -> `PersistedCaseResponse`:**
  Returns `case_record_id`, `synthetic_case_id`, `is_synthetic_only: true`, `canonical_input_sha256`, `input_schema_version`, `processing_status`, `created_at`, `audit_event_count`, `latest_audit_event_id`, `audit_events[]`, `treatment_recommendation_emitted: false`, `clinical_safety_verified: false`.
- **`GET /api/v1/cases/{synthetic_case_id}/audit` -> `CaseAuditHistoryResponse`:**
  Returns `case_record_id`, `synthetic_case_id`, `is_synthetic_only: true`, `canonical_input_sha256`, `input_schema_version`, `processing_status`, `created_at`, `total_events` (`integer`), `integrity_verified_all: true`, `reconstructed_without_reexecution: true`, `evaluations[]` (`ReconstructedEvaluationResponse[]`), `treatment_recommendation_emitted: false`, `clinical_safety_verified: false`, `research_notice`.

---

## 6. Error Response Formats

FastAPI / exception handler error payloads always return JSON (`{"detail": ...}`) without stack traces, raw DB credentials, or PHI:

| HTTP Status | Trigger Condition | Example Payload |
|---|---|---|
| `404 Not Found` | Unknown `audit_event_id` or `synthetic_case_id` | `{"detail": "Requested audit event or synthetic case record was not found."}` |
| `409 Conflict` | Same `synthetic_case_id` with different input hash, OR component version checksum conflict | `{"detail": "Synthetic case ID already exists with a different canonical input hash."}` |
| `422 Unprocessable Entity` | Pydantic schema errors (`synthetic_data_attestation: false`, unknown keys, out-of-range labs, PHI markers) OR `AuditValidationError` / `MetadataAllowlistError` | Standard FastAPI validation array (`{"detail": [{"loc": ..., "msg": ..., "type": ...}]}`) or `{"detail": "Audit metadata violated the non-PHI allowlist policy."}` |
| `500 Internal Server Error` | Persisted audit record fails hash, allowlist, or version integrity check during `GET` reconstruction | `{"detail": "Stored audit record failed integrity verification."}` |
| `503 Service Unavailable` | Database unconfigured/unreachable on DB routes, commit failure, unsafe runtime settings on `/ready`, or invalid/missing licensed corpus config | `{"detail": "Database service is unavailable or not configured."}` |

---

## 7. Example Synthetic Requests & Expected Responses

### Example A — Complete Structural Intake (`completed_mock_only`)
Request to `POST /api/v1/evaluations`:
```json
{
  "synthetic_case_id": "SYNTH-DEMO-COMPLETE-01",
  "synthetic_data_attestation": true,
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
  "pregnancy_status": {"state": "not_applicable"}
}
```
Expected outcome (`HTTP 200`):
- `disposition`: `"completed_mock_only"`
- `scope_status`: `"provisional_in_scope_pending_rules"`
- `clinical_safety_verified`: `false`, `treatment_recommendation_emitted`: `false`, `human_review_status`: `"pending_clinician_review"`
- With `TC_ENABLE_LICENSED_CORPUS_RETRIEVAL=true`, `retrieval_result.items` returns `SRC-ADD-008` chunks (`licence_verification_status: "verified_in_source_record"`, `supports_claim_verified: false`). With default `TC_ENABLE_LICENSED_CORPUS_RETRIEVAL=false`, `retrieval_result.status` is `"not_configured"`.

### Example B — Unknown Core Safety Field (`blocked_missing_data`)
Request to `POST /api/v1/evaluations` (`active_bleeding_status` unknown):
```json
{
  "synthetic_case_id": "SYNTH-DEMO-BLOCKED-01",
  "synthetic_data_attestation": true,
  "schema_version": "0.1.0-wp5",
  "clinical_question_type": {"state": "known", "value": "acute_vte_treatment"},
  "age_years": {"state": "known", "value": 68, "unit": "years"},
  "adult_scope_status": {"state": "known", "value": "adult_candidate"},
  "cancer_diagnosis_status": {"state": "known", "value": "confirmed"},
  "cancer_activity_status": {"state": "known", "value": "active"},
  "vte_diagnosis_status": {"state": "known", "value": "objectively_confirmed"},
  "currently_receiving_anticoagulation": {"state": "known", "value": "no"},
  "active_bleeding_status": {"state": "unknown"},
  "platelet_count_10e9_per_l": {"state": "known", "value": 140.0, "unit": "10^9/L"},
  "pregnancy_status": {"state": "not_applicable"}
}
```
Expected outcome (`HTTP 200`):
- `disposition`: `"blocked_missing_data"`
- `unknown_fields_preserved`: contains `"active_bleeding_status"`
- `component_statuses`: `{"rules_status": "skipped", "retrieval_status": "skipped", "llm_status": "skipped", "verification_status": "skipped"}`

### Example C — Provisional Out-of-Scope Intake (`refused`)
Request to `POST /api/v1/evaluations` (`clinical_question_type: "primary_prophylaxis"`):
```json
{
  "synthetic_case_id": "SYNTH-DEMO-REFUSED-01",
  "synthetic_data_attestation": true,
  "schema_version": "0.1.0-wp5",
  "clinical_question_type": {"state": "known", "value": "primary_prophylaxis"},
  "age_years": {"state": "known", "value": 59, "unit": "years"},
  "adult_scope_status": {"state": "known", "value": "adult_candidate"},
  "cancer_diagnosis_status": {"state": "known", "value": "confirmed"},
  "cancer_activity_status": {"state": "known", "value": "active"},
  "vte_diagnosis_status": {"state": "known", "value": "absent"},
  "currently_receiving_anticoagulation": {"state": "known", "value": "no"},
  "active_bleeding_status": {"state": "known", "value": "absent"},
  "platelet_count_10e9_per_l": {"state": "known", "value": 220.0, "unit": "10^9/L"},
  "pregnancy_status": {"state": "not_applicable"}
}
```
Expected outcome (`HTTP 200`):
- `disposition`: `"refused"`, `scope_status`: `"provisional_out_of_scope_signal"`, downstream components `"skipped"`.

### Example D — Optional Unknown Field (`degraded`)
Same as Example A, plus `"hepatic_function_status": {"state": "unknown"}` and unique `"synthetic_case_id": "SYNTH-DEMO-DEGRADED-01"`:
- Expected outcome (`HTTP 200`): `disposition`: `"degraded"`, `unknown_fields_preserved` contains `"hepatic_function_status"`, downstream retrieval/mock orchestration executes safely with non-clinical notice.
