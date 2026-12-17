# Phase 1, Work Package 6 — Completion Report (`DRAFT v0.1`)

**Project:** Thrombosis Copilot  
**Pathway:** ASH Topic 6 — Direct Oral Anticoagulants (DOACs) in Cancer-Associated Thrombosis (CAT)  
**Date:** 17 December 2026  
**Approval Status:** **`DRAFT v0.1 — EVIDENCE MAP COMPLETE; PENDING CLINICIAN REVIEW (WP7)`**

---

## 1. WP6 Deliverables Created (`6` Files)

1. [`docs/phase1/wp6_interaction_scope.md`](wp6_interaction_scope.md) — Taxonomy (`A`–`D`), 4-DOAC pharmacology & evidence comparison, 3-tier source governance, 6-state unknown-medication/interaction specification, WP3–WP5 traceability, and future WP5 change requests.
2. [`docs/phase1/wp6_source_inventory.csv`](wp6_source_inventory.csv) — **`14`** newly verified WP6 source records (`SRC-WP6-001`–`014`) kept separate from [`data/evidence_inventory.csv`](../../data/evidence_inventory.csv) (`67` records untouched) with zero duplication; **`12`** existing WP1/WP2 master sources (`SRC-CH-001`, `SRC-ADD-001`–`004`, `008`, `SRC-WP1-005`, `036`, `049`–`052`) are reused directly by ID.
3. [`docs/phase1/wp6_interaction_evidence.csv`](wp6_interaction_evidence.csv) — **`36`** source-traceable evidence claims (`DDI-001`–`DDI-036`) across all 14 required columns (`clinician_review = pending` on `36/36`).
4. [`docs/phase1/wp6_coverage_matrix.csv`](wp6_coverage_matrix.csv) — **`40`** structured coverage cells (`4` DOACs × `10` interaction/exposure categories; `clinician_review_status = pending_clinician_review` on `40/40`).
5. [`docs/phase1/wp6_open_clinical_questions.md`](wp6_open_clinical_questions.md) — **`12`** open clinician questions (`WP6-Q-01`–`WP6-Q-12`, all **`pending`**).
6. [`docs/phase1/wp6_completion_report.md`](wp6_completion_report.md) *(this report)*.

---

## 2. Source Inventory & Full-Text Verification Summary

| Source Stream | Count | `full_text_located` | `full_text_retrieved` | `full_text_reviewed` | Notes |
|---|---:|---:|---:|---:|---|
| **US FDA Innovator Labels (`SRC-WP6-001`–`004`)** | **4** | **4** | **4** | **4** | DailyMed SPL XMLs retrieved & Sections 2/4/5/7/8/12.3 read (`Eliquis 2026-08-17`, `Xarelto 2026-09-10`, `Savaysa 2025-07-10`, `Pradaxa 2025-06-25`). |
| **EU EMA EPAR Product Information (`SRC-WP6-005`–`008`)** | **4** | **4** | **4** | **4** | Official English EMA EPAR PDFs extracted & SmPC Sections 4.2/4.3/4.5 read (`Eliquis`, `Xarelto`, `Lixiana`, `Pradaxa`). |
| **India CDSCO Approval Records (`SRC-WP6-009`)** | **1** | **0** | **0** | **0** | SEC Cardio & export records confirm regulatory presence (`landing_page_only`); full Indian package-insert PDFs are **not** publicly downloadable on CDSCO portals. |
| **Tier 3 Open-Access PMC Full Texts (`SRC-WP6-010`–`014`)** | **5** | **5** | **5** | **5** | PMC XMLs retrieved & key sections/tables read (`PMC12299613`, `PMC7466894`, `PMC9308105`, `PMC9806069`, `PMC12968589`). |
| **Total New WP6 Records (`SRC-WP6-*`)** | **14** | **13** | **13** | **13** | Zero overlap/duplication with `67`-row WP2 inventory. *(Master CSV reused IDs: `12` additional IDs, noting `SRC-ADD-004` `ITAC 2022` `PMC9236567` also retrieved/read in WP6 while preserving WP2 CSV unchanged.)* |

---

## 3. Extracted Interaction Claims & Coverage Matrix Reconciliation

- **Extracted Interaction Claims (`wp6_interaction_evidence.csv` — `36` total):**
  - `verified`: **11** | `partially_covered`: **12** | `conflicting`: **10** | `not_covered`: **2** | `unresolved`: **1** (`clinician_review = pending` on `36/36`).
- **Four-DOAC × Ten-Category Coverage Matrix (`wp6_coverage_matrix.csv` — `40` cells total):**
  - Overall statuses: `verified_source_coverage`: **14** | `partial_source_coverage`: **15** | `conflicting_evidence`: **9** | `unresolved`: **2** (`14 + 15 + 9 + 2 = 40`).
  - Per-DOAC breakdown (`10` categories each):
    - **Apixaban:** `3` `verified_source_coverage`, `3` `partial_source_coverage`, `4` `conflicting_evidence`.
    - **Rivaroxaban:** `5` `verified_source_coverage`, `3` `partial_source_coverage`, `2` `conflicting_evidence`.
    - **Edoxaban:** `2` `verified_source_coverage`, `5` `partial_source_coverage`, `3` `conflicting_evidence`.
    - **Dabigatran:** `4` `verified_source_coverage`, `4` `partial_source_coverage`, `2` `unresolved` (targeted therapies & ARPI/corticosteroids omitted from comparative CDS/cohort studies + zero prospective CAT RCT base).

---

## 4. Major Conflicts, Gaps, WP4/WP5 Traceability & Quality Checks

### Major Evidence Conflicts & Gaps Uncovered
1. **FDA vs. EMA Regulatory Label Divergence:** Apixaban + strong dual CYP3A4/P-gp inhibitors (FDA `50%` dose reduction on `5/10 mg` BID vs. EMA *"not recommended"* naming voriconazole/posaconazole); edoxaban + P-gp inhibitors (US VTE `30 mg` vs. US NVAF non-reduction vs. EU `30 mg` 4-drug list).
2. **Label PK vs. Cohort Bleeding Signal:** Clarithromycin requires no adjustment per US FDA/EU EMA PK text, yet retrospective cohort citations report excess major bleeding hospitalizations (`DDI-004`).
3. **Anticancer CDS Source Discordance vs. Clinical Outcomes:** `35%` (`85/240`) anticancer-FXa drug pairs diverge across EHRA, AHA, SPCs, and Janusmed (`DDI-013`–`016`); EHRA bans enzalutamide/abiraterone/doxorubicin/vinblastine/TKIs while Janusmed/SPCs differ and Wang et al. (`2026`, `n=2,997`) found no excess thrombosis/bleeding with wide confidence intervals (`DDI-016`).
4. **Supportive-Care, Emesis & Jurisdiction Gaps:** Oncology antiemetics (`DDI-021`), active chemotherapy vomiting criteria (`DDI-031`), non-St. John's wort herbals (`DDI-032`), and full downloadable India CDSCO package inserts (`DDI-036`) remain gaps.

### Traceability & Quality Checks Passed
- **WP4/WP5 Cross-Links:** Directly informs `WP4-Q-13`, `WP4-Q-16`, `WP4-Q-17`, `WP4-Q-18`, `WP4-Q-19`, and `WP4-UNK-007`/`008` alongside WP5 `FLD-E-001`–`FLD-E-006` without modifying any WP1–WP5 files.
- **Automated QC Results:** `0` duplicate `SRC-WP6-*`, `DDI-*`, or `COV-*` IDs; `100%` of referenced source IDs resolve in [`wp6_source_inventory.csv`](wp6_source_inventory.csv) or [`data/evidence_inventory.csv`](../../data/evidence_inventory.csv); `100%` of matrix cells avoid implying `no_interaction` on partial/uncovered cells; `0` WP1–WP5 or code/schema/test files modified; `0` executable DDI rules or dosing recommendations generated; WP7 not started.
