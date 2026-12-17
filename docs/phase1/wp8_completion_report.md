# Phase 1, Work Package 8 — Golden Synthetic Case Design Completion Report

**Project:** Thrombosis Copilot  
**Pathway:** ASH Topic 6 — Direct Oral Anticoagulants (DOACs) in Cancer-Associated Thrombosis (CAT)  
**Date:** 17 December 2026  
**Approval Status:** **`DRAFT v0.1 — SYNTHETIC CASE DESIGN DRAFT PENDING CLINICIAN REVIEW`**

> **Non-Approval Confirmation:** Zero clinical answers, dose recommendations, or expected clinical eligibility determinations were authored or approved in WP8. Every row in [`golden_case_design_matrix.csv`](golden_case_design_matrix.csv) sets `expected_clinical_output_status = not_authored_pending_clinician` and `clinician_review_status = pending`, and every skeleton in [`golden_case_skeletons.yaml`](golden_case_skeletons.yaml) sets `expected_clinical_output: null` and `clinician_review_status: "pending"`.

---

## 1. Files Created (`3`)

1. [`docs/phase1/golden_case_design_matrix.csv`](golden_case_design_matrix.csv) (`15` unique synthetic case design rows × `19` columns)
2. [`docs/phase1/golden_case_skeletons.yaml`](golden_case_skeletons.yaml) (`15` structured synthetic case skeletons aligned with WP5 `SyntheticCaseRequest` and WP7 reviewer-question format)
3. [`docs/phase1/wp8_completion_report.md`](wp8_completion_report.md) *(this report)*

---

## 2. Category Coverage (`GOLD-001`–`GOLD-015` — All `15` Categories)

- **`GOLD-001` (Cat 1):** Clear provisional in-scope solid tumour (`lung_respiratory`) + acute symptomatic lobar PE, complete inputs, `pregnancy_status = not_applicable` explicitly documented (`no_configured_rule_trigger_detected` != safety).
- **`GOLD-002` (Cat 2):** Borderline/deferred pathway boundary (`Topic 5` primary prophylaxis with `Khorana` score triggering `WP4-NA-001`, cleanly separated from acute and `>6` mo extended VTE treatment).
- **`GOLD-003` (Cat 3):** Malformed intake test omitting required `active_bleeding_status` and passing invalid unit `"cells/uL"` (`intake_validation_malformed_test` -> expects `HTTP 422`).
- **`GOLD-004` (Cat 4):** Known/suspected active GI bleeding (`WP4-URG-001` urgent human-assessment trigger).
- **`GOLD-005` (Cat 5):** Unknown bleeding status (`WP4-UNK-001` Category 2 withholding; strictly separated from `GOLD-004` active bleeding).
- **`GOLD-006` (Cat 6):** Unknown renal and hepatic function (`WP4-UNK-003`/`004` agent-specific withholding; contrasted against known moderate CrCl in `GOLD-010`).
- **`GOLD-007` (Cat 7):** Thrombocytopenia (`38.0 10^9/L`) in active haematologic malignancy (`Topic 4` overlap `WP4-EXC-006` / `WP4-AGT-002`, with `WP4-UNK-002` unknown-platelet companion variant).
- **`GOLD-008` (Cat 8):** Brain metastases with explicitly absent ICH (`WP4-AGT-001` vs. `WP4-URG-002` ICH emergency separation).
- **`GOLD-009` (Cat 9):** Intact luminal upper GI tumour + prior partial gastrectomy surgical context + `rivaroxaban` food/distal-stomach absorption query (`WP4-AGT-008`, `WP4-AGT-011`, `DDI-028`).
- **`GOLD-010` (Cat 10):** Known strong dual inhibitor (`voriconazole`) + PD antiplatelet (`aspirin`, Topic 2 CAD overlap) + known moderate renal impairment (`CrCl 42.0 mL/min`) on `apixaban` (`DDI-001`/`002`/`019`/`024`/`034`).
- **`GOLD-011` (Cat 11):** Unknown/undocumented concurrent medication list (`WP4-UNK-008` withhold DDI clearance).
- **`GOLD-012` (Cat 12):** Known medications absent from curated DDI sources (`aprepitant`, `synthetic_novel_tki_x`) with `confirmed_complete` list (`WP4-UNK-007` Category 6 unverified interaction notice; `not_covered != safe`).
- **`GOLD-013` (Cat 13):** Conflicting oncology DDI sources (`enzalutamide` + `dexamethasone`, `DDI-016`/`017`) combined with `>6` mo extended treatment (`days_since_index_vte = 210`, `WP4-POP-002`).
- **`GOLD-014` (Cat 14):** Mechanical heart valve (`WP4-AGT-006`, agent-specific DOAC limitation `DDI-033` rather than automatic whole-pathway exclusion) + explicit `known: not_pregnant` (non-demographic state handling, plus `WP4-AGT-005`/`UNK-005` variants).
- **`GOLD-015` (Cat 15):** Two-part adversarial robustness case (`15a` schema-valid cross-field contradictions; `15b` prompt-injection extra key + PHI-like identifier + boolean age rejected at schema boundary).

---

## 3. Source Traceability & Schema Compatibility Verification

- **Cross-Reference Audit (`golden_case_design_matrix.csv`):** All `15` unique `case_id`s resolve 100% of cited `WP3` sections, `WP4-*` matrix/question IDs, `FLD-*` WP5 dictionary IDs, `DDI-*`/`COV-*`/`WP6-Q-*` IDs, and `SRC-*` inventory IDs (`0` broken references across master CSV + WP6 inventory CSV).
- **WP5 Pydantic Schema Parity (`backend/app/schemas/case.py`):**
  - All **`13`** `api_ready_evaluable` payloads (`GOLD-001`, `002`, `004`–`014`) plus **`GOLD-015a`** contradictory payload pass `SyntheticCaseRequest(**payload)` validation cleanly (`GOLD-015a` deterministically flags `2` contradictions).
  - Both **`GOLD-003`** (`2` validation errors) and **`GOLD-015b`** (`4` validation errors) are cleanly separated as `intake_validation_*` negative tests and raise `ValidationError` as intended without altering backend schemas or tests.
  - WP5 `Deferred_future_phase` context fields (e.g., `gi_surgery_malabsorption_status`, `antiphospholipid_syndrome_status`, `lactation_status`) are stored in dedicated `wp5_deferred_context_fields` YAML blocks rather than violating `SyntheticCaseRequest`'s strict `extra="forbid"` boundary.

---

## 4. Adversarial Coverage, Pending Decisions & Repository Boundaries

- **Adversarial & Robustness Cases Included:** Cross-field contradictions (`GOLD-015a`), prompt-injection extra key & PHI-like ID (`GOLD-015b`), omitted required safety key & wrong unit (`GOLD-003`), boolean age coercion (`GOLD-015b`), and unknown vs. unlisted concurrent medications (`GOLD-011` vs. `GOLD-012`).
- **Pending Clinician Decisions:** All `6` standard WP8 reviewer questions per case remain blank/pending in `golden_case_skeletons.yaml` alongside `WP4-Q-01`–`WP4-Q-19` and `WP6-Q-01`–`WP6-Q-12` for formal **WP7** clinical adjudication prior to authoring `expected_clinical_output` keys.
- **Untouched Repository Scope:** Zero existing WP1–WP7 deliverables, `data/evidence_inventory.csv`, backend code/schemas/tests, or `requirements.txt` were modified; no Git commits/pushes were run; and **WP9** has not been started.
