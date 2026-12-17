# Thrombosis Copilot — Phase 1, WP5: Input Specification (`DRAFT v0.1`)

**Project:** Thrombosis Copilot  
**Clinical Pathway:** ASH Topic 6 — Direct Oral Anticoagulants (DOACs) in Cancer-Associated Thrombosis (CAT)  
**Companion Machine-Readable Dictionary:** [`docs/phase1/wp5_field_dictionary.csv`](wp5_field_dictionary.csv) (`57` candidate fields across Domains A–F)  
**Upstream Baselines:** WP3 ([`wp3_clinical_workflow.md`](wp3_clinical_workflow.md) `DRAFT v0.6`), WP4 ([`wp4_population_exclusion_matrix.md`](wp4_population_exclusion_matrix.md) `DRAFT v0.2`, [`wp4_open_clinical_questions.md`](wp4_open_clinical_questions.md) `DRAFT v0.2`), Phase 0 Scope & Regulatory Docs  
**Date:** 17 December 2026  
**Approval Status:** **`DRAFT v0.1 — PROVISIONAL SPECIFICATION PENDING CLINICIAN REVIEW (WP7)`**

> **Non-Clinical-Use & Boundary Notice:**  
> Thrombosis Copilot is a **research prototype using synthetic patient profiles only**. All field classifications, requirement levels, conditional dependencies, and validation rules below are **provisional engineering and research-workflow specifications**. Zero clinical eligibility rules, numerical thresholds, laboratory staleness windows, drug-interaction classifications, or treatment recommendations are finalized or clinically approved in WP5.  
> *"The LLM explains, the rules engine decides, and the system refuses when it cannot do either safely."*

---

## 1. Scope and Provisional Assumptions

1. **Pathway Scope:** Supports structured intake for synthetic cases routed toward **ASH Topic 6 (DOACs in active-cancer acute VTE)** while explicitly identifying out-of-scope signals (e.g., paediatric age candidates, absence of active cancer, Topic 5 primary prophylaxis, isolated Topics 1 & 3 / standalone AF) and unresolved clinical overlaps (e.g., Topic 2 arterial + VTE overlap, Topic 4 haematologic malignancies, extended `>6` months anticoagulation, incidental/CVC/breakthrough VTE).
2. **Provisional Requirement Status Rule:** No clinical input field is marked clinically approved or permanently universally mandatory prior to clinician resolution in WP7 (`WP4-Q-01`–`WP4-Q-19`). Candidate baseline safety inputs remain explicitly flagged `required_provisional` or `agent_specific_provisional` so the rules/intake design never conflates an early specification draft with clinician approval.
3. **No Threshold or Staleness Invention:** Numeric sanity bounds in WP5 check only basic physical plausibility (e.g., `age_years` between `0.0` and `120.0`, non-negative `platelet_count_10e9_per_l`, positive `serum_creatinine_mg_dl`). Clinical cut-offs (e.g., thrombocytopenia bounds, CrCl vs. eGFR selection, Child–Pugh exclusions, weight extremes, lab staleness windows) are **not** encoded here and report `not_evaluated_policy_pending_wp7`.
4. **Prohibition on Demographic Inference:** Clinical states—especially `pregnancy_status` and `lactation_status`—must **never** be inferred from sex, gender, age, or demographic attributes. Only explicitly documented clinical states are valid.
5. **No Interaction Database in WP5:** Domain E captures medication exposure and completeness (`WP4-UNK-008`) without declaring any co-medication safe or unsafe. Curated oncology DDI sources and official labels are strictly deferred to **WP6**.
6. **Walking Skeleton Alignment:** A subset (`Yes_request` / `Yes_per_field_provenance` / `Yes_response_or_audit` in [`wp5_field_dictionary.csv`](wp5_field_dictionary.csv)) is implemented immediately in the backend walking skeleton (`POST /api/v1/cases/evaluate`), while detailed sub-fields (`Deferred_future_phase`) are locked in the specification and dictionary without overbuilding unapproved UI or database complexity prematurely.

---

## 2. Field Classification & Requirement Tiers

Every candidate field in [`docs/phase1/wp5_field_dictionary.csv`](wp5_field_dictionary.csv) belongs to one of six domains (`A`–`F`, **`57` total fields**) and carries one of six provisional requirement tiers:

| Domain | Scope | Field Count | Field IDs |
|---|---|---:|---|
| **A. Case Identification & Scope** | Synthetic envelope, attestation, pathway question, age/scope, cancer/VTE confirmation & timing | **11** | `FLD-A-001`–`FLD-A-011` |
| **B. Cancer Information** | Cancer activity, solid vs. haematologic (`Topic 4`), tumour site, GI/GU mucosal & CNS status | **6** | `FLD-B-001`–`FLD-B-006` |
| **C. VTE Information** | Anatomical category, symptomatic/incidental, CVC, diagnostic method, phase, overlap, risk-score guard | **8** | `FLD-C-001`–`FLD-C-008` |
| **D. Bleeding & Clinical Safety Context** | Active/prior bleed, ICH, platelets, renal panel/CrCl/eGFR/dialysis, hepatic/Child–Pugh, weight/BMI, pregnancy/lactation, valve, APS, GI surgery/emesis, queried agent | **20** | `FLD-D-001`–`FLD-D-020` |
| **E. Medication & Interaction Context** | Current anticoagulant, concurrent medications, completeness status, oncology therapies, notes, reconciliation date | **6** | `FLD-E-001`–`FLD-E-006` |
| **F. Provenance & Data Quality** | Input source, UTC timestamp, derivation mode, staleness policy marker, contradictions, missingness summary | **6** | `FLD-F-001`–`FLD-F-006` |
| **Total** | | **57** | **`11 + 6 + 8 + 20 + 6 + 6 = 57`** |

### Walking-Skeleton Representation Split (`57` Dictionary Fields vs. `31` Request Fields)
| Walking-Skeleton Status | Count | Where Implemented / Why Excluded |
|---|---:|---|
| **`Yes_request`** | **31** | Modeled in [`SyntheticCaseRequest`](../../backend/app/schemas/case.py) (`synthetic_case_id`, `synthetic_data_attestation`, plus `29` core/branch clinical inputs; accompanied by `schema_version` and `case_provenance` structural envelope attributes). |
| **`Yes_per_field_provenance`** | **3** | `input_source`, `recorded_at`, `derivation_mode` (`FLD-F-001`–`003`) implemented inside [`InputProvenance`](../../backend/app/schemas/case.py) at case level and optionally per field. |
| **`Yes_response_or_audit`** | **3** | `lab_staleness_status`, `contradictory_input_indicators`, `missing_information_indicators` (`FLD-F-004`–`006`) deterministically computed in `MissingUnknownSummary`. |
| **`Deferred_future_phase`** | **20** | Intentionally deferred from the walking skeleton (`5` optional, `11` conditional, and `4` agent-specific fields such as `egfr_ml_min_1_73m2`, `dialysis_status`, `child_pugh_class`, `lactation_status`, `antiphospholipid_syndrome_status`, `gi_surgery_malabsorption_status`, `current_anticoagulant`, measurement dates, and `body_weight_kg`/`bmi_kg_m2`) pending WP6 labels and WP7 clinician decisions. |
| **Total** | **57** | **`31 + 3 + 3 + 20 = 57`** |

### Requirement Tier Definitions
- **`required_structural`** (`5`): Engineering/governance envelope fields (`synthetic_case_id`, `synthetic_data_attestation`, `input_source`, `recorded_at`, `derivation_mode`) required to maintain synthetic-data traceability and deterministic audit logging (audit hashes track canonical payload representation only and are not proof of cryptographic immutability or clinical authenticity).
- **`required_provisional`** (`9`): Candidate core intake fields (`clinical_question_type`, `age_years`, `adult_scope_status`, `cancer_diagnosis_status`, `vte_diagnosis_status`, `currently_receiving_anticoagulation`, `active_bleeding_status`, `platelet_count_10e9_per_l`, `pregnancy_status`) pending WP7 confirmation. **Note:** structural presence is requested at intake, but a clinically uncollected parameter MUST pass explicit `state="unknown"` rather than omitting or assuming normal!
- **`conditional_provisional`** (`21`): Fields triggered by an upstream state (e.g., `vte_event_context`, `days_since_index_vte`, `cancer_activity_status`, `malignancy_category`, `cancer_primary_site`, `gi_gu_involvement`, `intracranial_malignancy_status`, `vte_anatomical_category`, `vte_presentation_mode`, `catheter_related_context`, `vte_diagnostic_confirmation_method`, `treatment_phase`, `previous_bleeding_history`, `suspected_intracranial_haemorrhage`, `platelet_measurement_date`, `renal_measurement_date`, `child_pugh_class`, `body_weight_kg`, `lactation_status`, `current_anticoagulant`, `medication_reconciliation_date`).
- **`agent_specific_provisional`** (`10`): Parameters governing specific DOAC vs. parenteral evaluations without forcing blanket whole-pathway exclusion (`serum_creatinine_mg_dl`, `creatinine_clearance_ml_min`, `egfr_ml_min_1_73m2`, `dialysis_status`, `hepatic_function_status`, `mechanical_heart_valve_status`, `antiphospholipid_syndrome_status`, `gi_surgery_malabsorption_status`, `concurrent_medications`, `medication_list_completeness`).
- **`optional_provisional`** (`9`): Helpful clinical/contextual metadata (`age_representation`, `index_vte_date`, `current_cancer_treatment_summary`, `concurrent_arterial_or_af_overlap`, `external_risk_score_supplied`, `bmi_kg_m2`, `queried_or_candidate_agent`, `documented_cancer_therapies`, `known_interaction_concern_note`).
- **`system_generated`** (`3`): Deterministic outputs populated by the backend (`lab_staleness_status`, `contradictory_input_indicators`, `missing_information_indicators`). (`5 + 9 + 21 + 10 + 9 + 3 = 57` total fields.)

### Intended Usage Taxonomy
Each field maps to one or more explicit downstream functions in [`wp5_field_dictionary.csv`](wp5_field_dictionary.csv):
- `workflow_context` (routing, intake display, case framing)
- `safety_check` (scope validation, missing-data withholding, contradiction checks, future WP4–WP6 rules)
- `retrieval` (future hybrid RAG filtering by phase, site, agent, or risk gap)
- `audit_metadata` (reproducibility hashes, provenance, non-PHI trace)

---

## 3. Data Types and Canonical Units

All numeric fields specify strict, non-ambiguous canonical units to avoid downstream unit confusion:

| Field ID | Field Name | Data Type | Canonical Unit | Sanity Bounds *(Plausibility Only — Not Clinical Thresholds)* |
|---|---|---|---|---|
| `FLD-A-004` | `age_years` | `number` | `years` | `0.0 <= value <= 120.0` |
| `FLD-A-010` | `index_vte_date` | `date` | `ISO-8601 date` | `YYYY-MM-DD` (synthetic) |
| `FLD-A-011` | `days_since_index_vte` | `integer` | `days` | `value >= 0` |
| `FLD-D-004` | `platelet_count_10e9_per_l` | `number` | `10^9/L` *(equiv. `x10^3/uL`)* | `0.0 <= value <= 2000.0` |
| `FLD-D-005` | `platelet_measurement_date` | `date` | `ISO-8601 date` | `YYYY-MM-DD` |
| `FLD-D-006` | `serum_creatinine_mg_dl` | `number` | `mg/dL` | `0.0 < value <= 30.0` |
| `FLD-D-007` | `creatinine_clearance_ml_min` | `number` | `mL/min` | `0.0 < value <= 300.0` |
| `FLD-D-008` | `egfr_ml_min_1_73m2` | `number` | `mL/min/1.73m2` | `0.0 < value <= 200.0` |
| `FLD-D-009` | `renal_measurement_date` | `date` | `ISO-8601 date` | `YYYY-MM-DD` |
| `FLD-D-013` | `body_weight_kg` | `number` | `kg` | `0.0 < value <= 500.0` |
| `FLD-D-014` | `bmi_kg_m2` | `number` | `kg/m2` | `5.0 < value <= 150.0` |
| `FLD-E-006` | `medication_reconciliation_date` | `date` | `ISO-8601 date` | `YYYY-MM-DD` |
| `FLD-F-002` | `recorded_at` | `datetime` | `ISO-8601 datetime` | Timezone-aware UTC timestamp |

**Boolean / numeric strictness invariant:** JSON booleans (`true`/`false`) are rejected on numeric fields (no silent coercion of `True -> 1.0`). When a numeric field includes an optional explicit `unit` attribute, passing a mismatched unit (e.g., `"cells/uL"` instead of `"10^9/L"` or `"umol/L"` instead of `"mg/dL"`) returns an HTTP `422` validation error unless future unit conversion is explicitly built and audited.

---

## 4. Explicit Three-State Data Rules (`known`, `unknown`, `not_applicable`)

Consistent with [`backend/app/schemas/evaluation.py`](../../backend/app/schemas/evaluation.py) (`FieldState`) and WP3 Section D.1:

1. **`known`**: An explicit non-null value is supplied (matching the field's type, enum/range constraints, and canonical unit), together with provenance (`input_source`, `recorded_at`, `derivation_mode`).
2. **`unknown`**: Relevant to the patient profile, but missing, unmeasured, pending diagnostic/laboratory return, undocumented, or uncertain (`value = None`).
3. **`not_applicable`**: Explicitly documented as structurally inapplicable to the patient or phase (`value = None`).

### Non-Negotiable Safety Rules on Data States
- **Never convert missing or `unknown` fields into `"normal"`, negative, or absent findings.**
- **`unknown` bleeding status != absent bleeding:** Routes to withholding (`WP4-UNK-001`), never treated as no bleeding and never auto-escalated as active haemorrhage (`WP4-URG-001`).
- **`unknown` renal, hepatic, or platelet status != normal organ function:** Blocks affected agent-specific safety evaluation (`WP4-UNK-002`, `WP4-UNK-003`, `WP4-UNK-004`) without inventing automatic whole-pathway exclusion.
- **`unknown` concurrent medication list != no interacting drugs:** Withholds DDI clearance (`WP4-UNK-008`). Even when a `known` list is empty (`[]`), `medication_list_completeness` (`FLD-E-003`) MUST read `confirmed_complete`.
- **Four explicit `pregnancy_status` (`FLD-D-015`) & `lactation_status` (`FLD-D-016`) states:**
  1. `state="known", value="pregnant"` (or `"lactating"`)
  2. `state="known", value="not_pregnant"` (or `"not_lactating"`)
  3. `state="unknown", value=None`
  4. `state="not_applicable", value=None` *(strictly permitted ONLY when explicitly clinically documented; **never** inferred from sex, gender, or demographics alone)*.

### Fields Where `not_applicable` Is Explicitly Disallowed
Every field below carries `supports_not_applicable = No` in [`wp5_field_dictionary.csv`](wp5_field_dictionary.csv) because `not_applicable` would misrepresent missingness or bypass safety checks:
- **Structural governance:** `FLD-A-001` (`synthetic_case_id`), `FLD-A-002` (`synthetic_data_attestation`), `FLD-F-001`–`FLD-F-003` (`input_source`, `recorded_at`, `derivation_mode`), `FLD-F-005`–`FLD-F-006` (`contradictory_input_indicators`, `missing_information_indicators`).
- **Universal case/scope prerequisites:** `FLD-A-003` (`clinical_question_type`), `FLD-A-004` (`age_years`), `FLD-A-006` (`adult_scope_status`), `FLD-A-007` (`cancer_diagnosis_status`), `FLD-A-008` (`vte_diagnosis_status`).
- **Universal clinical safety parameters (use `unknown` when unassessed):** `FLD-C-005` (`currently_receiving_anticoagulation`), `FLD-C-007` (`concurrent_arterial_or_af_overlap`), `FLD-D-001` (`active_bleeding_status`), `FLD-D-002` (`previous_bleeding_history`), `FLD-D-003` (`suspected_intracranial_haemorrhage`), `FLD-D-004` (`platelet_count_10e9_per_l`), `FLD-D-006`–`FLD-D-008` (renal metrics), `FLD-D-010` (`dialysis_status`), `FLD-D-011` (`hepatic_function_status`), `FLD-D-013`–`FLD-D-014` (`body_weight_kg`, `bmi_kg_m2`), `FLD-D-017` (`mechanical_heart_valve_status`), `FLD-D-018` (`antiphospholipid_syndrome_status`), `FLD-D-019` (`gi_surgery_malabsorption_status`), `FLD-E-002` (`concurrent_medications`), `FLD-E-003` (`medication_list_completeness`).

---

## 5. Validation Behaviour, Missing-Data Handling, & Contradictions

### 5.1 Structural Validation Errors (`HTTP 422` Rejection)
The Pydantic v2 boundary must reject malformed requests before any downstream component executes:
- Missing required structural envelope (`synthetic_case_id`, `synthetic_data_attestation`, `schema_version`, or core field slots).
- `synthetic_data_attestation` missing or `False`.
- State/value invariant violation (`state="known"` with `value=None`, or `state in {"unknown", "not_applicable"}` with `value is not None`).
- Using `state="not_applicable"` on any field where `supports_not_applicable = No`.
- Using disallowed enums (e.g., supplying `"primary_prophylaxis"` inside `treatment_phase` `FLD-C-006` — prophylaxis must enter via `clinical_question_type` and exit cleanly rather than masquerading as acute treatment).
- Non-empty/type/range/unit errors (wrong unit string, negative labs, booleans passed to floats, whitespace-only IDs).
- Empty `concurrent_medications = []` while `medication_list_completeness != "confirmed_complete"`.

### 5.2 Distinction: Missing Structural Fields vs. Explicitly `unknown` Clinical Fields
- **Omitted required structural fields** (e.g., omitting `active_bleeding_status` object entirely from JSON): rejected as malformed payload (`HTTP 422`) so callers cannot accidentally drop core safety gates.
- **Explicit `{"state": "unknown"}` clinical fields**: accepted as valid synthetic payloads, preserved verbatim in `missing_information_indicators.unknown_fields`, and routed to missing-data withholding behaviour (`WP4-UNK-001`–`008`).
- **Omitted optional/conditional fields**: accepted if optional in current phase and listed separately in `missing_information_indicators.omitted_optional_fields` (never coalesced into `unknown_fields` or assumed normal).

### 5.3 Deterministic Contradiction Detection
When multiple valid individual fields combine into contradictory clinical assertions (e.g., `cancer_diagnosis_status = "absent"` with `cancer_activity_status = "active"`, `vte_diagnosis_status = "absent"` with `vte_event_context = "acute_initial"`, `active_bleeding_status = "absent"` with `suspected_intracranial_haemorrhage = "active_or_suspected"`, `currently_receiving_anticoagulation = "no"` with `current_anticoagulant = "apixaban"`), the validation/intake check flags explicit entries in `contradictory_input_indicators` (`FLD-F-005`) and prevents positive pathway entry until resolved.

### 5.4 Missing-Data & Score-Applicability Mapping to WP4
- `WP4-UNK-001` → `FLD-D-001` (`active_bleeding_status == unknown`)
- `WP4-UNK-002` → `FLD-D-004` (`platelet_count_10e9_per_l == unknown`)
- `WP4-UNK-003` → `FLD-D-006`, `FLD-D-007`, `FLD-D-008` (all baseline renal metrics `unknown`)
- `WP4-UNK-004` → `FLD-D-011` (`hepatic_function_status == unknown`) or `known_hepatic_impairment` + `FLD-D-012` (`child_pugh_class == unknown`)
- `WP4-UNK-005` → `FLD-D-015` (`pregnancy_status == unknown`)
- `WP4-UNK-006` → `FLD-A-006`, `FLD-A-007`, `FLD-A-008`, `FLD-B-001` (uncertain adult/cancer/VTE status)
- `WP4-UNK-007` → `FLD-E-005` / future WP6 uncurated co-medication (`cannot assert "no interaction"`)
- `WP4-UNK-008` → `FLD-E-002`, `FLD-E-003` (`concurrent_medications == unknown` or incomplete list)
- `WP4-NA-001` → `FLD-C-008` (`external_risk_score_supplied` such as Khorana/Caprini/Rogers/HAS-BLED/CHA2DS2-VASc marked structurally `not_applicable` to acute CAT treatment)

---

## 6. Key Conditional Dependencies

| Trigger Condition | Dependent Fields Governed | Rule When Trigger Negative / Absent |
|---|---|---|
| `cancer_diagnosis_status = "confirmed"` (`FLD-A-007`) | `FLD-B-001`–`FLD-B-006` (activity, solid/haem category, site, GI/GU, CNS, cancer therapy summary) | `FLD-B-001`–`006` allow `not_applicable` ONLY if `cancer_diagnosis_status = "absent"`. |
| `vte_diagnosis_status = "objectively_confirmed"` (`FLD-A-008`) | `FLD-A-009`, `FLD-A-011`, `FLD-C-001`–`FLD-C-006` | Allow `not_applicable` ONLY if `vte_diagnosis_status = "absent"`. |
| `currently_receiving_anticoagulation = "yes_*"` (`FLD-C-005`) | `FLD-E-001` (`current_anticoagulant`), `vte_event_context = "breakthrough_on_therapy"` | If `currently_receiving_anticoagulation = "no"`, `FLD-E-001` may use `not_applicable` or `"none"`. |
| `platelet_count_10e9_per_l` is `known` (`FLD-D-004`) | `FLD-D-005` (`platelet_measurement_date`), `FLD-F-004` (`lab_staleness_status`) | `FLD-D-005` allows `not_applicable` ONLY when `FLD-D-004` is `unknown`. |
| Any renal lab (`FLD-D-006`–`008`) is `known` | `FLD-D-009` (`renal_measurement_date`), `FLD-F-004` (`lab_staleness_status`) | `FLD-D-009` allows `not_applicable` ONLY when all three renal labs are `unknown`. |
| `hepatic_function_status = "known_hepatic_impairment"` (`FLD-D-011`) | `FLD-D-012` (`child_pugh_class`) | If `no_known_hepatic_impairment`, `child_pugh_class` accepts `not_applicable`. |
| `concurrent_medications = []` (`FLD-E-002`) | `FLD-E-003` (`medication_list_completeness = "confirmed_complete"`) | Empty medication array is rejected unless completeness is explicitly `confirmed_complete`. |

---

## 7. Open Clinician Questions & Explicitly Deferred Decisions

Every WP5 clinical input policy question remains **open (`pending_clinician_review`)** and traces directly to [`docs/phase1/wp4_open_clinical_questions.md`](wp4_open_clinical_questions.md):

1. **Candidate universal baseline gate confirmation (`WP4-Q-01`, `WP4-Q-07`, `WP4-Q-09`, `WP4-Q-10`, `WP4-Q-11`, `WP4-Q-13`):** Confirm which `required_provisional` vs. `agent_specific_provisional` fields remain universally required before any pathway evaluation vs. blocking only specific DOAC options.
2. **Adult age threshold (`WP4-Q-01`):** Whether strict `<18` years applies uniformly or adolescent oncology exceptions exist (avoided in walking skeleton by separating `age_years` from explicit `adult_scope_status`).
3. **Renal metric selection (`WP4-Q-10`):** Whether Cockcroft–Gault `CrCl` (`FLD-D-007`) is mandatory, how `eGFR` (`FLD-D-008`) discrepancies are resolved, and whether measured `body_weight_kg` (`FLD-D-013`) is therefore universally required.
4. **Laboratory staleness windows (`WP4-Q-09`, `WP4-Q-10`, WP5/WP7):** Exact acceptable lookback windows (in hours/days) for platelet count, renal panel, hepatic panel, and medication reconciliation relative to chemotherapy or recent bleeding (`FLD-F-004` permanently returns `not_evaluated_policy_pending_wp7` for now).
5. **Phase & anatomic sub-branch inclusion (`WP4-Q-02`–`WP4-Q-06`, `WP4-Q-16`–`WP4-Q-19`):** Version 1 boundary choices for extended `>6`-month treatment, incidental subsegmental/splanchnic VTE, CVC thrombosis, breakthrough VTE, Topic 2/AF and Topic 4 overlaps, mechanical valves, dabigatran, GI surgery/non-surgical emesis, and triple-positive APS.
6. **Official drug labels & curated DDI tables (strictly deferred to WP6):** Authoritative renal/hepatic dosing cut-offs, P-gp/CYP3A4 drug lists, and food-effect requirements will be sourced in **WP6**, never fabricated inside WP5.
7. **Automated PHI screening enhancement (deferred engineering / legal WP7):** Structural regex sanity checks on synthetic identifiers act only as a secondary safeguard; legal/governance review of Phase 0 regulatory boundaries remains outstanding.
