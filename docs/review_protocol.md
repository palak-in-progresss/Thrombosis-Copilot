# Thrombosis Copilot — Clinician & Independent Checking Review Protocol (`WP7`)

**Project:** Thrombosis Copilot  
**Clinical Pathway:** ASH Topic 6 — Direct Oral Anticoagulants (DOACs) in Cancer-Associated Thrombosis (CAT)  
**Document Status:** **`DRAFT v0.1 — PROCESS-DESIGN DRAFT PENDING REVIEWER AGREEMENT`**  
**Clinical Approval Status:** **No Phase 1 content (`WP1`–`WP6`) is clinically approved or validated.**  
**Date:** 17 December 2026  

> **Core Governance Principle:**  
> *"The LLM explains, the rules engine decides, and the system refuses when it cannot do either safely."*  
> No clinical threshold, exclusion rule, drug-interaction disposition, or golden-case answer may be implemented in executable code or treated as clinically valid until it has passed independent factual checking and explicit sign-off by a qualified clinical reviewer under this protocol.

---

## A. Roles and Responsibilities

*(Generic governance roles only. No specific reviewer names, credentials, or institutional commitments are invented or implied in this draft.)*

| Role | Responsibilities | Explicit Limitations / Permissions |
|---|---|---|
| **Author** | Prepares structured, source-traceable draft specifications (`WP3`–`WP8` tables, claims, field definitions, DDI extractions, and synthetic test proposals) anchored to exact `source_id`s and source locations. | May create and revise items in `draft` status; **cannot** mark items `checked`, `clinician-approved`, or `frozen for validation`. |
| **Checker** | Independently verifies extracted statements, numerical boundaries, access statuses (`full_text_reviewed` vs. `abstract_only`/`restricted`), jurisdiction labels, and cross-references directly against the cited primary sources before clinical review. | May promote `draft → checked` (or return items to `draft` with discrepancy notes); **cannot** make clinical policy judgements or set `clinician-approved`. |
| **Clinical Reviewer** | Qualified clinician domain reviewer who evaluates checked items and open questions (`WP4-Q-*`, `WP6-Q-*`), reconciles conflicting guidelines/evidence, and explicitly approves, rejects, amends, or defers clinical content. | Sole authority to promote `checked → clinician-approved`, or set `rejected` / `deferred` (or re-open via amendment); does **not** need to re-verify bibliographic metadata unless clinical doubt arises. |
| **Project Owner** | Schedules review sessions, circulates pre-read packets (`30–45` minute cadence), maintains the formal decision log and change requests, tracks reviewer workload metrics, and freezes approved baseline packages for WP8/Rule validation. | May record decisions verbatim as directed by the Clinical Reviewer, execute administrative transitions (`clinician-approved → frozen for validation`, `superseded` upon replacement), and halt implementation when safety gates fail; **cannot** alter clinical meaning unilaterally. |

---

## B. Review Lifecycle and Transition Governance

Every reviewable clinical specification item, rule candidate, open question, DDI claim, or synthetic case follows a single explicit lifecycle:

`draft → checked → clinician-approved → frozen for validation`

Additional explicit governance states supported alongside the main path:
- **`deferred`**: Intentionally postponed (e.g., missing full-text source, unresolved cross-specialty boundary, or deliberately moved outside Version 1 scope to control workload). Requires an assigned owner and concrete follow-up action.
- **`rejected`**: Explicitly declined by the Clinical Reviewer (e.g., clinically inappropriate, unsupported by cited evidence, or outside safe Version 1 practice). Retained in history for auditability; never silently deleted.
- **`superseded`**: Previously `clinician-approved` or `frozen for validation` item formally replaced by a newer approved change request (preserved read-only with pointer to its successor ID).

### State-Transition Authority & Evidence Matrix

| Transition | Permitted Actor(s) | Required Preconditions & Supporting Evidence | Notes / Hard Guards |
|---|---|---|---|
| `draft → checked` | **Checker** *(distinct from Author check where team size permits, or logged independent source audit pass)* | Source URL/document inspected matches `full_text_status`; exact `source_id` + section/page/table verified; no unstated thresholds or LLM fabrications present. | Must NOT cite `abstract_only` or `restricted` text as if fully appraised. |
| `checked → clinician-approved` | **Clinical Reviewer** | Item discussed/reviewed against cited sources; explicit rationale and `date` recorded in [`clinical_decision_log_template.csv`](templates/clinical_decision_log_template.csv); clinician identity/role logged. | **AI extraction, schema validation, or `pytest` passes NEVER satisfy this gate.** |
| `checked → rejected` or `deferred` | **Clinical Reviewer** *(with Project Owner logging)* | Written rationale recorded; `deferred` items MUST specify `follow_up_action` and target owner (e.g., paywalled guideline retrieval or clinical pharmacy consult). | Deferred items remain blocked from executable rule encoding. |
| `clinician-approved → frozen for validation` | **Project Owner** *(under signed Clinical Reviewer confirmation)* | All dependent safety thresholds, missing-data withhold behaviours, and conflict disclosures for the scoped Version 1 block are resolved and cross-checked. | Locked baseline tag recorded; any subsequent edit requires a formal change request. |
| `frozen for validation → superseded` *(or new `draft` revision)* | **Project Owner** + **Clinical Reviewer** | Logged **Change Request** stating clinical/regulatory/evidence trigger, impact on WP4–WP8 items, and re-verification plan. | Frozen items are never edited silently in place. |

---

## C. Review Scope (`7` Structured Groups)

*(Cross-references existing WP4 [`wp4_open_clinical_questions.md`](phase1/wp4_open_clinical_questions.md) and WP6 [`wp6_open_clinical_questions.md`](phase1/wp6_open_clinical_questions.md) IDs rather than duplicating question wording.)*

| Review Group | Deliverables & Item Counts in Scope | Key Clinical & Safety Focus | Referenced Open Question IDs |
|---|---|---|---|
| **1. Intended use & pathway boundaries** | [`intended_use.md`](intended_use.md), [`scope_decision.md`](scope_decision.md), WP4 Phase/Scope rows (`WP4-POP-001`–`006`, `WP4-EXC-001`–`006`) | Confirm research-only scope lock, adult cutoff definition, remission cutoff, acute vs. extended (`>6` mo) Version 1 inclusion, and Topic 2/4/5 boundary rules. | `WP4-Q-01`, `WP4-Q-02`, `WP4-Q-03`, `WP4-Q-04`, `WP4-Q-05`, `WP4-Q-06` |
| **2. Clinical workflow** | [`wp3_clinical_workflow.md`](phase1/wp3_clinical_workflow.md) (`DRAFT v0.6`, 10-stage workflow & 5 verification layers) | Confirm entry/triage flow, distinction between `unknown` data withholding and urgent human escalation, and human review status separation from automated verification. | WP3 `UQ-1`–`UQ-10` *(mapped into `WP4-Q-*`)* |
| **3. Population & exclusions** | [`wp4_population_exclusion_matrix.md`](phase1/wp4_population_exclusion_matrix.md) (`35` §6 rows + `9` §7 rows) | Resolve agent-specific limitations vs. whole-pathway exits across CNS tumours, thrombocytopenia, renal/hepatic dysfunction, GI/GU mucosal sites, pregnancy/lactation, mechanical valves, dabigatran, triple-positive APS, and BMI extremes. | `WP4-Q-07`–`WP4-Q-12`, `WP4-Q-14`, `WP4-Q-15`, `WP4-Q-16`–`WP4-Q-19` |
| **4. Input fields & `unknown`-state behaviour** | [`wp5_input_specification.md`](phase1/wp5_input_specification.md), [`wp5_field_dictionary.csv`](phase1/wp5_field_dictionary.csv) (`57` candidate fields: `49` `pending_clinician_review`, `8` `provisional_engineering`) | Confirm which `required_provisional` (`9`) vs. `agent_specific_provisional` (`10`) inputs stay mandatory at intake vs. block specific agents; verify CrCl vs. eGFR, lab staleness windows, non-demographic 4-state `pregnancy_status`, and `Supports not_applicable = No` (`30` fields). | `WP4-Q-01`, `WP4-Q-07`, `WP4-Q-09`, `WP4-Q-10`, `WP4-Q-11`, `WP4-Q-13` |
| **5. Drug interaction scope & high-impact DDI evidence** | [`wp6_interaction_scope.md`](phase1/wp6_interaction_scope.md), [`wp6_source_inventory.csv`](phase1/wp6_source_inventory.csv) (`14` new + `12` reused sources), [`wp6_interaction_evidence.csv`](phase1/wp6_interaction_evidence.csv) (`36` claims), [`wp6_coverage_matrix.csv`](phase1/wp6_coverage_matrix.csv) (`40` cells) | Adjudicate FDA vs. EMA label divergences (apixaban strong dual inhibitors; edoxaban P-gp 30 mg rules), clarithromycin PK-vs-cohort conflict, oncology TKI/doxorubicin/ARPI CDS conflicts, dexamethasone/antiemetic gaps, PD co-medications, GI surgery/vomiting delivery limits, APS/valve warnings, and India CDSCO PI procurement. | `WP4-Q-13`, `WP4-Q-17`, `WP6-Q-01`–`WP6-Q-12` |
| **6. Allowed, restricted & refused outputs** | WP3 Section F (`7` Output Categories), WP4 `WP4-UNK-001`–`008` + `WP4-NA-001`, WP6 §5 (`6` unknown/unlisted DDI states) | Verify safe phrasing and refusal invariants (`no_configured_rule_trigger_detected` != safety; missing medication list -> Category 2 withhold; unlisted co-med -> Category 6 unverified concern; active vs. unknown bleeding separation; non-applicable risk score blocking). | `WP4-Q-07`, `WP4-Q-13`, `WP6-Q-08` |
| **7. Synthetic case design & expected outcomes *(WP8 Prep)*** | Planned WP8 golden & red-team synthetic case suites (building on `backend/app/schemas/evaluation.py` & `docs/datasets/README.md`) | Confirm expected disposition categories, boundary/adversarial red-team triggers (`unknown` labs/meds/bleeding, contradictory inputs, non-applicable scores, conflicting guidelines), and strict synthetic non-PHI verification. | All frozen WP4–WP6 decisions governing WP8 answer keys |

---

## D. Review Session Procedure (`30–45` Minute Cadence)

Review sessions are designed to fit busy clinician schedules without sacrificing traceability:

1. **Pre-Session Preparation (`>= 48` hours prior — Project Owner & Checker):**
   - Circulate a focused agenda package using [`clinical_review_session_template.md`](templates/clinical_review_session_template.md) containing **only `checked` items** grouped by a single clinical topic (typically `4–6` related questions per `30–45` min block).
   - Attach or link the exact cited source excerpts (`source_id`, `full_text_status`, verified FDA/EMA section or PMC text/abstract caveats) alongside every proposed interpretation so the clinician never hunts through raw PDFs live.
2. **During the `30–45` Minute Session:**
   - **Minutes `0–5`:** Confirm synthetic-only/research-prototype context and confirm no real patient cases are referenced. Confirm agenda scope and prior deferred items.
   - **Minutes `5–35`:** Walk topic-by-topic through each grouped question with side-by-side primary-source text. Record exact **clinician decision**, **clinical rationale**, and **status** (`clinician-approved`, `rejected`, or `deferred`) live in [`clinical_decision_log_template.csv`](templates/clinical_decision_log_template.csv). Explicitly document disagreements (including divergences between guidelines, US FDA, EU EMA, and India consensus).
   - **Minutes `35–45`:** Assign an explicit **owner**, **concrete follow-up action** (e.g., procure restricted `ASH 2021` PDF or clinical pharmacy consult), and target checkpoint for every `deferred` item; record actual session minutes and item counts.
3. **Post-Session Finalization (`<= 24` hours — Project Owner & Clinical Reviewer):**
   - Circulate the populated decision log rows back to the Clinical Reviewer for brief written confirmation (`checked → clinician-approved`) before any item can be moved to `frozen for validation`.

### Proposed Sequence of `30–45` Minute Sessions *(Provisional Agenda)*

- **Session 1 (`35–40 min`):** Scope, Boundaries & Clinical Workflow — Group 1 & 2 (`WP4-Q-01`–`06`: adult/active cancer/acute window, Topic 2/4/5 overlaps, extended `>6` mo, incidental/CVC/breakthrough VTE).
- **Session 2 (`40–45 min`):** Bleeding, CNS, Platelets, Organ Function & Input Gates — Group 3a & 4 (`WP4-Q-07`–`10`, `14`, lab staleness windows, `CrCl` vs. `eGFR`, `WP4-UNK-001`–`004`).
- **Session 3 (`35–40 min`):** Special Populations, Malignancy Sites & Refusal Boundaries — Group 3b & 6 (`WP4-Q-11`, `12`, `15`–`19`: pregnancy/lactation, luminal GI/GU, mechanical valves, dabigatran, APS, guideline hierarchy).
- **Session 4 (`40–45 min`):** Drug Interactions, Supportive Care & GI Absorption — Group 5 & 6 (`WP6-Q-01`–`12`, `WP4-Q-13`: FDA/EMA label divergences, clarithromycin, TKIs/doxorubicin/ARPIs/dexamethasone, antiemetics/PD meds, GI surgery/vomiting, unlisted drug handling, CDSCO/restricted guideline procurement).
- **Session 5 (`35–45 min`, Post-WP8 Drafting):** Golden & Red-Team Synthetic Cases Sign-Off — Group 7 (expected outcomes across `WP8` synthetic test suite + safety refusals).

---

## E. Decision Log Specification & Reusable Template

All review outcomes are recorded in [`docs/templates/clinical_decision_log_template.csv`](templates/clinical_decision_log_template.csv) using the following schema:

| Column | Required Content & Format |
|---|---|
| `decision_id` | Unique identifier (`DEC-001`, `DEC-002`, etc.) |
| `related_wp_and_item_id` | Work package + item/question ID (e.g., `WP4 / WP4-POP-005 / WP4-Q-06` or `WP6 / DDI-001 / WP6-Q-01`) |
| `question` | Exact concise question adjudicated (referencing WP4/WP6 ID without inventing undocumented questions) |
| `source_references` | Exact inventory IDs (`SRC-*`) + verified sections/tables + `full_text_status` caveats |
| `proposed_interpretation` | Author's source-backed provisional wording prior to clinician review |
| `clinician_decision` | Verbatim decision (`Approve as proposed`, `Approve with amendment: ...`, `Reject`, or `Defer pending ...`) |
| `rationale` | Explicit clinical and evidentiary justification (including acknowledgment of conflicting guidelines/labels) |
| `reviewer_identity_and_role` | Reviewing clinician identifier/initials & role once appointed *(blank or generic role placeholder in templates)* |
| `date` | ISO-8601 date (`YYYY-MM-DD`) |
| `status` | Controlled lifecycle status: `draft`, `checked`, `clinician-approved`, `frozen for validation`, `deferred`, `rejected`, or `superseded` |
| `follow_up_action` | Specific next step + owner + dependency (e.g., `Obtain ASH 2021 full text before WP8 rule encoding`; `None` if closed) |

---

## F. Reviewer Workload Estimation & Tracking

> **Important Qualification:** All durations below are **provisional author planning estimates only**, not agreed clinician time commitments. Actual workload and cadence must be negotiated with the designated Clinical Reviewer once appointed.

| Work Package / Review Scope | Total Inventory / Artifact Items | Proposed Priority Decisions in V1 | Estimated Prep & Checking Time (`Author/Checker`) | Estimated Clinical Reviewer Time (`Provisional Estimate`) | Actual Time Spent | Items Reviewed | Approved | Rejected | Deferred |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **Phase 0 + WP2** (`intended_use`, `scope_decision`, `37` clinician-flagged sources) | `67` sources (`37` flagged) | Relevance/hierarchy triage (`WP4-Q-15`) | `1.5–2.0 hrs` *(check against WP2 CSV)* | `15–20 min` *(pre-read + Session 3)* | `0` | `0` | `0` | `0` | `0` |
| **WP3** (`10`-stage workflow & `7` outputs) | `1` workflow, `10` UQs | Covered via Sessions 1–3 (`WP4-Q-*`) | `1.0 hr` | `15 min` *(combined with Session 1)* | `0` | `0` | `0` | `0` | `0` |
| **WP4** (Matrix & open questions) | `35 + 9` rows, `19` questions | `19` (`WP4-Q-01`–`19`) | `2.0–3.0 hrs` *(source-pair packet prep)* | `90–110 min` *(Sessions 1–3)* | `0` | `0` | `0` | `0` | `0` |
| **WP5** (Input dictionary & state gates) | `57` fields (`49` clinical pending) | Tiering & unit/staleness confirmations (`6` themes) | `1.0 hr` | `15–20 min` *(embedded in Session 2)* | `0` | `0` | `0` | `0` | `0` |
| **WP6** (DDI evidence & open questions) | `36` claims, `40` matrix cells, `12` questions | `12` (`WP6-Q-01`–`12`) | `1.5–2.0 hrs` | `40–45 min` *(Session 4)* | `0` | `0` | `0` | `0` | `0` |
| **WP8** (Golden & red-team synthetic cases — future) | Planned synthetic suite | TBD post-WP8 design | `1.5 hrs` | `35–45 min` *(Session 5)* | `0` | `0` | `0` | `0` | `0` |
| **Total (Phase 1 Full Review Estimate)** | **—** | **31 formal open questions + WP8 cases** | **`8.5–10.5 hrs`** *(internal)* | **`~3.5–4.0 hrs`** *(`5` sessions of `30–45 min`)* | **`0`** | **`0`** | **`0`** | **`0`** | **`0`** |

### Workload Adjustment Protocol (When Reviewer Bandwidth Is Constrained)
If cumulative clinician availability falls below the ~3.5–4.0 hour estimate, the Project Owner and Clinical Reviewer apply **explicit scope trimming** rather than rushing reviews or bypassing checking:
1. **Defer secondary pathway extensions immediately (`status = deferred`):** Postpone `WP4-Q-03` (`>6` mo extended anticoagulation), `WP4-Q-04` (incidental subsegmental PE / splanchnic VTE), `WP4-Q-05` (CVC thrombosis), and `WP4-Q-18` (keep dabigatran provisionally excluded pending later expansion) so Version 1 focuses strictly on naive adult acute symptomatic proximal DVT/PE (`0–6` months).
2. **Adopt conservative fallback triggers for complex DDI/site groups:** Mark high-conflict oncology TKI/ARPI pairs (`WP6-Q-04`–`06`) and non-surgical chemotherapy vomiting (`WP6-Q-10`) as automatic specialist-review pauses (`Category 5/6` or withholding) in Version 1 rather than spending session time resolving agent-by-agent thresholds prematurely.
3. **Restrict WP8 review batch size:** Split Session 5 into critical safety-gate/red-team cases first (`missing data`, `active bleed`, `prophylaxis` refusal) before expanding golden cases.

---

## G. Independent Checking & Optional Second-Clinician Sample Audit

1. **Mandatory Pre-Review Checking (`draft → checked` by Checker):**
   - Every clinical claim, regulatory excerpt, and evidence count scheduled for a review session must first be verified by the **Checker** against primary retrieved sources (`SRC-WP6-*`, `PMC*`, `SRC-CH-001`, `SRC-ADD-008`, or verified PubMed abstracts) to catch transcription errors, misread tables, or `abstract_only` overstatement prior to taking clinician time.
2. **Optional Second-Clinician Sample Audit *(If Available — Not Mandatory)*:**
   - **Condition:** Triggered **only if** a second qualified clinician (e.g., clinical pharmacist, haematologist, or medical oncologist independent of Session 1–4 decisions) is available to the project. **If no second clinician exists, this step is explicitly waived and documented as single-reviewer sign-off without claiming multi-reviewer consensus.**
   - **Sampling Method (when available):** Audit a stratified sample of **`15%–20%` (minimum `5–8` items)** of `clinician-approved` decisions, prioritizing high-safety-impact gates (active vs. unknown bleeding, renal/hepatic/thrombocytopenia bounds, strong dual DDI warnings, and synthetic red-team refusal keys).
   - **Handling Disagreements:** Any substantive disagreement between Reviewer 1 and Reviewer 2 automatically holds the item out of `frozen for validation` (routes to joint adjudication or sets `deferred` with both positions logged verbatim).

---

## H. Safety and Change Control Rules *(Non-Negotiable)*

1. **No Automated Clinical Approval:** No guideline extraction, LLM summary, Pydantic validation test, or `pytest` pass promotes any item to `clinician-approved`.
2. **Strict Change Control on Frozen Items:** A `frozen for validation` item may **only** be modified via a logged change request detailing reason, source update, and re-approval by a Clinical Reviewer (creating a new approved revision and marking the prior record `superseded`).
3. **Preservation of Guideline & Label Conflicts:** Where clinical guidelines (`ASH`, `ITAC`, `ASCO`, `ESMO`, `NCCN`), expert consensus (`Bhave 2026`), regulatory labels (`FDA`, `EMA`, `CDSCO`), or CDS systems (`EHRA` vs. `Janusmed`/`SPCs`) conflict, both positions and their uncertainties remain explicitly documented and never silently reconciled.
4. **Unresolved Questions Stay Deferred:** Any question remaining unresolved (including items awaiting paywalled guideline full texts or missing India package inserts) retains status `deferred` or `pending` and blocks automated rule generation for that clinical decision path.
5. **No Rule Implementation from Draft/Unchecked Items:** Executable clinical logic in `backend/app/rules/` must **never** be authored from `draft` or `checked` specifications; only `clinician-approved` / `frozen for validation` specifications authorize rule encoding.
6. **Synthetic-Only Data Hygiene:** No real patient data, hospital identifiers, or lightly disguised/altered real patient clinical records may enter review packets, decision logs, or WP8 synthetic cases.
