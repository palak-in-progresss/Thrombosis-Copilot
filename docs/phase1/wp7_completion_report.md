# Phase 1, Work Package 7 — Clinician Review Protocol Completion Report

**Project:** Thrombosis Copilot  
**Pathway:** ASH Topic 6 — Direct Oral Anticoagulants (DOACs) in Cancer-Associated Thrombosis (CAT)  
**Date:** 17 December 2026  
**Approval Status:** **`DRAFT v0.1 — PROCESS-DESIGN DRAFT PENDING REVIEWER AGREEMENT`**

> **Non-Approval Confirmation:** Zero clinical deliverables (`WP1`–`WP6`), clinical questions (`WP4-Q-01`–`19`, `WP6-Q-01`–`12`), or DDI classifications (`DDI-001`–`036`) have been reviewed, checked as clinically verified, or approved by a clinician. No clinical reviewer has been appointed or named in this draft.

---

## 1. Files Created (`4`)

1. [`docs/review_protocol.md`](../review_protocol.md) (`DRAFT v0.1`, Sections A–H covering governance roles, lifecycle transitions, 7-group review scope, 30–45 minute cadence, decision-log schema, provisional workload estimates & de-scoping controls, optional second-clinician sample audit, and safety/change-control rules)
2. [`docs/templates/clinical_decision_log_template.csv`](../templates/clinical_decision_log_template.csv) (reusable 11-column decision log CSV with 1 clearly labeled `draft` placeholder example row)
3. [`docs/templates/clinical_review_session_template.md`](../templates/clinical_review_session_template.md) (structured `30–45` minute pre-session/live/post-session checklist & metrics template)
4. [`docs/phase1/wp7_completion_report.md`](wp7_completion_report.md) *(this report)*

---

## 2. Review Lifecycle Summary

- **Primary Flow:** `draft` → `checked` → `clinician-approved` → `frozen for validation`
- **Exception / Governance States:** `deferred`, `rejected`, `superseded`
- **Enforced Transitions:**
  - `Author` prepares `draft`; **independent `Checker`** promotes `draft → checked` only after checking primary sources and access-status caveats.
  - Only a qualified **`Clinical Reviewer`** can set `clinician-approved`, `rejected`, or `deferred`.
  - **`Project Owner`** freezes verified consensus baselines (`frozen for validation`) under signed Clinical Reviewer confirmation and manages change requests (`→ superseded`).
  - Optional second-clinician sample audit (`15%–20%`, min `5–8` items) runs when a second clinician is available, without blocking single-reviewer operation if unavailable.

---

## 3. Proposed Review Agenda (`5` × `30–45` Min Sessions)

1. **Session 1 (`35–40 min`):** Intended Use, Pathway Boundaries & Clinical Workflow (Scope Groups `1` & `2`: `WP4-Q-01`–`06`)
2. **Session 2 (`40–45 min`):** Bleeding, CNS Tumours, Platelets, Renal/Hepatic Function & Input Gates (Scope Groups `3a` & `4`: `WP4-Q-07`–`10`, `WP4-Q-14`, `WP4-UNK-001`–`004`, `CrCl` vs. `eGFR`, lab staleness bounds)
3. **Session 3 (`35–40 min`):** Special Populations, Malignancy Sites, Guideline Hierarchy & Refusal Boundaries (Scope Groups `3b` & `6`: `WP4-Q-11`, `12`, `15`–`19`)
4. **Session 4 (`40–45 min`):** Drug Interactions, Oncology Regimens, Supportive Care & GI Delivery Limits (Scope Groups `5` & `6`: `WP6-Q-01`–`12`, `WP4-Q-13`, `WP4-Q-17`)
5. **Session 5 (`35–45 min`, post-WP8 drafting):** Golden & Red-Team Synthetic Test Suite Expected Outcomes (Scope Group `7`)

---

## 4. Provisional Estimated Workload vs. Actual Recorded Totals

*(All durations are author planning estimates only — not agreed clinician commitments.)*

- **Internal Author/Checker Prep Estimate:** **`~8.5–10.5 hours`** across Phase 0 / WP2–WP6 + upcoming WP8 packet prep.
- **Clinical Reviewer Time Estimate:** **`~3.5–4.0 hours` total** (`5` focused `30–45` minute sessions covering `31` open clinical questions [`19` `WP4-Q-*` + `12` `WP6-Q-*`] across `44` WP4 matrix/missing rows, `49` pending WP5 clinical fields, `36` DDI claims, and upcoming WP8 cases).
- **Actual Recorded Metrics (as of `2026-12-17`):** **`0` actual hours spent**, **`0` items reviewed**, **`0` approved**, **`0` rejected**, **`0` deferred** (`1` template-only `draft` example row in `clinical_decision_log_template.csv`).
- **De-scoping Mechanism:** If reviewer capacity is constrained, `WP4-Q-03` (`>6` mo), `WP4-Q-04` (incidental subsegmental/splanchnic), `WP4-Q-05` (CVC), `WP4-Q-18` (dabigatran), and contested oncology TKI/ARPI pairs default via explicit `deferred` status or specialist-escalation pauses in Version 1.

---

## 5. Unresolved Operational Questions

1. Appointment of a qualified **Clinical Reviewer** (physician or oncology/anticoagulation clinical pharmacist) and confirmation of available session cadence (`30–45` min blocks).
2. Availability of a **second clinician** for optional `15%–20%` independent sample auditing vs. proceeding with explicit single-reviewer sign-off.
3. Institutional procurement of restricted/abstract-only guideline full texts (`ASH 2021`, `ESMO 2023`, `ASCO 2023`, `NCCN`, `TacDOAC`) and India **CDSCO** approved product inserts (`SRC-WP6-009`, `WP6-Q-12`) prior to freezing clinical rules.
4. Phase 0 regulatory applicability confirmation alongside legal counsel ([`docs/regulatory_notes.md`](../regulatory_notes.md)).

---

## 6. Verification & Strict Boundary Confirmation

- **CSV Template Validation:** `docs/templates/clinical_decision_log_template.csv` verified cleanly (`11` columns, RFC-4180 compliant, `0` approved rows).
- **Scope & Repository Integrity:** Existing WP1–WP6 files, [`data/evidence_inventory.csv`](../../data/evidence_inventory.csv), backend schemas/code/tests, and `requirements.txt` remain untouched (`0` modifications); no Git commit/push was made, and **WP8** has not been started.
