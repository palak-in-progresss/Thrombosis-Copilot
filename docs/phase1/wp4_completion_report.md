# Phase 1, Work Package 4 — Completion Report

**Project:** Thrombosis Copilot  
**Pathway:** ASH Topic 6 — Direct Oral Anticoagulants (DOACs) in Cancer-Associated Thrombosis  
**Provisional Target Population:** Adults with active cancer and acute venous thromboembolism (VTE), where the question concerns the role or suitability of DOACs in cancer-associated thrombosis  
**Status:** **`WP4: DRAFT COMPLETE — NOT CLINICALLY APPROVED OR VALIDATED`**  
**Date:** 17 December 2026  

---

## 1. Files Created (`3` Permitted WP4 Deliverables)

1. [`docs/phase1/wp4_population_exclusion_matrix.md`](wp4_population_exclusion_matrix.md) (`DRAFT v0.2`, 12 required sections + `35`-row Section 6 matrix + `9`-row Section 7 missing-information matrix)
2. [`docs/phase1/wp4_open_clinical_questions.md`](wp4_open_clinical_questions.md) (`DRAFT v0.2`, `19` structured clinician-resolution questions)
3. [`docs/phase1/wp4_completion_report.md`](wp4_completion_report.md) *(this report — `DRAFT v0.2` after second-pass adversarial audit corrections)*

---

## 2. Existing Repository Files Read (`v0.6` Baselines)

Read prior to authoring WP4:
- [`docs/phase1/wp3_clinical_workflow.md`](wp3_clinical_workflow.md) (`DRAFT v0.6`)
- [`data/evidence_inventory.csv`](../../data/evidence_inventory.csv) (`67` records × `45` columns)
- [`docs/phase1/evidence_inventory_methodology.md`](evidence_inventory_methodology.md) (`v0.6`)
- [`docs/phase1/evidence_verification_report.md`](evidence_verification_report.md) (`v0.6`)
- [`docs/phase1/ash_topic6_reading_notes.md`](ash_topic6_reading_notes.md) (WP1)
- [`docs/phase1/ash_topic6_references.md`](ash_topic6_references.md) (WP1)
- [`docs/phase1/reference_triage.md`](reference_triage.md) (WP1)
- [`docs/intended_use.md`](../intended_use.md) (Phase 0)
- [`docs/scope_decision.md`](../scope_decision.md) (Phase 0)
- [`docs/regulatory_notes.md`](../regulatory_notes.md) (Phase 0)

**Note on "original Phase 1 plan" check:** Verified via directory scan that no separate Phase 1 plan Markdown file exists inside the repository working tree (`docs/` contains Phase 0 docs, dataset README, model strategy/evaluation docs, and WP1–WP4 deliverables). Phase 1 work-package boundaries were governed by the Phase 0 scope documents, WP1–WP3 baselines, and the WP1–WP9 structure provided in conversation prompts (alongside the user-uploaded external PDF `media_1797506823321_08264f46.pdf` stored outside the workspace).

---

## 3. Matrix Row Counts by Provisional Category

### Main Matrix (`docs/phase1/wp4_population_exclusion_matrix.md` §6 — `35` Total Rows)

| Primary Provisional Category | Primary Row Count | IDs Included *(Note: `14` rows carry explicit secondary/conditional compound flags noted below)* |
|---|---:|---|
| **A. `In-scope`** *(provisional target fit only)* | **1** | `WP4-POP-001` |
| **B. `Potential whole-pathway scope exclusion`** | **5** | `WP4-EXC-001`–`WP4-EXC-005` *(`WP4-EXC-004` narrowed strictly to isolated non-overlapping Topics 1 & 3 / standalone AF)* |
| **C. `Potential agent-specific limitation`** | **10** | `WP4-AGT-001`–`WP4-AGT-004`, `WP4-AGT-006`–`WP4-AGT-011` *(secondary tags: `6` `+ G` [`AGT-001`–`004`, `006`, `007`], `1` `+ E` [`AGT-010`], `3` `/ F` [`AGT-008`, `009`, `011`], plus conditional `D` note on `AGT-002` severe thrombocytopenia)* |
| **D. `Potential urgent human assessment`** | **2** | `WP4-URG-001`, `WP4-URG-002` *(`WP4-POP-005` moved from `D` to `G` in `v0.2`)* |
| **E. `Withhold affected assessment pending clarification`** | **6** | `WP4-UNK-001`–`WP4-UNK-006` |
| **F. `Contextual factor requiring assessment`** | **3** | `WP4-CTX-001`–`WP4-CTX-003` *(all `3` paired with `/ G` unresolved clinician review)* |
| **G. `Unresolved — clinician decision required`** | **8** | `WP4-POP-002`–`WP4-POP-006`, `WP4-EXC-006`, `WP4-AGT-005`, `WP4-AGT-012` *(plus candidate `D` note on `WP4-POP-005`, and secondary `+ G` / `/ G` on `9` rows above where agent rules or contextual boundaries await review)* |
| **Total Section 6 Matrix Rows** | **35** | **`1 + 5 + 10 + 2 + 6 + 3 + 8 = 35`** |

### Missing-Information & Withholding Matrix (`§7 — 9 Rows`)
- Covers `WP4-UNK-001` through `WP4-UNK-008` *(with `WP4-UNK-008` added in `v0.2` for missing concurrent medication list)* plus `WP4-NA-001` (explicit `not_applicable` guard for `Khorana`, `Caprini`, `Rogers`, `HAS-BLED`, and `CHA2DS2-VASc`).

---

## 4. Unresolved Clinician Questions

- **Total open questions in [`docs/phase1/wp4_open_clinical_questions.md`](wp4_open_clinical_questions.md):** **`19`** (`WP4-Q-01` through `WP4-Q-19`, expanding `WP4-Q-11` and `WP4-Q-12` into focused single-topic questions `WP4-Q-16`–`WP4-Q-19` in `DRAFT v0.2`).
- **Clinician review status across all `19` questions:** **`19 / 19` marked `pending`** (`0` marked resolved).
- **Traceability to WP3:** Maps all `10` WP3 unresolved questions (`UQ-1`–`UQ-10`) plus WP4-expanded eligibility, overlap (`Topic 2` / `Topic 4`), breakthrough-VTE, mechanical valve, GI surgery/emesis, dabigatran, and triple-positive APS boundary questions (`WP4-Q-01`, `WP4-Q-02`, `WP4-Q-06`, `WP4-Q-16`–`WP4-Q-19`).

---

## 5. Source-ID Traceability Results

- **Unique explicit inventory IDs cited:** **`39`** distinct explicit `SRC-*` IDs (`54` unique IDs when expanding comma/range numeric shorthand across `SRC-WP1-*` and `SRC-ADD-*`) across the WP4 matrix and open questions (**`41`** explicit `SRC-*` IDs across all three WP4 deliverables including the explicit `SRC-WP1-025` callout in Section 6 below and the audit-removal reference to `SRC-WP1-023` here; excluding `SRC-WP1-014`, which appears only in the `v0.6` inventory caveat in Section 10 of the matrix).
- **Verification against [`data/evidence_inventory.csv`](../../data/evidence_inventory.csv):** **`0` missing or invented `source_id`s.** Every `Evidence/source IDs` cell and `Evidence access/review status` cell in Section 6 reconciles 1-to-1 with exact CSV `full_text_status` labels, and Section 12 lists the exact cited matrix sources without unused IDs (`SRC-WP1-023`, `028`, `035` removed from Section 12 in `v0.2`).
- **Access/review status accuracy:**
  - `SRC-CH-001` cited as `full_text_reviewed` (complete rendered PMC HTML).
  - `SRC-ADD-008` cited as `full_text_reviewed` **main-article HTML only**, with `Supplementary Material 1` (`.docx`) explicitly documented as unreviewed and `methodology_status = verified` explicitly separated from appraisal/approval.
  - `SRC-REG-001` cited accurately as `full_text_located` (`~6.4 KB` targeted Tavily PDF excerpts only; 62-page PDF unretrieved).
  - `SRC-REG-002` cited accurately as `landing_page_only` (`~1.2 KB` landing-page extract and Town Hall search snippets only; guidance PDF unretrieved).
  - `full_text_located` (unread), `abstract_only`, `restricted`, `metadata_only`, and `unavailable` sources preserved accurately without upgrading abstracts or endpoints into full-text reviews.

---

## 6. Evidence Limitations, Conflicts, and Gaps Identified

1. **Inventory verification bottleneck:** Of `67` total inventory records (`2` `full_text_reviewed`, `16` `full_text_located`, `41` `abstract_only`, `1` `landing_page_only`, `4` `restricted`, `2` `metadata_only`, `1` `unavailable`), **`0/67` are clinically appraised** and **`0/67` are clinician-approved**.
2. **Absent thresholds in primary chapter (`SRC-CH-001`):** Renal CrCl/eGFR cut-offs and formula selection, hepatic Child–Pugh rules, thrombocytopenia cut-offs, pregnancy/mechanical-valve/APS management, incidental VTE/CVC pathways, and agent-level P-gp/CYP3A4 oncology drug-interaction tables are absent from `SRC-CH-001`.
3. **Missing authoritative prescribing labels & DDI database:** Official FDA/EMA/CDSCO product labels and curated interaction matrices are deferred to **WP6** and remain absent from the current inventory.
4. **Trial & guideline divergences (preliminary abstract-level):**
   - Acute DOAC GI/GU bleeding differences across `Hokusai VTE Cancer` (`SRC-WP1-025`), `SELECT-D` (`SRC-WP1-026`), and `Caravaggio` (`SRC-WP1-022`, `031`) without head-to-head DOAC RCTs.
   - Extended reduced-dose apixaban divergence between `EVE` (`SRC-WP1-042`) and `API-CAT` (`SRC-WP1-043`) alongside post-hoc bleeding predictors (`SRC-ADD-009`), postdating `2021–2024` guidelines.
   - Late follow-up classification uncertainty on `Hokusai` 6–12 month post-hoc (`SRC-WP1-041`).
   - `Bhave 2026` (`SRC-ADD-008`) non-GRADE Delphi consensus (`CAHO` funding, Pfizer India honoraria disclosures, and un-reconciled `Abstract` `29/32` vs. `Results` `28+1+3` reporting discrepancy).
5. **WP3 `v0.6` consistency check:** Inspected [`docs/phase1/wp3_clinical_workflow.md`](wp3_clinical_workflow.md) (`DRAFT v0.6`) in full and found no genuine inconsistencies requiring WP3 modification (`active` vs. `unknown` bleeding, 4-state pregnancy handling, mechanical valve agent-specific distinction, `no_configured_rule_trigger_detected` guardrail, and separate human review status are all preserved identically). WP3 was **not** modified.
6. **Second-pass audit corrections applied (`DRAFT v0.2`):** Reclassified `WP4-POP-005` from `D` to `G` (removing `SRC-WP1-039` and `SRC-ADD-011` as breakthrough-on-therapy support), qualified blanket `SRC-ADD-001`–`004` guideline citations as unverified candidates preserving exact CSV access states, narrowed `WP4-EXC-004` and added `WP4-POP-006` (`Topic 2` overlap) and `WP4-EXC-006` (`Topic 4` haematologic malignancies/thrombocytopenia boundary), split dabigatran (`WP4-AGT-007`) from triple-positive APS (`WP4-AGT-012`), added `WP4-UNK-008` for unknown concurrent medications, clarified non-surgical emesis/malabsorption (`WP4-AGT-011`) and review limitations on `SRC-WP1-033`/`038` (`WP4-AGT-008`/`010`), reconciled Section 6 and Section 12 source traceability 1-to-1, and split `WP4-Q-11`/`WP4-Q-12` into `19` pending questions (`WP4-Q-01`–`WP4-Q-19`).

---

## 7. Explicit Assumptions Made

The following working specification assumptions are explicitly labelled as provisional and non-binding pending clinician review:
1. **Working age boundary (`>=18` years):** Treated as a provisional adult pathway boundary consistent with Phase 0 intended use and enrolled trial populations, pending confirmation for adolescent oncology cases (`WP4-Q-01`).
2. **Compound classification readability:** Where a clinical factor spans an agent-specific limitation and an unresolved clinician policy decision (e.g., `WP4-AGT-001` CNS tumour), both the primary category and secondary unresolved status (`+ G`) are recorded explicitly rather than forcing premature binary categorization.
3. **WP6 deferral of product labels and DDI matrices:** Agent-specific renal/hepatic/DDI/pregnancy label text was not imported externally in WP4 (`strict non-expansion constraint`); gaps are logged explicitly for WP6 retrieval and WP7 clinician review.
4. **Repository plan continuity:** In the absence of a dedicated Phase 1 plan Markdown file inside the workspace, WP4 follows the agreed WP1–WP9 work-package sequence established in project instructions and WP1–WP3 baselines.

---

## 8. Exact Files Changed & Strict Boundary Confirmations

- **WP4 deliverables revised to `DRAFT v0.2` (`3`):**
  - `docs/phase1/wp4_population_exclusion_matrix.md`
  - `docs/phase1/wp4_open_clinical_questions.md`
  - `docs/phase1/wp4_completion_report.md`
- **All other repository files:** **Untouched (`0` modifications outside these `3` WP4 files).** No WP1, WP2 (`data/evidence_inventory.csv`, methodology, verification report), WP3, intended-use/scope/regulatory, backend/frontend code, schemas, tests, dependencies, Docker, database, Git config, or external helper script files were modified.
- **No clinical rules / thresholds / doses:** Confirmed **zero** patient-specific treatment recommendations, **zero** numerical laboratory/bleeding/weight cut-offs, and **zero** executable rules were invented or implemented.
- **No validation / approval claims:** Confirmed **zero** clinician approval or clinical validation is claimed.
- **Git & milestone state:** No Git commit, stage, or push was executed. **WP5** has not been started.
