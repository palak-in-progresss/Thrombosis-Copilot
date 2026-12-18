# Thrombosis Copilot — Clinician Reviewer Packet (Prototype v0.1)

**Status:** Pending Independent Verification & Qualified Clinician Review (`0 / 5` Topics Clinically Decided)  
**Pathway Scope:** ASH Topic 6 — Direct Oral Anticoagulants (DOACs) in Cancer-Associated Thrombosis (Provisional)  
**Governance Protocol:** [`docs/review_protocol.md`](review_protocol.md) | Templates: [`clinical_decision_log_template.csv`](templates/clinical_decision_log_template.csv), [`clinical_review_session_template.md`](templates/clinical_review_session_template.md)  
**Evidence Baseline:** `data/evidence_inventory.csv` (`67` records; `2/67` complete main-article full texts reviewed; `0/67` clinician-approved), `docs/phase1/wp6_source_inventory.csv` (`14` records), `data/corpus/minimal_cat_corpus.json` (`1` active runtime source `SRC-ADD-008`; `3` pending human licence sign-off; `4` excluded).

> [!IMPORTANT]
> **Non-Auto-Activation & Safety Boundary:** Recording any decision in this packet updates documentation governance records only. Clinician approval recorded here **does not** automatically enable executable clinical rules (`TC_ENABLE_CLINICAL_RULES_EXECUTION=false`), enable external LLM calls (`TC_ENABLE_EXTERNAL_LLM_CALLS=false`), emit treatment recommendations, or grant regulatory clearance. Every technical prototype output remains `clinical_safety_verified = false`, `treatment_recommendation_emitted = false`, and `human_review_status = "pending_clinician_review"` until separate engineering implementation, formal validation, and clinician sign-off occur.

---

## How Reviewers Should Use This Packet

For each topic below (`RP-TOPIC-1` through `RP-TOPIC-5`), the clinical reviewer is asked to inspect the open question, cited source status, and explicit unknowns, and select one structured decision:

- **`Confirm`** — Confirm provisional scope/rule framing for subsequent detailed specification (requires written rationale & source basis).
- **`Reject`** — Reject provisional framing or exclude from Version 1 scope (requires replacement direction or exclusion boundary).
- **`Request revision`** — Retain open status and specify exact missing sources, thresholds, or wording revisions required.
- **`Unable to assess / insufficient evidence`** — Record that currently retrieved/reviewed evidence in the repository is insufficient for clinical judgment.

---

## Topic 1 (`RP-TOPIC-1`) — Renal Function Assessment Formula (`WP4-Q-10`) & Intended Population Scope (`WP4-Q-01`)

- **Linked Project Questions:** `WP4-Q-01` (Operational definitions of *active cancer*, remission cutoff, *acute* VTE window, and `<18` adult boundary), `WP4-Q-10` (Renal metric `Cockcroft–Gault CrCl` vs `eGFR`, renal/hepatic `Child–Pugh` cut-offs, and `unknown` organ-function withhold scope).
- **Exact Clinical Question:**
  1. Which operational criteria should define *active cancer*, *acute* VTE timeframe, and adult boundary (`>= 18` years) for pathway inclusion (`WP4-Q-01`)?
  2. When future renal thresholds are encoded, must renal function be indexed using **Cockcroft–Gault creatinine clearance (`CrCl`, mL/min)** (as used in pivotal DOAC regulatory trials and FDA/EMA labels) vs. laboratory **CKD-EPI/MDRD `eGFR`**, what cut-offs apply by agent (apixaban, rivaroxaban, edoxaban, LMWH), and should `unknown` renal or hepatic (`Child–Pugh`) inputs withhold only agent-specific eligibility or the entire DOAC assessment (`WP4-Q-10`)?
- **Available Evidence & Source Status:**
  - `SRC-CH-001` (Desai & Jaglal, *Hematology Am Soc Hematol Educ Program* 2025; **full_text_reviewed**): Reviews CAT DOAC selection considerations.
  - `SRC-ADD-008` (Bhave et al., *Indian J Hematol Blood Transfus* 2026; **full_text_reviewed** main text): India Delphi consensus mentioning renal impairment considerations (not a GRADE guideline; Supplementary Material `.docx` unreviewed).
  - `SRC-WP1-022` (`Caravaggio`), `SRC-WP1-025` (`Hokusai VTE Cancer`), `SRC-WP1-026` (`SELECT-D`), `SRC-ADD-006` (`ADAM-VTE`): Currently **abstract_only** (`full_text_reviewed = No`) in `data/evidence_inventory.csv`.
  - `SRC-WP6-001`–`008` (US FDA & EU EMA labels): Reviewed for DOAC DDI/renal framing (`docs/phase1/wp6_source_inventory.csv`), excluding India CDSCO inserts (`SRC-WP6-009` unavailable).
- **Explicit Unknowns & Limitations:**
  - Trial-specific CrCl vs eGFR divergence and oncology-weight Cockcroft–Gault nuances (actual vs ideal/adjusted body weight) have not been adjudicated from full-text trial protocols.
  - Active cancer definition harmonization (ASH vs ISTH vs clinical trials) remains unresolved.
  - `unknown` renal/hepatic state currently maps to `degraded` or `blocked_missing_data` conservatively without clinical cutoffs.
- **Requested Decision:** `[ ] Confirm` | `[ ] Reject` | `[ ] Request revision` | `[ ] Unable to assess / insufficient evidence`
- **Non-Auto-Activation Reminder:** Selecting `Confirm` authorizes Phase 3 rule specification drafting only; no numeric CrCl threshold becomes executable automatically.

---

## Topic 2 (`RP-TOPIC-2`) — Drug Preference, Bleeding-Risk & Guideline Hierarchy Comparisons (`WP4-Q-12`, `WP4-Q-15`, `WP4-Q-18`, `SRC-WP1-028`)

- **Linked Project Questions:** `WP4-Q-12` (Intact vs. resected luminal GI and GU malignancy agent cautions), `WP4-Q-15` (Authoritative guideline hierarchy, `API-CAT`/`EVE`, weight of `Bhave 2026`), `WP4-Q-18` (`Dabigatran` exclusion scope), and `SRC-WP1-028` (Frere et al. 2022 CAT DOAC meta-analysis).
- **Exact Clinical Question:**
  1. Which guideline hierarchy governs conflicts between `ASH 2021` (`SRC-ADD-001`), `ASCO 2023` (`SRC-ADD-002`), `ESMO 2023` (`SRC-ADD-003`), `ITAC 2022` (`SRC-ADD-004`), `NCCN` (`SRC-WP1-035`), and the India Delphi consensus `Bhave 2026` (`SRC-ADD-008`)—where an unresolved internal discrepancy exists between the abstract (`29/32` consensus) and Results breakdown (`WP4-Q-15`)?
  2. How should agent-specific bleeding risk (particularly `apixaban` vs `edoxaban`/`rivaroxaban` vs `LMWH` in intact luminal GI or GU tumours, intracranial lesions, and `dabigatran` exclusion) be structured without prematurely overstating evidence (`WP4-Q-12`, `WP4-Q-18`)?
- **Available Evidence & Source Status:**
  - `SRC-CH-001` (**full_text_reviewed**) and `SRC-ADD-008` (**full_text_reviewed** CC BY 4.0 main text; `29/32` discrepancy preserved unreconciled).
  - `SRC-WP1-028` (Frere et al. 2022, `PMC9124390`): Publisher SpringerLink check on `2026-12-18` confirmed CC BY 4.0 licence wording, but remains **`abstract_only` (`full_text_retrieved = No`)** and **`pending_human_verification`**, and is excluded from active runtime retrieval.
  - `SRC-ADD-001` (`ASH 2021`) & `SRC-ADD-003` (`ESMO 2023`): **Restricted** (`full_text_retrieved = No`); `SRC-ADD-004` (`ITAC 2022`, `PMC9236567`): targeted WP6 DDI section extraction only, end-to-end review pending; `SRC-WP1-035` (`NCCN`): `metadata_only`.
- **Explicit Unknowns & Limitations:**
  - Key primary guidelines (`ASH 2021`, `ESMO 2023`, `NCCN`) and DOAC CAT RCT full texts (`Caravaggio`, `Hokusai`, `SELECT-D`, `CASTA-DIVA`, `CANVAS`, `API-CAT`, `EVE`) have not been retrieved/appraised in full.
  - `SRC-ADD-008` (*Bhave 2026*) is a Delphi expert consensus rather than a GRADE guideline and must not automatically override international GRADE guidelines without explicit clinician sign-off.
- **Requested Decision:** `[ ] Confirm` | `[ ] Reject` | `[ ] Request revision` | `[ ] Unable to assess / insufficient evidence`
- **Non-Auto-Activation Reminder:** Approving a guideline preference ranking does not authorize prescribing or agent-ranking output in Prototype v0.1.

---

## Topic 3 (`RP-TOPIC-3`) — Clarithromycin Drug–Drug Interaction Conflict (`WP6-Q-02`, `DDI-004`, `DDI-005`)

- **Linked Project Questions:** `WP6-Q-02`, `WP4-Q-13`, evidence rows `DDI-004` and `DDI-005` in [`docs/phase1/wp6_interaction_evidence.csv`](phase1/wp6_interaction_evidence.csv).
- **Exact Clinical Question:**
  - How should a future rules engine handle **clarithromycin** (strong CYP3A4 + P-gp inhibitor) co-administration with DOACs (`apixaban`, `rivaroxaban`, `edoxaban`, `dabigatran`) given the documented conflict between US FDA / EU EMA label pharmacokinetic exemptions (e.g., classifying apixaban/rivaroxaban exposure increases as not requiring routine dose reduction/contraindication in all labels) versus observational hospitalisation cohorts reporting elevated major bleeding risk (`DDI-004`, `DDI-005`)?
- **Available Evidence & Source Status:**
  - `SRC-WP6-001`–`008` (US FDA DailyMed & EU EMA SmPCs reviewed in WP6) & `SRC-WP1-038` (Wiggins et al. 2020 AHA scientific statement — **restricted**).
  - `SRC-WP6-010` (Nowinski & Chaireti, *Pharmaceuticals* 2025, `PMC12299613`): **Full-text PMC XML reviewed** in WP6; publisher MDPI CC BY 4.0 wording verified `2026-12-18`, **`pending_human_verification`** (excluded from active runtime retrieval); documents widespread CDS discrepancies (`35%` flagged across anticancer/DOAC pairs).
- **Explicit Unknowns & Limitations:**
  - Complete PK magnitude comparisons in oncology polypharmacy and underlying observational bleeding cohorts in `DDI-004`/`DDI-005` are not yet appraised at full-text GRADE level.
  - India CDSCO DOAC labels (`SRC-WP6-009`) are missing (Topic 5).
- **Requested Decision:** `[ ] Confirm` | `[ ] Reject` | `[ ] Request revision` | `[ ] Unable to assess / insufficient evidence`
- **Non-Auto-Activation Reminder:** Decision informs future WP6/Phase 3 safety rules; currently all DDI rules are non-executable (`mock` only).

---

## Topic 4 (`RP-TOPIC-4`) — Two Specific Product-Label Verifications (**Pending Reviewer Input**)

> [!WARNING]
> **Repository Audit Finding — Unspecified Reviewer Label Look-Ups:** Inspection of all existing repository documentation (`docs/`) confirmed that the two specific product-label look-ups referenced in planning discussions are **not named or recorded in any existing repository file**. In strict compliance with project accuracy standards, this packet **does not invent drug names, label claims, or URLs**.

- **Action Required from Proposed Clinical Reviewer Before Assessment:** Specify the exact **two drug / regimen product labels** (`RP-TOPIC-4A` and `RP-TOPIC-4B`) requiring verification, together with jurisdiction (`India CDSCO` vs `US FDA` vs `EU EMA`), clinical question (e.g., renal cutoff, DDI pair, oncology co-medication), and authoritative source URL/PDF.

### Slot `RP-TOPIC-4A` (Placeholder — Awaiting Reviewer Specification)
- **Drug / Active Ingredient:** `[Pending clinician input]`
- **Target Jurisdiction & Regulatory Source:** `[Pending: India CDSCO / US FDA / EU EMA]`
- **Specific Clinical Verification Question:** `[Pending clinician input]`
- **Available Evidence in Repo:** None yet mapped beyond general DOAC labels `SRC-WP6-001`–`008` (US/EU) and CDSCO gap `SRC-WP6-009` (India).
- **Default Status:** `[X] Unable to assess / insufficient evidence` *(until specific drug label & URL are supplied)* | `[ ] Confirm` | `[ ] Reject` | `[ ] Request revision`

### Slot `RP-TOPIC-4B` (Placeholder — Awaiting Reviewer Specification)
- **Drug / Active Ingredient:** `[Pending clinician input]`
- **Target Jurisdiction & Regulatory Source:** `[Pending: India CDSCO / US FDA / EU EMA]`
- **Specific Clinical Verification Question:** `[Pending clinician input]`
- **Available Evidence in Repo:** None yet mapped beyond general DOAC labels `SRC-WP6-001`–`008` (US/EU) and CDSCO gap `SRC-WP6-009` (India).
- **Default Status:** `[X] Unable to assess / insufficient evidence` *(until specific drug label & URL are supplied)* | `[ ] Confirm` | `[ ] Reject` | `[ ] Request revision`

- **Non-Auto-Activation Reminder:** Supplying or verifying two product labels does not inject unverified prescribing rules into Prototype v0.1 runtime.

---

## Topic 5 (`RP-TOPIC-5`) — India vs. US Product-Label Differences & Regulatory Applicability (`SRC-WP6-009`, `WP6-Q-01`, `WP6-Q-03`, `WP6-Q-12`, `DDI-036`)

- **Linked Project Questions & Sources:** `WP6-Q-01` (Apixaban + strong dual CYP3A4/P-gp inhibitors: FDA 50% dose reduction vs EMA *"not recommended"*), `WP6-Q-03` (Edoxaban P-gp inhibitor handling + India availability uncertainty), `WP6-Q-12` (Procurement of India CDSCO product inserts), `SRC-WP6-009`, `DDI-036`, `SRC-REG-001` (CDSCO MDSW 2026), `SRC-REG-002` (US FDA CDS Jan 2026).
- **Exact Clinical & Jurisdiction Question:**
  1. Given verified material differences even between US FDA and EU EMA labels (`WP6-Q-01`, `WP6-Q-03`), **India CDSCO and US FDA/EU EMA product labels MUST NOT be treated as interchangeable.** Should any future India-context deployment fail closed (withhold agent-specific dosing/DDI assertions) whenever official **India CDSCO** prescribing information (`SRC-WP6-009`) has not been inspected for the selected molecule (including edoxaban availability/labelling in India)?
  2. How should `SRC-ADD-008` (*Bhave et al. 2026* India CAT Delphi consensus) be framed alongside US/EU regulatory labels and ASH/ASCO/ESMO/ITAC guidelines?
- **Available Evidence & Source Status:**
  - `SRC-WP6-001`–`004` (US FDA) vs `SRC-WP6-005`–`008` (EU EMA): Document concrete cross-jurisdiction contraindication vs dose-reduction divergences.
  - `SRC-WP6-009` / `DDI-036`: Explicitly records absence of a centralized open machine-readable India CDSCO prescribing-information repository for DOACs (`clinical_claims_supported` gap).
  - `SRC-REG-001` (CDSCO MDSW 2026; targeted excerpts only) & `SRC-REG-002` (FDA CDS Jan 2026; landing-page extract only): Both recorded in [`docs/regulatory_notes.md`](regulatory_notes.md); legal applicability pending qualified regulatory counsel.
- **Explicit Unknowns & Limitations:**
  - Physical/official manufacturer-supplied India CDSCO package inserts for apixaban, rivaroxaban, dabigatran, and edoxaban (if marketed) have not been procured (`WP6-Q-12`).
  - CDSCO vs US FDA SaMD/CDS legal scope requires dedicated regulatory/legal counsel review.
- **Requested Decision:** `[ ] Confirm` | `[ ] Reject` | `[ ] Request revision` | `[ ] Unable to assess / insufficient evidence`
- **Non-Auto-Activation Reminder:** Confirming jurisdiction-isolation policy preserves fail-closed behaviour until verified local inserts are reviewed and integrated.

---

## M6 Evidence Corpus & Inventory Reconciliation Summary (As of 2026-12-18)

| `source_id` | Citation | Master / WP6 Inventory Status | `2026-12-18` Publisher Licence Check | Active in Default M6 Runtime? | Why Included / Excluded |
|---|---|---|---|---|---|
| `SRC-ADD-008` | Bhave et al. (2026), *Indian J Hematol Blood Transfus* (`10.1007/s12288-026-02635-w`) | `full_text_reviewed` (main text; Suppl `.docx` unreviewed) | SpringerLink verified `CC BY 4.0`; `verified_in_source_record` | **YES (`3` passages)** | Only corpus source passing all M6 provenance + full-text checks (`derived_summary`). |
| `SRC-WP1-028` | Frere et al. (2022), `PMC9124390` (`10.1186/s13045-022-01289-1`) | `abstract_only` (`full_text_located` via transient probe; `full_text_retrieved = No`) | SpringerLink page states `CC BY 4.0`; **`pending_human_verification`** | **NO (Excluded)** | Excluded fail-closed: awaiting human licence sign-off and full-text retrieval/review. |
| `SRC-WP6-010` | Nowinski & Chaireti (2025), `PMC12299613` (`10.3390/ph18071044`) | `full_text_reviewed` (WP6 PMC XML) | MDPI page states `CC BY 4.0`; **`pending_human_verification`** | **NO (Excluded)** | Excluded fail-closed: awaiting formal human licence verification. |
| `SRC-WP1-052` | Grześk et al. (2021), `PMC8395160` (`10.3390/ijms22168531`) | `abstract_only` (`full_text_located` via transient probe; `full_text_retrieved = No`) | MDPI page states `CC BY 4.0`; **`pending_human_verification`** | **NO (Excluded)** | Excluded fail-closed: awaiting human licence sign-off and full-text retrieval/review. |
| `SRC-ADD-004` | Farge et al. (2022), ITAC (`PMC9236567`) | Master CSV: `full_text_located` (WP2); WP6 extracted Panel 2 / Treatment for `DDI-035` | Unverified reuse licence (`excluded_sources_audit`) | **NO (Excluded)** | Reconciled `2026-12-18`: partial WP6 use documented; excluded from M6 ingestion. |
| `SRC-CH-001`, `SRC-ADD-001`, `SRC-ADD-003` | ASH Chapter 2025, ASH 2021, ESMO 2023 | Copyrighted / restricted (`PMC` XML or `403`) | Not open reuse licence | **NO (Excluded)** | Excluded due to copyright / restricted redistribution terms. |

---

## Clinician Review Sign-Off Record (Leave Blank Until Actual Review Session)

> **Instruction:** Complete this sign-off table during a formal review session per [`docs/review_protocol.md`](review_protocol.md) and log item-level outcomes in a session copy of [`docs/templates/clinical_decision_log_template.csv`](templates/clinical_decision_log_template.csv). Do not fabricate names, qualifications, dates, or approvals.

- **Reviewer Name:** `________________________________________`
- **Qualifications / Medical Registration / Credentials:** `________________________________________`
- **Specialty & Institutional Affiliation:** `________________________________________`
- **Independent Checker Name (if applicable):** `________________________________________`
- **Review Session Date (YYYY-MM-DD):** `____________________`

| Topic ID | Decision Selected (`Confirm` / `Reject` / `Request revision` / `Unable to assess`) | Written Rationale & Conditions |
|---|---|---|
| `RP-TOPIC-1` (`WP4-Q-10`, `WP4-Q-01`) | | |
| `RP-TOPIC-2` (`WP4-Q-12`, `WP4-Q-15`, `WP4-Q-18`, `SRC-WP1-028`) | | |
| `RP-TOPIC-3` (`WP6-Q-02`, `DDI-004`, `DDI-005`) | | |
| `RP-TOPIC-4A` (Reviewer-supplied label 1) | | |
| `RP-TOPIC-4B` (Reviewer-supplied label 2) | | |
| `RP-TOPIC-5` (India vs. US labels; `SRC-WP6-009`, `WP6-Q-01`/`03`/`12`) | | |

**Clinician Attestation (Non-Execution Acknowledgment):** I understand that Prototype v0.1 is a synthetic-data-only research engineering prototype and that decisions recorded in this packet guide future specification and review only without activating automated clinical prescribing rules.

**Signature:** `________________________________________` &nbsp;&nbsp; **Date:** `____________________`
