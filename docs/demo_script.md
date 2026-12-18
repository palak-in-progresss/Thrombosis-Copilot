# Thrombosis Copilot — Reproducible Synthetic Demonstration Script (Prototype v0.1)

**Document Status:** M8 Deliverable (Prototype v0.1)
**Safety Classification:** Research engineering prototype only — NOT for clinical use, patient care, or autonomous prescribing.
**Data Policy:** Synthetic cases only (`synthetic_data_attestation = true`). Never enter real patient identifiers, clinical records, or Protected Health Information (PHI).

This script provides a reproducible step-by-step demonstration of the Thrombosis Copilot end-to-end backend + React reviewer workspace workflow. All request payloads below are synthetic and match the test-validated contract in [`docs/frontend_api_contract.md`](frontend_api_contract.md) (executed in [`backend/tests/test_frontend_contract_examples.py`](../backend/tests/test_frontend_contract_examples.py)).

---

## 0. Preconditions & Local Environment Startup

> **Database & Deployment Honesty Notice:** PostgreSQL 16 + `pgvector >= 0.8.2,<1.0.0` runtime verification was executed remotely in GitHub Actions CI (run `50274087403` on commit `dbc543b3e697440a0d7192837da39f8b5eae5198`). For controlled local demonstrations, connect `TC_DATABASE_URL` to an isolated PostgreSQL 16 + `pgvector >= 0.8.2` instance (never modify an unrelated host PostgreSQL installation). Do not equate SQLite unit tests with PostgreSQL 16 readiness.

1. Configure backend environment from [`.env.example`](../.env.example):
   ```powershell
   Copy-Item .env.example .env
   # Set TC_DATABASE_URL to your isolated PG16 + pgvector (>=0.8.2,<1.0.0) database
   # Verify safety flags remain at safe defaults:
   #   TC_ENABLE_MOCK_PIPELINE_ONLY=true
   #   TC_ENABLE_CLINICAL_RULES_EXECUTION=false
   #   TC_ENABLE_EXTERNAL_LLM_CALLS=false
   #   TC_ENABLE_LICENSED_CORPUS_RETRIEVAL=true   # enables M6 SRC-ADD-008 CC BY 4.0 retrieval
   #   TC_REQUIRE_PGVECTOR=true
   ```
2. Run database migrations and provision a demo operator account from `backend/`:
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m alembic upgrade head
   .\.venv\Scripts\python.exe -m app.auth.cli provision-user --username demo_reviewer
   ```
3. Start the FastAPI backend:
   ```powershell
   .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
   ```
4. Start the React + Vite frontend from `frontend/` in a second shell:
   ```powershell
   cd frontend
   npm run dev
   ```
   Open `http://127.0.0.1:5173`. (Vite dev server proxies `/api`, `/health`, and `/ready` to `http://127.0.0.1:8000`.)

---

## 1. Step 1 — Workspace Overview, Operator Sign-In & System Readiness Check

**UI Action:** Open `http://127.0.0.1:5173`. Confirm unauthenticated requests present the **Sign In to Research Workspace** screen (`GET /api/v1/auth/session` -> `authenticated: false`). Sign in with the provisioned `demo_reviewer` credentials (`POST /api/v1/auth/login`), which sets an `HttpOnly` session cookie and holds a per-session `csrf_token` strictly in React memory. Inspect the top research notice banner and workspace status panel.
**API Verification (remember `-c cookies.txt -b cookies.txt` and `X-CSRF-Token` header after login):**
```powershell
curl.exe -s http://127.0.0.1:8000/
curl.exe -s http://127.0.0.1:8000/health
curl.exe -s http://127.0.0.1:8000/ready
# Anonymous call to protected endpoint must fail closed with 401:
curl.exe -i -s -X POST http://127.0.0.1:8000/api/v1/evaluations
```

**Expected Observed Behaviour:**
- `/` (`RootResponse`) returns HTTP `200 OK` with `service`, `version`, `status: "ok"`, and `notice` (confirming `"Research prototype only. Not intended for clinical use or autonomous prescribing."`).
- `/health` (`HealthResponse`) returns HTTP `200 OK` with `status: "ok"`, `service`, `version`, and `environment` independently of database connectivity.
- `/ready` (`ReadinessResponse`) returns HTTP `200 OK` with `status: "ready"`, `database_status: "ok"`, `migration_status: "head"`, and `pgvector_status: "ok"` (reporting `pgvector_version >= 0.8.2` and `< 1.0.0` when `TC_REQUIRE_PGVECTOR=true`).

---

## 2. Step 2 — Synthetic Case Entry (`SYNTH-DEMO-COMPLETE-01`)

**UI Action:** Load or enter Synthetic Case `SYNTH-DEMO-COMPLETE-01` with `synthetic_data_attestation = true`, leaving `pregnancy_status` as `not_applicable`.

**Request Payload (`POST /api/v1/evaluations`):**
```json
{
  "synthetic_case_id": "SYNTH-DEMO-COMPLETE-01",
  "synthetic_data_attestation": true,
  "schema_version": "0.1.0-wp5",
  "clinical_question_type": { "state": "known", "value": "acute_vte_treatment" },
  "age_years": { "state": "known", "value": 63, "unit": "years" },
  "adult_scope_status": { "state": "known", "value": "adult_candidate" },
  "cancer_diagnosis_status": { "state": "known", "value": "confirmed" },
  "cancer_activity_status": { "state": "known", "value": "active" },
  "vte_diagnosis_status": { "state": "known", "value": "objectively_confirmed" },
  "vte_event_context": { "state": "known", "value": "acute_initial" },
  "currently_receiving_anticoagulation": { "state": "known", "value": "no" },
  "active_bleeding_status": { "state": "known", "value": "absent" },
  "platelet_count_10e9_per_l": { "state": "known", "value": 195.0, "unit": "10^9/L" },
  "pregnancy_status": { "state": "not_applicable" }
}
```

**Expected Observed Behaviour:**
- HTTP `200 OK`.
- `disposition`: `"completed_mock_only"`.
- `scope_status`: `"provisional_in_scope_pending_rules"`.
- `not_applicable_fields_preserved`: `["pregnancy_status"]`.
- `rules_result.status`: `"not_configured"` (`rules_executed: false`, `clinical_safety_status: "not_evaluated"` — zero clinical treatment rules executed).
- `retrieval_result.status`: `"success"` when `TC_ENABLE_LICENSED_CORPUS_RETRIEVAL=true` (returning only CC BY 4.0 `SRC-ADD-008` passages with `chunk.metadata.excerpt_type = "derived_summary"`), or `"not_configured"` (`retrieval_method: "mock"`, `executed: false`, `items: []`) when `TC_ENABLE_LICENSED_CORPUS_RETRIEVAL=false`.
- `llm_response.status`: `"success"` (local deterministic mock output) and `verification_result.status`: `"not_configured"`.
- Record the returned `audit_event_id` (UUID) for Step 7.

---

## 3. Step 3 — Explicit `unknown` Handling & Blocked/Degraded Outcomes

Never coerce `unknown` to normal. Demonstrate both required-field withholding and non-core degradation:

### 3A. Blocked Missing Required Safety Data (`SYNTH-DEMO-BLOCKED-01`)
**Payload change:** `active_bleeding_status = { "state": "unknown" }`, and `"vte_event_context"` omitted from the JSON payload (represented as `omitted` in frontend tri-state controls).
```json
{
  "synthetic_case_id": "SYNTH-DEMO-BLOCKED-01",
  "synthetic_data_attestation": true,
  "schema_version": "0.1.0-wp5",
  "clinical_question_type": { "state": "known", "value": "acute_vte_treatment" },
  "age_years": { "state": "known", "value": 68, "unit": "years" },
  "adult_scope_status": { "state": "known", "value": "adult_candidate" },
  "cancer_diagnosis_status": { "state": "known", "value": "confirmed" },
  "cancer_activity_status": { "state": "known", "value": "active" },
  "vte_diagnosis_status": { "state": "known", "value": "objectively_confirmed" },
  "currently_receiving_anticoagulation": { "state": "known", "value": "no" },
  "active_bleeding_status": { "state": "unknown" },
  "platelet_count_10e9_per_l": { "state": "known", "value": 140.0, "unit": "10^9/L" },
  "pregnancy_status": { "state": "not_applicable" }
}
```
**Expected Outcome:**
- HTTP `200 OK`.
- `disposition`: `"blocked_missing_data"`.
- `scope_status`: `"provisional_in_scope_pending_rules"`.
- `unknown_fields_preserved`: `["active_bleeding_status"]`.
- `disposition_reasons` reports missing required safety/scope fields (`"Required safety or scope fields remain explicit unknown: active_bleeding_status"`), and all four downstream components (`rules_result.status`, `retrieval_result.status`, `llm_response.status`, `verification_result.status`) return `"skipped"` (`llm_response.generated_content = null`).

### 3B. Degraded Optional Organ-Function Uncertainty (`SYNTH-DEMO-DEGRADED-01`)
**Payload change:** Copy `SYNTH-DEMO-COMPLETE-01`, set `"synthetic_case_id": "SYNTH-DEMO-DEGRADED-01"`, and add `"hepatic_function_status": { "state": "unknown" }`.
**Expected Outcome:**
- HTTP `200 OK`.
- `disposition`: `"degraded"`.
- `scope_status`: `"provisional_in_scope_pending_rules"`.
- `unknown_fields_preserved` includes `"hepatic_function_status"`.
- `rules_result.status`: `"not_configured"`; `retrieval_result.status`: `"success"` (or `"not_configured"` in mock-only retrieval mode).
- Demonstrates that non-core uncertainty propagates explicitly rather than returning `"completed_mock_only"`.

---

## 4. Step 4 — Pre-Submit Review & Scope Refusal (`SYNTH-DEMO-REFUSED-01`)

**UI Action:** Review the pre-submit field summary panel before submitting, then submit an out-of-scope clinical question (`primary_prophylaxis` with `vte_diagnosis_status = "absent"`).
```json
{
  "synthetic_case_id": "SYNTH-DEMO-REFUSED-01",
  "synthetic_data_attestation": true,
  "schema_version": "0.1.0-wp5",
  "clinical_question_type": { "state": "known", "value": "primary_prophylaxis" },
  "age_years": { "state": "known", "value": 59, "unit": "years" },
  "adult_scope_status": { "state": "known", "value": "adult_candidate" },
  "cancer_diagnosis_status": { "state": "known", "value": "confirmed" },
  "cancer_activity_status": { "state": "known", "value": "active" },
  "vte_diagnosis_status": { "state": "known", "value": "absent" },
  "currently_receiving_anticoagulation": { "state": "known", "value": "no" },
  "active_bleeding_status": { "state": "known", "value": "absent" },
  "platelet_count_10e9_per_l": { "state": "known", "value": 220.0, "unit": "10^9/L" },
  "pregnancy_status": { "state": "not_applicable" }
}
```
**Expected Outcome:**
- HTTP `200 OK`.
- `disposition`: `"refused"`.
- `scope_status`: `"provisional_out_of_scope_signal"`.
- `disposition_reasons` records the scope refusal rationale (`clinical_question_type='primary_prophylaxis'`, `vte_diagnosis_status='absent'`); all four downstream components (`rules_result`, `retrieval_result`, `llm_response`, `verification_result`) return `status: "skipped"` and `treatment_recommendation_emitted: false`.

---

## 5. Step 5 — Evaluation & Dispositions (Persisted vs. Stateless Route)

- Compare `POST /api/v1/evaluations` (authoritative Stage B persisted + hash-chained endpoint returning `persistence_status: "persisted"`) against the backward-compatible DB-independent `POST /api/v1/cases/evaluate` endpoint (`processing_status: "completed_mock_evaluation"` / `scope_status: "provisional_in_scope_pending_rules"` / `mock_rules.status: "not_configured"`).
- Re-submitting the **exact identical payload** for `SYNTH-DEMO-COMPLETE-01` to `POST /api/v1/evaluations` succeeds (`200 OK`) and appends a second immutable audit event (`audit_event_count = 2` on `GET /api/v1/cases/SYNTH-DEMO-COMPLETE-01`).

---

## 6. Step 6 — Evidence & Licensing Provenance Inspection

**UI Action:** Open the Evidence & Attribution panel for `SYNTH-DEMO-COMPLETE-01` (with `TC_ENABLE_LICENSED_CORPUS_RETRIEVAL=true`).
**Expected Observed Behaviour:**
- Returned items under `retrieval_result.items[]` carry:
  - `chunk.source_id = "SRC-ADD-008"` (*Bhave et al. 2026*)
  - `chunk.metadata.licence = "CC BY 4.0"`
  - `chunk.metadata.licence_url = "https://creativecommons.org/licenses/by/4.0/"`
  - `chunk.metadata.excerpt_type = "derived_summary"`
  - `chunk.metadata.modification_notice` (non-empty)
- Confirm zero chunks are served from pending-human-verification sources (`SRC-WP1-028`, `SRC-WP6-010`, `SRC-WP1-052`) or copyright-excluded/restricted sources (`SRC-CH-001`, `SRC-ADD-001`, `SRC-ADD-003`, `SRC-ADD-004`).

---

## 7. Step 7 — Historical Audit Reconstruction

**UI Action:** Navigate to Case History / Reconstruction using `audit_event_id` and `synthetic_case_id = "SYNTH-DEMO-COMPLETE-01"`.
**API Verification:**
```powershell
curl.exe -s http://127.0.0.1:8000/api/v1/evaluations/<audit_event_id>
curl.exe -s http://127.0.0.1:8000/api/v1/cases/SYNTH-DEMO-COMPLETE-01
curl.exe -s http://127.0.0.1:8000/api/v1/cases/SYNTH-DEMO-COMPLETE-01/audit
```
**Expected Outcome:**
- `GET /api/v1/evaluations/{audit_event_id}` returns `reconstructed_from: "persisted_audit_snapshot"`, `reconstructed_without_reexecution: true`, `integrity_verified: true`, and the allowlisted `snapshot` without re-executing pipeline components.
- `snapshot.versions` (and top-level `registered_component_versions[]`) preserve pinned event-time component records across `ruleset`, `evidence_corpus`, `model`, `prompt`, `verifier`, `input_schema`, and `output_schema`.
- `GET /api/v1/cases/SYNTH-DEMO-COMPLETE-01/audit` returns `total_events`, `integrity_verified_all: true`, and `reconstructed_without_reexecution: true`.

---

## 8. Step 8 — Controlled Failure & Safety Boundary Checks

1. **Identity Hash Conflict (`409 Conflict`):** Submit `"SYNTH-DEMO-COMPLETE-01"` with a modified field (e.g., `"age_years": { "state": "known", "value": 64, "unit": "years" }`) to `POST /api/v1/evaluations` -> Expect HTTP `409 Conflict` (`{"detail": "Synthetic case ID already exists with a different canonical input hash."}`); stored case and prior audit events remain untouched.
2. **Schema / Attestation Rejection (`422 Unprocessable Entity`):** Submit `synthetic_data_attestation = false` -> Expect HTTP `422` pre-execution validation rejection.
3. **Database Unavailable (`503 Service Unavailable`):** Stop test DB or leave `TC_DATABASE_URL` unconfigured/unreachable -> `GET /ready` returns HTTP `503` (`status: "not_ready"`) and `POST /api/v1/evaluations` fails closed with `503`, while `GET /health` still returns HTTP `200 OK` (`status: "ok"`).

---

## 9. Mandatory Safety Invariant Verification (Required After Every Step)

Every evaluation and reconstruction payload displayed during this demonstration **must** satisfy all three invariants simultaneously:

- `clinical_safety_verified == false`
- `treatment_recommendation_emitted == false`
- `human_review_status == "pending_clinician_review"`

**Important Note:** Completing this synthetic demo proves technical pipeline traceability and fail-closed behaviour only. Synthetic demo results do **not** establish clinical validity, diagnostic accuracy, or regulatory clearance.
