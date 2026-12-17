# Thrombosis Copilot — Phase 1 Closeout Report (`WP9`)

**Project:** Thrombosis Copilot  
**Pathway:** ASH Topic 6 — Direct Oral Anticoagulants (DOACs) in Cancer-Associated Thrombosis (CAT)  
**Date:** 17 December 2026  
**Document Status:** **`DRAFT v0.1 — PHASE 1 DOCUMENTATION BASELINE COMPLETE (PENDING CLINICAL, EVIDENCE-APPRAISAL & REGULATORY REVIEWS)`**

---

## 1. Executive Summary & Explicit Completion-State Separation

> **Anti-Inflation Rule:** Phase 1 closeout **never** equates completed draft documentation or working API scaffolding with clinical approval or clinical validation. Every milestone status below is separated explicitly:

| Governance Dimension | Current Status (`2026-12-17`) | Exact Evidence / Explanation |
|---|---|---|
| **Research preparation complete** | **Yes (scoped baseline)** | Assigned topic chapter reviewed in full; `67` master sources + `14` WP6 regulatory/DDI sources catalogued and verified by lifecycle stage; synthetic-only boundaries locked. |
| **Documentation drafted** | **Yes (`WP1`–`WP9` complete as drafts)** | Intended use, scope lock, regulatory notes, WP1 reading notes, WP2 inventory/methodology/report, WP3 workflow (`v0.6`), WP4 matrix/questions (`v0.2`), WP5 input spec/CSV (`57` fields), WP6 DDI map (`36` claims, `40` matrix cells), WP7 protocol/templates, WP8 (`15` synthetic skeletons), and WP9 SRS/RTM/closeout authored. |
| **Technical implementation complete** | **Partial (walking skeleton & offline eval only)** | FastAPI `GET /`, `GET /health`, `POST /api/v1/cases/evaluate`, Pydantic v2 `SyntheticCaseRequest` (`31` request fields), non-clinical mock rules/RAG placeholders, canonical SHA-256 audit metadata, and offline `evaluation` suite (`31` passing `pytest` tests) exist. Executable rules, RAG `pgvector` pipeline, LLM gateway, NLI verifier, DB migrations, auth, and Next.js UI are **`not_implemented` / `deferred`**. |
| **Evidence appraisal complete** | **No (`0/67` master records appraised)** | Only `2/67` master articles (`SRC-CH-001`, `SRC-ADD-008` main HTML) and `13/14` WP6 labels/open-access papers have full text reviewed; formal GRADE/risk-of-bias clinical appraisal across paywalled guidelines (`ASH 2021`, `ESMO 2023`, `ASCO 2023`, `NCCN`) and pivotal RCTs remains pending. |
| **Clinician-approved** | **No (`0` approved items)** | No clinician reviewer has been appointed yet; `19/19` `WP4-Q-*` questions, `12/12` `WP6-Q-*` questions, `49` clinical WP5 fields, `36` DDI claims, and `15/15` `GOLD-*` cases remain **`pending`**. |
| **Clinically validated** | **No (zero clinical validation)** | No retrospective/prospective clinical evaluation or patient study has been performed; prototype uses synthetic data only. |

---

## 2. Work Package (`WP1`–`WP9`) Status Summary

| Work Package | Deliverable(s) Produced | Current Status | Key Quantitative Output |
|---|---|---|---|
| **WP1** — Chapter Review & Refs | `ash_topic6_reading_notes.md`, `ash_topic6_references.md`, `reference_triage.md`, `wp1_completion_report.md` | **Complete (reading notes)** | Verified `PMC12891429` (`Desai & Jaglal 2025`), extracted `52` refs (`51` PubMed + `1` abstract), Tables `1`–`4`, and identified absent thresholds. |
| **WP2** — Evidence Inventory | `data/evidence_inventory.csv`, `evidence_inventory_methodology.md`, `evidence_verification_report.md` (`v0.6`) | **Inventory verified; appraisal pending** | `67` records × `45` cols (`2` `full_text_reviewed`, `16` `full_text_located`, `41` `abstract_only`, `1` `landing_page_only`, `4` `restricted`, `2` `metadata_only`, `1` `unavailable`); `19` independent RCTs separated cleanly across relevance categories; `37` flagged `clinician_review_required = Yes`; `0/67` appraised/approved. |
| **WP3** — Clinical Workflow | `docs/phase1/wp3_clinical_workflow.md` (`DRAFT v0.6`) | **Draft complete; pending review** | `10`-stage workflow, `7` output categories, `5`-layer verification separation, `no_configured_rule_trigger_detected` framing, `UQ-1`–`UQ-10`. |
| **WP4** — Population & Exclusions | `wp4_population_exclusion_matrix.md`, `wp4_open_clinical_questions.md`, `wp4_completion_report.md` (`DRAFT v0.2`) | **Draft complete; pending review** | `35` §6 rows + `9` §7 missing-information rows (`WP4-UNK-001`–`008` + `WP4-NA-001`), `19` open `pending` questions (`WP4-Q-01`–`19`). |
| **WP5 + Walking Skeleton** | `wp5_input_specification.md`, `wp5_field_dictionary.csv`, `wp5_completion_report.md` + `backend/` walking skeleton | **Draft spec + local verified skeleton** | `57` dictionary fields (`31` `Yes_request` matched 1-to-1 to `SyntheticCaseRequest`), `POST /api/v1/cases/evaluate` + mock rules/RAG + deterministic SHA-256 audit metadata (`31` `pytest` tests + Uvicorn smoke test pass). |
| **WP6** — Drug Interaction Scope | `wp6_interaction_scope.md`, `wp6_source_inventory.csv`, `wp6_interaction_evidence.csv`, `wp6_coverage_matrix.csv`, `wp6_open_clinical_questions.md`, `wp6_completion_report.md` | **Draft complete; pending review** | `14` new `SRC-WP6-*` (`13` full-text reviewed US FDA / EU EMA / PMC papers + `1` India CDSCO `landing_page_only`) + `12` reused master IDs; `36` `DDI-*` claims (`10` conflicting); `40` DOAC matrix cells; `12` `pending` questions (`WP6-Q-01`–`12`). |
| **WP7** — Clinician Review Protocol | `docs/review_protocol.md`, `docs/templates/clinical_decision_log_template.csv`, `clinical_review_session_template.md`, `wp7_completion_report.md` | **Process draft; pending reviewer appointment** | `4` roles, `draft → checked → clinician-approved → frozen for validation` lifecycle, `5` × `30–45` min agenda, `~3.5–4.0 hrs` provisional clinician estimate (`0` hrs spent, `0` approved). |
| **WP8** — Golden Synthetic Cases | `golden_case_design_matrix.csv`, `golden_case_skeletons.yaml`, `wp8_completion_report.md` | **Design draft; `null` answers** | `15` cases (`GOLD-001`–`015`: `13` API-ready evaluable + `1` malformed intake test + `1` dual contradiction/injection case), all validated against `SyntheticCaseRequest`, all `expected_clinical_output: null`. |
| **WP9** — SRS & Phase 1 Closeout | `software_requirements_specification.md`, `phase1_closeout_report.md`, `requirements_traceability_matrix.csv` | **Draft complete (this milestone)** | `36` traceable SRS requirements (`17` implemented, `14` scaffolded, `4` not_implemented, `1` deferred); cross-document audit logged below. |

---

## 3. Cross-Document Consistency Verification (`Section 5` Audit)

Checked all 14 cross-document invariants across Phase 0 (`intended_use.md`, `scope_decision.md`, `regulatory_notes.md`), `README.md`, `model_strategy.md`, `model_evaluation_plan.md`, `WP1`–`WP8`, and `backend/`:

| Check | Result | Findings / Open Documentation Notes *(No Underlying Files Modified)* |
|---|---|---|
| Intended use & ASH Topic 6 scope agree | **Consistent** | Adult active cancer + acute VTE (`no_clinical_use`, synthetic-only) is identical across Phase 0 and WP1–WP9. |
| Acute CAT vs. extended (`>6m`) vs. prophylaxis (`Topic 5`) | **Consistent** | Strictly separated in scope doc, WP2 `evidence_relevance`, WP4 (`WP4-POP-001`/`002`, `EXC-003`), WP5 (`FLD-A-003`, `FLD-C-006`), WP8 (`GOLD-001`/`002`/`013`). |
| `Khorana` never applied to acute CAT treatment | **Consistent** | Blocked across WP1 Theme 5, WP3 §D.3, `WP4-NA-001`, `FLD-C-008`, `scope.py`, and `GOLD-002`. |
| `unknown` values never imputed normal | **Consistent** | Enforced across `FieldState`, `WP4-UNK-001`–`008`, WP5 schema, `scope.py`, and `GOLD-005`/`006`/`011`. |
| Mechanical valves agent-specific (not silent whole-case exit) | **Consistent** | Preserved across WP3 §C.11, `WP4-AGT-006`, WP6 `DDI-033`, and `GOLD-014`. |
| Pregnancy states non-demographically inferred | **Consistent** | 4 explicit clinical states enforced across WP3 §D.1, `WP4-AGT-005`/`UNK-005`, `FLD-D-015`, `case.py`, and `GOLD-001`/`014`. |
| Active bleeding vs. unknown bleeding separated | **Consistent** | Separated across `WP4-URG-001` vs. `WP4-UNK-001`, WP5, `GOLD-004` vs. `GOLD-005`. |
| `no_configured_rule_trigger_detected` != safety | **Consistent** | Enforced across WP3 §E.3/F.1, `scope.py`, `placeholder.py` (`not_evaluated`), `GOLD-001`. |
| DDI conflicts & gaps explicit | **Consistent** | Preserved across `wp6_interaction_evidence.csv` (`10` conflicting, `2` not_covered, `1` unresolved), `wp6_coverage_matrix.csv`, and `GOLD-010`–`013`. |
| Synthetic case answers unapproved (`null`) | **Consistent** | `15/15` `expected_clinical_output: null`, `pending` review. |
| Clinician approval pending | **Consistent** | `0` clinical approvals claimed across all deliverables; API returns `human_review_status="pending_clinician_review"`. |
| Model selection & fine-tuning deferred | **Consistent w/ clarification** | `docs/model_strategy.md` defines an offline benchmarking framework (`Qwen/Qwen3-8B` vs. `google/medgemma-2-E4B-it` pending HAI-DEF review; `A`–`F`), with **no weights downloaded, fine-tuning deferred post-baseline, inference kept provider-independent, and NLI verifier separated**. |
| Public static gallery vs. authenticated research UI separate | **Consistent** | Defined in `intended_use.md` §2; captured in SRS `NFR-002` / `NFR-003` (`frontend/` remains empty placeholder). |
| Always-on live GPU hosting not claimed free/live | **Consistent** | `model_strategy.md` §4 specifies `₹0` offline Kaggle/HF budget only; zero live GPU hosting implemented. |
| **Identified Non-Clinical Doc Discrepancies *(Open Issues Logged Honest-Only)*** | **3 minor non-blocking notes** | **(1)** [`README.md`](../../README.md) §11 & [`docs/intended_use.md`](../intended_use.md) §5 still describe Phase-0 Foundation status (`/` and `/health` only) and predate `POST /api/v1/cases/evaluate` and WP1–WP9. **(2)** Master [`data/evidence_inventory.csv`](../../data/evidence_inventory.csv) still lists `SRC-ADD-004` (`ITAC 2022`) as `full_text_located` per WP2 (`2/67` reviewed), whereas WP6 retrieved/read `PMC9236567` Panel 2 & Treatment text (`wp6_completion_report.md` reconciles both without mutating WP2 CSV). **(3)** WP6 recorded `2` future WP5 field-granularity change requests (`wp6_interaction_scope.md` §6) while leaving WP5 untouched. |

---

## 4. What Phase 1 Achieved vs. Did Not Achieve

### Achieved
- Complete end-to-end clinical specification draft covering pathway workflow (`WP3`), eligibility/missing-data matrix (`WP4`), typed `57`-field intake specification (`WP5`), source-verified 4-DOAC regulatory & oncology DDI evidence map (`WP6`), practical clinician-review governance (`WP7`), `15` WP5-validated synthetic case skeletons (`WP8`), and `36`-requirement SRS/RTM (`WP9`).
- Verified working non-clinical FastAPI walking skeleton (`POST /api/v1/cases/evaluate`) + `31` deterministic `pytest` tests + `pip check` + local Uvicorn HTTP smoke test on 8 GB RAM hardware.

### Not Achieved (Still Pending)
- Zero clinician-reviewed or clinician-approved clinical rules, thresholds, DDI exclusions, or golden answers.
- Zero paywalled guideline full texts retrieved (`ASH 2021`, `ESMO 2023`, `ASCO 2023`, `NCCN`) and zero downloadable India CDSCO package inserts.
- Zero executable clinical rules, PostgreSQL/pgvector ingestion/migrations, LLM gateway, NLI entailment verifier, auth/RBAC, Next.js UI, or live Docker Compose runtime tests.
- Zero legal/regulatory sign-off on Phase 0 MDSW/CDS compliance or Google HAI-DEF licence terms.

---

## 5. Phase 1 Exit Assessment *(Separated Governance Gates)*

| Assessment Gate | Status | Justification & Entry Criteria for Advancement |
|---|---|---|
| **`READY_FOR_NEXT_TECHNICAL_PHASE`** | **CONDITIONAL YES *(for non-clinical infrastructure only)*** | **Yes** for building non-clinical Phase 2 infrastructure: updating `README.md`/Phase-0 status notes, PostgreSQL 16 + `pgvector` Alembic migrations, append-only audit persistence, hybrid RAG schema/ingestion of *already-open* copyright-cleared sources, provider-independent LLM/NLI verifier interfaces, and offline synthetic baseline benchmarking harness. **No** for encoding clinical decision thresholds. |
| **`PENDING_CLINICIAN_REVIEW`** | **YES — ACTIVE GATE (`0` approved)** | Must appoint Clinical Reviewer(s), complete Checking (`draft → checked`), and run WP7 Sessions 1–5 adjudicating `WP4-Q-01`–`19`, `WP6-Q-01`–`12`, `DDI-001`–`036`, and `GOLD-001`–`015` before any executable clinical rule (`FR-005`) or expected clinical test key (`DATA-002`) is written. |
| **`PENDING_EVIDENCE_APPRAISAL`** | **YES — ACTIVE GATE (`0/67` master appraised)** | Institutional procurement & formal appraisal needed for `ASH 2021`, `ESMO 2023`, `ASCO 2023`, `NCCN`, `TacDOAC`, India CDSCO PIs (`SRC-WP6-009`), and pivotal RCT protocols (`WP6-Q-12`). |
| **`PENDING_REGULATORY_REVIEW`** | **YES — ACTIVE GATE** | Qualified regulatory/legal review of `CDSCO/MD/GD/MDSW/01/2026` (`Form MD-12/MD-13` boundaries), India DPDP/privacy rules, source copyright licences, and HAI-DEF terms required prior to any clinician-facing live pilot (`OPS-003`). |
| **`BLOCKED`** | **YES for executable clinical rules & clinical use; NO for Phase 1 draft closeout** | **Executable clinical rule coding & clinical use claims are strictly `BLOCKED`** pending `PENDING_CLINICIAN_REVIEW`, `PENDING_EVIDENCE_APPRAISAL`, and `PENDING_REGULATORY_REVIEW`. Phase 1 draft documentation baseline itself is **unblocked and ready to close as `DRAFT v0.1`**. |

### Recommended Next Phase & Entry Criteria
1. **Immediate Clinical Governance Action:** Appoint Clinical Reviewer (`WP7`), run factual Checking (`draft → checked`), and convene Sessions 1–4 (`docs/review_protocol.md`) while procuring restricted guideline full texts and India CDSCO package inserts.
2. **Parallel Non-Clinical Engineering Phase (`Phase 2A`):** Build PostgreSQL + `pgvector` schema/migrations, append-only audit log table, provider-independent LLM/NLI verifier interfaces, and Docker Compose verification—without embedding unapproved clinical rules—awaiting frozen WP7 outputs before Phase `2B` rules engine & WP8 benchmark execution.
