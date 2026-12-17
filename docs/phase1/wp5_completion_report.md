# Phase 1, Work Package 5 & Technical Walking Skeleton — Completion Report

**Project:** Thrombosis Copilot  
**Clinical Pathway:** ASH Topic 6 — Direct Oral Anticoagulants (DOACs) in Cancer-Associated Thrombosis (CAT)  
**Date:** 17 December 2026  
**Approval Status:** **`DRAFT v0.1 — PROVISIONAL SPECIFICATION & NON-CLINICAL WALKING SKELETON PENDING CLINICIAN REVIEW (WP7)`**

---

## 1. WP5 Deliverables Created

1. [`docs/phase1/wp5_input_specification.md`](wp5_input_specification.md) — Structured provisional input specification covering Domains A–F, canonical units, explicit `known` / `unknown` / `not_applicable` behaviour, validation/contradiction invariants, conditional dependencies, open clinician questions (`WP4-Q-01`–`WP4-Q-19`), and deferred decisions (`WP6`/`WP7`).
2. [`docs/phase1/wp5_field_dictionary.csv`](wp5_field_dictionary.csv) — Machine-readable dictionary containing **`57` unique candidate fields** across **`22` columns** (`0` duplicate `field_id`s, `0` duplicate `field_name`s, **`31`** request fields mapped 1-to-1 to [`SyntheticCaseRequest`](../../backend/app/schemas/case.py), **`3`** per-field provenance fields, **`3`** system-generated fields, **`20`** deferred future-phase fields).
3. [`docs/phase1/wp5_completion_report.md`](wp5_completion_report.md) *(this report)*.

---

## 2. Field Dictionary Summary (`57` Fields)

- **By Domain:**
  - `A_case_identification_and_scope`: **11** (`FLD-A-001`–`FLD-A-011`)
  - `B_cancer_information`: **6** (`FLD-B-001`–`FLD-B-006`)
  - `C_vte_information`: **8** (`FLD-C-001`–`FLD-C-008`)
  - `D_bleeding_and_safety_context`: **20** (`FLD-D-001`–`FLD-D-020`)
  - `E_medication_and_interaction_context`: **6** (`FLD-E-001`–`FLD-E-006`)
  - `F_provenance_and_data_quality`: **6** (`FLD-F-001`–`FLD-F-006`)
- **By Provisional Requirement Status:**
  - `required_structural`: **5**
  - `required_provisional`: **9** *(awaiting WP7 clinician sign-off)*
  - `conditional_provisional`: **21**
  - `agent_specific_provisional`: **10**
  - `optional_provisional`: **9**
  - `system_generated`: **3**
- **Data-State Coverage:** Every field explicitly defines `supports_known`, `supports_unknown`, `supports_not_applicable`, and `not_applicable_rule`; **`30` fields disallow `not_applicable`** (`supports_not_applicable = No`), while `pregnancy_status` (`FLD-D-015`) and `lactation_status` (`FLD-D-016`) preserve all four explicit states without demographic inference. **`0` fields are marked clinically approved** (`49` `pending_clinician_review`, `8` `provisional_engineering`).

---

## 3. Important Provisional Assumptions & Unresolved Clinician Decisions

### Key Provisional Assumptions
1. **Provisional intake vs. clinician lock:** `required_provisional` fields require explicit JSON key presence (accepting `state="unknown"` when clinically uncollected), preventing silent omissions while keeping mandatory clinical gating open until WP7 review.
2. **No hardcoded age threshold:** `age_years` validates physical plausibility (`0.0–120.0 years`) alongside an explicit categorical `adult_scope_status` (`adult_candidate` / `paediatric_candidate` / `unknown`), deferring exact adolescent cutoffs to `WP4-Q-01`.
3. **No numerical thresholds or staleness windows:** Physical sanity checks only; clinical thrombocytopenia, renal (`CrCl` vs. `eGFR`), Child–Pugh, weight, and lab staleness bounds are NOT implemented (`lab_staleness_status` emits `"not_evaluated_policy_pending_wp7"` when labs are present).
4. **Canonical units only:** Numerical fields enforce canonical units (`years`, `days`, `10^9/L`, `mg/dL`, `mL/min`) without automatic unit conversion.

### Unresolved Clinician Decisions (`pending_clinician_review`)
All **19** questions in [`wp4_open_clinical_questions.md`](wp4_open_clinical_questions.md) (`WP4-Q-01`–`WP4-Q-19`) remain **`pending`**, alongside WP5 operational items:
- Confirmation of universal required intake panel vs. agent-specific withhold behaviour (`WP4-Q-07`, `WP4-Q-09`, `WP4-Q-10`, `WP4-Q-11`, `WP4-Q-13`).
- Renal metric selection (`Cockcroft–Gault CrCl` vs. `eGFR`, `WP4-Q-10`) and lab staleness lookback windows (`WP7`).
- Version 1 scope resolution for extended `>6` mo therapy (`WP4-Q-03`), incidental/splanchnic/subsegmental VTE (`WP4-Q-04`), CVC thrombosis (`WP4-Q-05`), breakthrough VTE (`WP4-Q-06`), Topic 2/AF and Topic 4 overlaps (`WP4-Q-02`, `WP4-Q-09`), mechanical valves (`WP4-Q-16`), GI surgery/emesis (`WP4-Q-17`), dabigatran (`WP4-Q-18`), and APS (`WP4-Q-19`).
- Official drug prescribing labels and oncology DDI authority (**WP6**).

---

## 4. Technical Walking Skeleton Architecture Implemented

Flow implemented cleanly inside `backend/app/`:

`SyntheticCaseRequest (Pydantic v2)` → `summarize_missing_and_states` & `assess_structural_scope` (`app/rules/scope.py`) → `run_mock_rules` (`app/rules/placeholder.py`) → `run_mock_retrieval` (`app/rag/placeholder.py`) → `build_case_audit_metadata` (`app/audit/metadata.py`) → `SyntheticCaseEvaluationResponse` via **`POST /api/v1/cases/evaluate`** (`app/api/cases.py`).

- **Modules created (`7` code + `1` test):**
  - `backend/app/schemas/case.py` (`SyntheticCaseRequest`, `_TriStateField`, `SyntheticCaseEvaluationResponse`, `CaseAuditMetadata`, `MissingUnknownSummary`, `MockRulesResult`, `MockRetrievalResult`)
  - `backend/app/rules/placeholder.py` & `backend/app/rules/scope.py` (plus `backend/app/rules/__init__.py`)
  - `backend/app/rag/placeholder.py` (plus `backend/app/rag/__init__.py`)
  - `backend/app/audit/metadata.py` (plus `backend/app/audit/__init__.py`)
  - `backend/app/api/cases.py` (`POST /api/v1/cases/evaluate`)
  - `backend/tests/test_cases.py` (`12` test invocations covering valid/invalid/unknown/not_applicable/contradiction/out-of-scope/determinism)
- **Modules modified (`2`):**
  - `backend/app/main.py` (mounted `cases_router` while preserving `GET /` and `GET /health`)
  - `backend/app/schemas/__init__.py` (exported case & health schemas)
- **Untouched deliverables & infra:** Zero WP1–WP4 docs, zero inventory CSV files, zero dependencies (`requirements.txt`), zero Dockerfiles/Compose, zero LLM/vector-DB calls, and zero clinical rules or treatment recommendations were added.

### Example Synthetic Request (`POST /api/v1/cases/evaluate`)
```json
{
  "synthetic_case_id": "SYNTH-TC-0001",
  "synthetic_data_attestation": true,
  "clinical_question_type": {"state": "known", "value": "acute_vte_treatment"},
  "age_years": {"state": "known", "value": 64, "unit": "years"},
  "adult_scope_status": {"state": "known", "value": "adult_candidate"},
  "cancer_diagnosis_status": {"state": "known", "value": "confirmed"},
  "cancer_activity_status": {"state": "known", "value": "active"},
  "vte_diagnosis_status": {"state": "known", "value": "objectively_confirmed"},
  "vte_event_context": {"state": "known", "value": "acute_initial"},
  "currently_receiving_anticoagulation": {"state": "known", "value": "no"},
  "active_bleeding_status": {"state": "unknown"},
  "platelet_count_10e9_per_l": {"state": "known", "value": 210.0, "unit": "10^9/L"},
  "pregnancy_status": {"state": "not_applicable"}
}
```

---

## 5. Verification Results & Limitations

- **`pytest -v`:** **`31 passed`** in `1.64s` (`19` existing tests across `test_config.py`, `test_evaluation.py`, `test_health.py` + `12` new parameterized/API tests in `test_cases.py`; `1` existing pre-approved `StarletteDeprecationWarning` on `httpx`/`testclient`).
- **`pip check`:** `No broken requirements found.`
- **WP5 CSV checks:** `57` rows × `22` columns parsed cleanly, `0` duplicate `field_id`s or `field_name`s, exact `31`-field 1-to-1 match between CSV `Yes_request` rows and `SyntheticCaseRequest` model fields.
- **Known Limitations:** Walking skeleton uses in-memory/per-request audit metadata return (no database persistence implemented yet), zero clinical rules/thresholds loaded (`status="not_configured"`), zero vector retrieval loaded (`evidence_references=[]`), no LLM call, no authentication, and no frontend UI yet. **WP6** has not been started.
