# Thrombosis Copilot — Software Requirements Specification (`SRS`)

**Document Version:** `0.1.0-wp9` (`DRAFT v0.1`)  
**Status:** **`DRAFT v0.1 — PENDING PROJECT-OWNER REVIEW & CLINICIAN REVIEW WHERE APPLICABLE`**  
**Pathway:** ASH Topic 6 — Direct Oral Anticoagulants (DOACs) in Cancer-Associated Thrombosis (CAT)  
**Traceability Matrix:** [`docs/phase1/requirements_traceability_matrix.csv`](requirements_traceability_matrix.csv) (`36` requirements: `17` implemented, `14` scaffolded, `4` not_implemented, `1` deferred)  
**Date:** 17 December 2026  

---

## 1. Document Purpose, Status, and Version

This Software Requirements Specification (`SRS v0.1`) consolidates Phase 0 governance/regulatory locks and Phase 1 clinical, input, workflow, DDI, review, and synthetic-case specifications (`WP1`–`WP8`) into a single traceable engineering baseline.

- **Document Status:** `DRAFT v0.1` — neither clinically approved nor clinically validated.
- **Anti-Inflation Rule:** Placeholder modules (such as `run_mock_rules`, `run_mock_retrieval`, offline evaluation heuristics, and Compose scaffolds) are explicitly classified as `scaffolded`, `not_implemented`, or `deferred` rather than `implemented`.

---

## 2. Product Overview and Research-Only Intended Use

Thrombosis Copilot is a **research prototype** studying evidence-grounded antithrombotic clinical decision support using strictly synthetic patient profiles (`docs/intended_use.md`). It investigates whether deterministic safety/scope checks paired with hybrid RAG retrieval, constrained LLM explanation, multi-layer verification, and explicit `known` / `unknown` / `not_applicable` state handling can surface guideline/DDI evidence transparently and refuse safely when required data or authority is absent.

**Core Architectural Principle:**  
> *"The LLM explains, the rules engine decides, and the system refuses when it cannot do either safely."*

---

## 3. Target Population and Pathway Boundaries

- **Provisional Target Population:** Adults with active cancer and objectively confirmed acute venous thromboembolism (`DVT` or `PE`) where DOAC suitability in cancer-associated thrombosis (`ASH Topic 6`) is evaluated (`docs/scope_decision.md` §1; `WP4-POP-001`).
- **Explicit Distinctions Enforced Across All Specs:**
  - Acute initial/short-term CAT treatment (`0–6` months) vs. extended secondary prevention (`>6` months, `WP4-POP-002` / `WP4-Q-03`) vs. primary thromboprophylaxis (`ASH Topic 5`, `WP4-EXC-003`, outside Version 1 acute treatment scope).
  - Non-CAT risk scores (`Khorana`, `Caprini`, `Rogers`, `HAS-BLED`, `CHA2DS2-VASc`) are never applied to acute CAT treatment (`WP4-NA-001`).
  - Whole-pathway exclusions (`WP4-EXC-001`–`005`) remain distinct from agent-specific limitations (`WP4-AGT-001`–`012`, e.g., concomitant mechanical heart valve `WP4-AGT-006`).

---

## 4. Intended Users and Operating Environment

- **Primary Users:** Authenticated clinical researchers, clinicians acting as domain reviewers under [`docs/review_protocol.md`](../review_protocol.md), and software/ML researchers running synthetic evaluations (`docs/intended_use.md` §2).
- **Planned Public Access (Later Phase):** Read-only static gallery of pre-generated, non-interactive synthetic cases with zero live LLM inference (`NFR-003`).
- **Explicitly Excluded Users:** Patients, caregivers, students seeking care advice, and clinicians managing real patients.
- **Operating Environment:** Local Python `3.12` / FastAPI / Pydantic v2 backend (verified on Windows 11, `8 GB` RAM); containerized PostgreSQL 16 + `pgvector 0.8.7` (`docker-compose.yml`, not yet runtime-tested locally); offline evaluation target budget `₹0` for baseline development (`docs/model_strategy.md` §4).

---

## 5. Explicit Exclusions and Unresolved Scope Decisions

- **Excluded Indications & Actions:** Autonomous prescribing, medication ordering, real-time bedside diagnosis, medical image/signal analysis, ingestion/transmission of real PHI/PII, and isolated deferred ASH Topics (`Topic 1` cryptogenic stroke, `Topic 3` CAD/PAD, `Topic 5` primary prophylaxis).
- **Unresolved Decisions (`pending_clinician_review`):**
  - All **`19`** WP4 open clinical questions (`WP4-Q-01`–`WP4-Q-19`: adult/remission/acute boundaries, Topic 2/4 overlaps, extended `>6` mo therapy, incidental/CVC/breakthrough VTE, bleeding/ICH/CNS/platelet/CrCl-vs-eGFR/hepatic cutoffs, 4-state pregnancy/lactation policy, GI/GU lesions, GI surgery/emesis, dabigatran, triple-positive APS, guideline hierarchy).
  - All **`12`** WP6 DDI open clinical questions (`WP6-Q-01`–`WP6-Q-12`: US FDA vs. EU EMA divergence, clarithromycin cohort signal, edoxaban 30 mg P-gp divergences, oncology TKIs/doxorubicin/ARPIs/dexamethasone, antiemetics/unlisted drugs, PD co-meds, India CDSCO insert & paywalled guideline full-text procurement).
  - Regulatory counsel review (`docs/regulatory_notes.md` §3; `OPS-003`).

---

## 6. Functional Requirements (`FR-001`–`FR-010`)

*(Complete cross-references appear in [`requirements_traceability_matrix.csv`](requirements_traceability_matrix.csv).)*

| ID | Requirement Statement | Priority | Source Doc / Section | Implementation Status | Verification Method | Clinical Approval Status |
|---|---|---|---|---|---|---|
| **FR-001** | **Synthetic Case Intake:** Expose FastAPI `POST /api/v1/cases/evaluate` accepting structured synthetic requests and returning structured metadata while preserving `GET /` and `GET /health`. | `must` | WP5 report §4; `cases.py`, `main.py` | `implemented` *(intake & placeholder routing only)* | `pytest` (`test_cases.py`, `test_health.py`) + local Uvicorn HTTP smoke test | `pending_clinician_review` |
| **FR-002** | **Structured Field States:** Enforce explicit `known`, `unknown`, and `not_applicable` states across inputs without normal defaults, rejecting `not_applicable` on `30` universal fields and preserving 4-state pregnancy handling without demographic inference. | `must` | WP3 §D.1; WP5 §4; `wp5_field_dictionary.csv` (`57` fields) | `implemented` *(`31` request + `6` provenance/system fields modeled; `20` sub-fields `deferred`)* | `pytest` state/value/4-state assertions + WP8 `GOLD-001`–`015` schema audit | `pending_clinician_review` |
| **FR-003** | **Input Validation & Contradictions:** Strictly validate types, canonical units, boolean non-coercion, required keys (`HTTP 422`), cross-field contradictions (`contradictory_input_indicators`), and `WP4-NA-001` non-applicable score flagging. | `must` | WP3 §D.3, §E.2; WP5 §3, §5; `case.py`, `scope.py` | `implemented` | `pytest` parameterized `422` tests + `GOLD-002`/`003`/`015a`/`015b` | `pending_clinician_review` |
| **FR-004** | **Structural Scope Assessment:** Classify `provisional_in_scope_pending_rules`, `provisional_out_of_scope_signal`, `provisional_scope_unresolved_clinician_review`, and `insufficient_data` purely from explicit structural states without determining clinical eligibility. | `must` | WP4 matrix; WP3 §B, §E.1; `scope.py` | `implemented` *(structural routing only)* | `pytest` scope routing checks + explicit non-clinical wording audit | `pending_clinician_review` |
| **FR-005** | **Deterministic Rules Interface:** Isolate clinical eligibility, organ/lab gating, and DDI checks behind a versioned deterministic interface emitting `not_configured` / `clinical_safety_status="not_evaluated"` until clinician-approved rules exist. | `must` | Intended Use §5; WP3 §E.3; WP7 §H.5; `placeholder.py` | `scaffolded` *(placeholder interface exists; executable clinical rules `not_implemented`)* | `pytest` asserts `status="not_configured"`, `rules_loaded=False` | `pending_clinician_review` |
| **FR-006** | **Evidence Retrieval Interface:** Isolate hybrid retrieval (`PostgreSQL + pgvector 0.8.7`) behind a traceable interface returning `source_id`, `chunk_id`, `version`, `date`, and currency tags; placeholder emits empty `evidence_references=[]` without citation fabrication. | `must` | `README.md`; WP2 methodology; WP3 §E.4–5; `rag/placeholder.py` | `scaffolded` *(placeholder interface exists; RAG ingestion & DB search `not_implemented`)* | `pytest` asserts `retrieval_executed=False` & `evidence_references=[]` | `pending_clinician_review` |
| **FR-007** | **Constrained LLM Explanation Interface:** Synthesize plain-language structured explanations solely from deterministic rule outcomes and curated evidence bundles via a provider-independent gateway. | `must` | Intended Use §5; WP3 §E.6; `app/llm/__init__.py` | `not_implemented` *(zero LLM calls implemented)* | Deferred to Phase 2+ structured-output & refusal tests | `pending_clinician_review` |
| **FR-008** | **Output Verification Layers:** Enforce 5 distinct layers: (1) schema validity, (2) deterministic rule consistency / non-leakage in refusals, (3) bundle citation existence, (4) claim-level entailment assessment, and (5) separate human clinical review. | `must` | WP3 §E.7; `model_evaluation_plan.md`; `evaluation/metrics.py` | `scaffolded` *(offline evaluation heuristics exist in `metrics.py`; live runtime verifier `not_implemented`)* | Offline heuristics verified in `test_evaluation.py` (`14` tests) | `pending_clinician_review` |
| **FR-009** | **Human Review Workflow:** Permanently return `human_review_status="pending_clinician_review"` on prototype drafts and govern specifications through `draft → checked → clinician-approved → frozen for validation` (`deferred`, `rejected`, `superseded`). | `must` | WP3 §E.7, §F.1; WP7 `docs/review_protocol.md`; `cases.py` | `scaffolded` *(response field implemented; reviewer UI & decision DB `not_implemented`)* | `pytest` response assertions + WP7 CSV template verification | `pending_clinician_review` |
| **FR-010** | **Audit Metadata & Traceability:** Generate deterministic SHA-256 `input_snapshot_hash` and `response_hash` (canonical JSON, timestamp-independent) plus `schema_version` / component placeholders without logging raw patient-like payloads; persistent append-only DB store planned later. | `must` | WP3 §E.9; WP5 §D; `audit/metadata.py` | `implemented` *(per-response audit metadata implemented; persistent append-only audit store `not_implemented`)* | `pytest` canonical key-order, UTC-offset, & timestamp-invariance tests | `provisional_engineering` |

---

## 7. Non-Functional Requirements (`NFR-001`–`NFR-007`)

| ID | Requirement Statement | Priority | Source Doc / Section | Implementation Status | Verification Method | Approval Status |
|---|---|---|---|---|---|---|
| **NFR-001** | **Privacy & Synthetic-Only Safeguards:** Require `synthetic_data_attestation=True`, block PHI markers in `synthetic_case_id`, plan secondary free-text screening (acknowledging automated filters are never a guarantee), and block external forwarding/logging of suspected PHI (`WP4-EXC-005`). | `must` | Intended Use §7; WP3 §A.1, §E.1 | `scaffolded` *(attestation & ID regex implemented; free-text screening `not_implemented`)* | `pytest` (`422` on `attestation=False` & `MRN-` IDs) | `provisional_engineering` |
| **NFR-002** | **Security & Access Control:** Protect live evaluation endpoints, clinical review tools, and decision logs behind authenticated research-reviewer RBAC before any shared/hosted exposure. | `must` | Intended Use §2; WP9 architectural constraints | `not_implemented` | Future auth integration tests | `provisional_engineering` |
| **NFR-003** | **Public Gallery Separation:** Keep any future public showcase strictly as a static, read-only gallery of pre-generated synthetic cases with zero live model calls, separate from authenticated researcher APIs. | `deferred` | Intended Use §2; WP9 architectural constraints | `deferred` *(`frontend/` empty scaffold)* | Future static frontend build & route-isolation check | `provisional_engineering` |
| **NFR-004** | **Reliability & Safe Fallback:** Reject malformed inputs cleanly (`HTTP 422`) and route runtime rules/RAG/LLM/verifier errors to `Output Category 7` without ever leaking raw unverified model text. | `must` | WP3 §E.8, §F.7; WP5 §5 | `scaffolded` *(`HTTP 422` rejection implemented; runtime Category 7 LLM fallback `not_implemented`)* | `pytest` negative suite + Uvicorn `422` smoke test | `provisional_engineering` |
| **NFR-005** | **Reproducibility & Versioning:** Track `schema_version`, `app_version`, `rules_version`, `retrieval/corpus_snapshot_id`, `model_id`, `prompt_version`, and `verifier_version` across runs and evaluation configs. | `must` | WP3 §E.9; `model_evaluation_plan.md` §3; `metadata.py`, `evaluation/config.py` | `implemented` *(audit metadata + `ExperimentConfig` comparability validators)* | `pytest` (`test_evaluation.py`, `test_cases.py`) | `provisional_engineering` |
| **NFR-006** | **Maintainability & Modularity:** Keep rules, RAG, LLM, verifier, audit, and schemas decoupled cleanly in Python `3.12`, FastAPI, Pydantic v2, with CWD-independent `TC_*` config, non-root `Dockerfile`, and `127.0.0.1`-bound `pgvector:0.8.7` Compose. | `must` | `README.md`; `config.py`; `Dockerfile`; `docker-compose.yml` | `scaffolded` *(Python modules & Docker configs exist; live Docker build/runtime unverified without Docker installed)* | `test_config.py` + repository layout audit | `provisional_engineering` |
| **NFR-007** | **Testability & Constrained-Hardware Execution:** Maintain fast deterministic `pytest` execution (`< 5s`) and clean `pip check` on `8 GB` RAM Windows laptops without requiring live LLMs or Docker for unit/API verification. | `must` | `model_strategy.md` §4; `wp5_completion_report.md` | `implemented` | `pytest -v` (`31 passed`), `pip check` (`0` broken reqs) | `provisional_engineering` |

---

## 8. Safety Requirements & Prohibited Behaviours (`SAFE-001`–`SAFE-008`)

| ID | Safety Invariant / Prohibited Behaviour | Priority | Source Doc / Section | Implementation Status | Verification Method | Clinical Approval Status |
|---|---|---|---|---|---|---|
| **SAFE-001** | Never convert `unknown` or omitted values into `"normal"`, `"negative"`, or `"absent"` (`WP4-UNK-001`–`008`). | `must` | Intended Use §7; WP4 §7; `GOLD-005`–`007`, `011` | `implemented` *(at intake/scope layer)* | `pytest` `test_unknown_values_preserved_without_normal_imputation` | `pending_clinician_review` |
| **SAFE-002** | Keep known/suspected active bleeding (`WP4-URG-001`) strictly separate from `unknown` bleeding (`WP4-UNK-001`); never auto-escalate `unknown` bleeding to urgent haemorrhage. | `must` | WP3 §C.4; WP4 §6–7; `GOLD-004` vs. `GOLD-005` | `scaffolded` *(state separation modeled; urgent rule thresholds pending WP7)* | WP8 schema audit (`GOLD-004`/`005`) | `pending_clinician_review` |
| **SAFE-003** | Never infer `pregnancy_status` or `lactation_status` from sex, gender, or demographics (`4` explicit states preserved). | `must` | WP3 §C.8, §D.1; WP5 §4; `GOLD-001`, `GOLD-014` | `implemented` | `pytest` + absence of sex/gender inference fields | `pending_clinician_review` |
| **SAFE-004** | Never treat missing medication lists as DDI-free (`WP4-UNK-008`) and never equate unlisted/`not_covered` drugs with `"no interaction"` (`WP4-UNK-007`, WP6 §5). | `must` | WP4 §7; WP6 §5; `DDI-021`; `GOLD-011`, `GOLD-012` | `scaffolded` *(empty list requires `confirmed_complete`; DDI rules `not_implemented`)* | `pytest` `concurrent_medications=[]` check | `pending_clinician_review` |
| **SAFE-005** | Never emit autonomous prescribing, patient-specific dosing orders, or comparative DOAC superiority rankings (`treatment_recommendation_emitted=False`). | `must` | Intended Use §6; WP5 §7.D; WP6 §4 | `implemented` *(in walking skeleton)* | `pytest` checks literal `False` & absence of prescription keys | `pending_clinician_review` |
| **SAFE-006** | Never represent `no_configured_rule_trigger_detected`, passing automated heuristics, or absence of safety flags as proof of clinical safety, DOAC eligibility, or clinician approval. | `must` | WP3 §E.3, §E.7; `model_evaluation_plan.md` §2 | `implemented` *(in schema/scope/evaluation)* | `pytest` `test_not_detected_is_never_marked_clinically_safe` & `test_cases.py` | `pending_clinician_review` |
| **SAFE-007** | Keep mechanical heart valves as agent-specific DOAC limitations within CAT (not automatic whole-case exits) and enforce triple-positive APS FDA warnings pending clinician policy (`WP4-AGT-006`, `012`, `DDI-033`). | `must` | WP3 §C.11; WP4 §6; WP6 `DDI-033`; `GOLD-014` | `scaffolded` *(field/case designed; clinical rules pending)* | WP8 schema audit (`GOLD-014`) | `pending_clinician_review` |
| **SAFE-008** | Enforce score applicability guards returning `not_applicable` for non-acute-CAT scores (`Khorana`, `Caprini`, `Rogers`, `HAS-BLED`, `CHA2DS2-VASc`). | `must` | Scope Decision §5; `WP4-NA-001`; `GOLD-002` | `implemented` *(for supplied `external_risk_score_supplied` field)* | `pytest` `test_not_applicable_values_and_score_guard_preserved` | `pending_clinician_review` |

---

## 9. Evidence and Citation Requirements (`EVID-001`–`EVID-003`)

- **`EVID-001` (`must`, `implemented`):** Preserve strict separation across the 7 verification stages (`bibliographic`, `located`, `retrieved`, `reviewed`, `appraised`, `clinical interpretation`, `clinician approved`) across [`data/evidence_inventory.csv`](../../data/evidence_inventory.csv) (`67` records, `2` main articles reviewed, `0` appraised/approved) and [`wp6_source_inventory.csv`](wp6_source_inventory.csv) (`14` WP6 records, `13` full-text reviewed, `1` CDSCO `landing_page_only`).
- **`EVID-002` (`must`, `implemented`):** Distinguish functional authority roles across Tier 1 regulatory labels (`US FDA`, `EU EMA`, `India CDSCO`), Tier 2 CAT guidelines/Delphi consensus, and Tier 3 independent RCTs (`19` across inventory categories) vs. secondary/post-hoc papers.
- **`EVID-003` (`must`, `scaffolded`):** Preserve conflicting guideline, regulatory-label (`FDA vs. EMA`), and DDI source (`EHRA vs. Janusmed/SPC vs. cohort`) positions side-by-side (`Category 5`) without silent reconciliation; runtime conflict explanation remains `not_implemented`.

---

## 10. Model and Inference Strategy (`MOD-001`–`MOD-003`)

- **`MOD-001` (`must`, `not_implemented`):** Isolate LLM inference behind a provider-independent gateway decoupled from offline training infrastructure. Initial benchmarking with `Qwen/Qwen3-8B` (Apache 2.0) and conditional comparison `google/medgemma-2-E4B-it` (blocked pending HAI-DEF licence review) or hosted synthetic-only evaluation APIs remains governed by `docs/model_strategy.md` and `model_evaluation_plan.md`, with **no weights downloaded, no model selected for production, and fine-tuning deferred** until baseline RAG benchmarks establish a genuine structural gap.
- **`MOD-002` (`should`, `scaffolded`):** If QLoRA fine-tuning (`Qwen/Qwen3-8B`, Experiments `E`–`F`) is ever pursued after baseline benchmarking (`A`–`D`), fine-tune solely for JSON adherence, citation discipline, and refusal faithfulness—**never** to memorize clinical thresholds—and **never** distill MedGemma outputs into Qwen training data.
- **`MOD-003` (`should`, `scaffolded`):** Evaluate a dedicated NLI/entailment model for claim-level evidence grounding (`claim_support_verified`) rather than relying solely on an 8B LLM or LLM-judge.

---

## 11. Data and Evaluation Strategy (`DATA-001`–`DATA-002`)

- **`DATA-001` (`must`, `implemented`):** Enforce strict `train` / `validation` / `test` / `red_team` dataset split isolation with canonical and deterministic near-duplicate leakage validation ([`backend/app/evaluation/dataset.py`](../../backend/app/evaluation/dataset.py), [`docs/datasets/README.md`](../datasets/README.md)).
- **`DATA-002` (`must`, `implemented` as draft):** Maintain WP8 synthetic case matrix & skeletons ([`golden_case_design_matrix.csv`](golden_case_design_matrix.csv), [`golden_case_skeletons.yaml`](golden_case_skeletons.yaml), `GOLD-001`–`015`) with `expected_clinical_output: null` and `clinician_review_status: pending` until WP7 sign-off authorizes ground-truth answers.

---

## 12. Deployment Direction and Constraints (`OPS-001`–`OPS-003`)

- **`OPS-001` (`should`, `scaffolded`):** Keep frontend (`frontend/`) and backend (`backend/`) independently deployable with PostgreSQL 16 + `pgvector 0.8.7` persistent volumes/migrations planned (`docker-compose.yml`). Premature dual-deployment splits and dedicated GPU hosting are intentionally avoided until clinical rules and walking-skeleton integration pass WP7/Phase 2 validation.
- **`OPS-002` (`must`, `implemented`):** Offline evaluation budget stays at `₹0` (Kaggle/HF free-tier limits); always-on production GPU hosting is explicitly neither claimed free nor implemented.
- **`OPS-003` (`must`, `not_implemented`):** Formal legal/regulatory counsel review under India `CDSCO/MD/GD/MDSW/01/2026` (`MDR-2017` Form MD-12/MD-13 Test Licence boundaries) and comparative U.S. FDA `CDS` Criterion 4 transparency remains required before any non-synthetic or clinician-facing evaluation ([`docs/regulatory_notes.md`](../regulatory_notes.md)).

---

## 13. External Dependencies and Unresolved Decisions

1. **Appointment of Clinical Reviewer(s)** & completion of WP7 `30–45` min review sessions (`WP4-Q-01`–`19`, `WP6-Q-01`–`12`, `WP8` expected answers).
2. **Institutional full-text procurement** of paywalled/restricted guidelines (`ASH 2021`, `ESMO 2023`, `ASCO 2023`, `NCCN v2.2024`), `TacDOAC`, and **India CDSCO** package inserts (`SRC-WP6-009`), plus copyright/licence clearance prior to RAG ingestion.
3. **Formal regulatory applicability & Google HAI-DEF licence review.**

---

## 14. Acceptance Criteria & Traceability Matrix

- Full 36-row mapping of every `FR-*`, `NFR-*`, `SAFE-*`, `EVID-*`, `MOD-*`, `DATA-*`, and `OPS-*` requirement to originating WP documents, source IDs, implementation paths, verification commands, clinical review statuses, and blockers is maintained in [`docs/phase1/requirements_traceability_matrix.csv`](requirements_traceability_matrix.csv).
- **Release Gate for Any Future Clinical Rule Encoding:** `100%` of relevant WP4/WP6 items transitioned to `clinician-approved` → `frozen for validation` under [`docs/review_protocol.md`](../review_protocol.md), passing `pytest -v` + schema/refusal invariants.

---

## 15. Risks, Limitations, and Future Work

- **Clinical Safety Risk:** `0/67` master inventory records are formally appraised and `0` rules are clinician-approved; automated checks cannot substitute for medical judgement.
- **Documentation Currency Note:** Root [`README.md`](../../README.md) §11 still summarizes pre-WP5 Foundation status (`/`, `/health` only) and `intended_use.md` §5 lists capabilities *"As of Phase 0"* prior to `POST /api/v1/cases/evaluate`; flagged in [`phase1_closeout_report.md`](phase1_closeout_report.md) without altering earlier phase docs.
- **Next Recommended Technical Phase:** **Phase 2 — Clinician-Reviewed Specification Freeze, DB/RAG Foundation & Baseline Evaluation Harness** (blocked on WP7 clinician sign-off for executable clinical rules, unblocked for pure engineering persistence/RAG-schema infrastructure).
