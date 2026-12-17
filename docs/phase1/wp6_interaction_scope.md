# Thrombosis Copilot — Phase 1, WP6: Drug-Interaction Scope & Evidence Map (`DRAFT v0.1`)

**Project:** Thrombosis Copilot  
**Pathway:** ASH Topic 6 — Direct Oral Anticoagulants (DOACs) in Cancer-Associated Thrombosis (CAT)  
**Companion Artifacts:** [`wp6_source_inventory.csv`](wp6_source_inventory.csv), [`wp6_interaction_evidence.csv`](wp6_interaction_evidence.csv), [`wp6_coverage_matrix.csv`](wp6_coverage_matrix.csv), [`wp6_open_clinical_questions.md`](wp6_open_clinical_questions.md), [`wp6_completion_report.md`](wp6_completion_report.md)  
**Date:** 17 December 2026  
**Approval Status:** **`DRAFT v0.1 — EVIDENCE MAPPING ONLY; PENDING CLINICIAN REVIEW (WP7)`**

> **Core Boundary:** WP6 defines the traceable drug-interaction evidence map and uncertainty/unknown-handling specification for synthetic CAT research. It does **not** implement executable DDI rules, dose adjustments, drug-selection rankings, or an external live DDI database. *"The LLM explains, the rules engine decides, and the system refuses when it cannot do either safely."*

---

## 1. Scope and Exclusions

### Included in WP6 Scope
- Source-traceable interaction and absorption/exposure mapping for **four individual DOACs** (**apixaban**, **rivaroxaban**, **edoxaban**, **dabigatran**) across adults with active cancer and acute VTE (`Topic 6`).
- Pharmacokinetic (`A`), oncology/supportive-care (`B`), pharmacodynamic/bleeding (`C`), and exposure/absorption/non-DDI regulatory boundary categories (`D`), including renal/hepatic compounding and label warnings for triple-positive antiphospholipid syndrome (`APS`) and prosthetic heart valves.
- Explicit specification of missing/unknown medication and unverified-DDI system behaviour aligned with WP4 (`WP4-UNK-007`, `WP4-UNK-008`) and WP5 (`FLD-E-001`–`FLD-E-006`).

### Explicitly Excluded from WP6
- Executable interaction rules, hard contraindication overrides, or automated dose adjustments (deferred to clinician sign-off in WP7 and rule implementation thereafter).
- Treating dabigatran as clinically equivalent to apixaban/rivaroxaban/edoxaban in acute CAT (`SRC-CH-001` STMT-06 documents lack of prospective CAT RCTs).
- Recommending one DOAC over another or inferring clinical safety from absence of a database entry (`not_covered != no_interaction`).
- Live integration of third-party external DDI APIs/databases (`DDInter`, `Lexicomp`, `Drugs.com`) into the running FastAPI backend.

---

## 2. Four-Category Interaction Taxonomy (`A`–`D`)

| Category | Scope Covered | Key Distinction Enforced |
|---|---|---|
| **A. Pharmacokinetic (`PK`)** | `P-gp`, `CYP3A4` (plus rivaroxaban `CYP2J2`/`BCRP` label properties), strong dual inhibitors, strong dual/P-gp inducers, selective/moderate P-gp modulators, and renal-clearance amplification of P-gp DDIs. | Agents differ markedly: **apixaban** (`27%` renal; `CYP3A4` + `P-gp`) and **rivaroxaban** (`36%` renal; `CYP3A4`/`2J2` + `P-gp`/`BCRP`) vs. **edoxaban** (`50%` renal; `P-gp`, minimal `<4%` `CYP3A4`) vs. **dabigatran** (`80%` renal; `P-gp` only, non-CYP450). |
| **B. Cancer Treatments & Supportive Care** | Tyrosine kinase inhibitors (`TKIs`), cytotoxics (`doxorubicin`, `vinblastine`, platinums, antimetabolites, alkylators, mAbs), ARPIs (`enzalutamide`, `apalutamide`, `abiraterone`), corticosteroids (`dexamethasone`), calcineurin inhibitors (`cyclosporine`, `tacrolimus`), azole antifungals (`ketoconazole`, `itraconazole`, `voriconazole`, `posaconazole`, `fluconazole`), macrolides (`clarithromycin`, `erythromycin`, `rifampin`), and antiemetics (`aprepitant`, `fosaprepitant`, `netupitant`, `ondansetron`). | Never assume a cancer drug interacts without source citation; separate direct `CYP3A4`/`P-gp` modulation from chemotherapy myelotoxicity (`72%` of agents in `SRC-WP6-011`) and emesis risk. |
| **C. Pharmacodynamic (`PD`) & Bleeding Risk** | Concurrent antiplatelet drugs (`aspirin`, `clopidogrel`, `prasugrel`, `ticagrelor`, DAPT), `NSAIDs`, `SSRIs`/`SNRIs`, and thrombolytics/fibrinolytics. | Additive haemostatic/mucosal bleeding risk is strictly separated from `CYP3A4`/`P-gp` clearance DDIs (noting ticagrelor loading also shows a `P-gp` effect on dabigatran unless staggered 2 hours, `SRC-WP6-012`). |
| **D. Exposure, Absorption & Non-DDI Boundaries** | Duplicate/concurrent anticoagulation (`UFH`/`LMWH`/`VKA`/other DOACs), GI/bariatric surgery anatomy, `rivaroxaban` food requirement (`15/20 mg`), `dabigatran` intact-capsule requirement (`+75%` exposure if opened), active chemotherapy vomiting/malabsorption, herbal supplements (`St. John's wort` vs. unstandardized herbals), plus FDA triple-positive APS and mechanical-valve warnings. | Separates physical delivery/absorption/disease warnings from enzymatic DDIs; transitions vs. chronic duplicate anticoagulation stay distinct. |

---

## 3. Four-DOAC Individual Investigation Summary

*(No DOAC is recommended over another; each drug carries distinct evidence gaps and label rules.)*

| DOAC | Key Enzymatic / Transporter Pathways | Renal Elimination (`SRC-CH-001` Table 2 / Labels) | Primary WP6 Takeaways & Coverage Pattern |
|---|---|---|---|
| **Apixaban** | `CYP3A4` + `P-gp` | ~`27%` | Highest CAT RCT/extended evidence base (`Caravaggio`, `ADAM-VTE`, `EVE`, `API-CAT`), lowest renal dependence. **Major label conflict (`WP6-Q-01`):** US FDA allows `50%` reduction at `5/10 mg` BID with ketoconazole/itraconazole/ritonavir (`avoid` at `2.5 mg` BID), whereas EU EMA states **not recommended** and explicitly lists **voriconazole/posaconazole**. FDA/EMA exempt clarithromycin PK (`DDI-004`), conflicting with observational major-bleeding hospitalizations. |
| **Rivaroxaban** | `CYP3A4/5`, `CYP2J2`, `P-gp`, `BCRP (ABCG2)` | ~`36%` | US FDA & EU EMA consistently avoid strong dual inhibitors/inducers; mandatory organ coupling in `CrCl 15–<80 mL/min` with moderate CYP3A4/P-gp inhibitors (e.g., erythromycin). Mandatory food (`15/20 mg`) and gastric release requirement (avoid administration distal to stomach). |
| **Edoxaban** | `P-gp` (minimal `<4%` `CYP3A4`) | ~`50%` | Minimal CYP3A4 liability spares selective CYP3A4-only interactions (`12` oncology drugs consistently `No DDI` in `SRC-WP6-010`). **Major indication/jurisdiction divergence (`WP6-Q-03`):** US FDA DVT/PE drops to `30 mg` for certain P-gp inhibitors (contrast NVAF Sec 7.3 non-reduction), while EU EMA mandates `30 mg` for ciclosporin/dronedarone/erythromycin/ketoconazole. Upper-GI absorption sensitive to rapid gastric emptying (`SRC-WP6-007`). |
| **Dabigatran** | `P-gp` only (ester prodrug; no CYP450) | ~`80%` | Zero prospective CAT RCTs (`SRC-CH-001` STMT-06; `WP4-AGT-007`). Extreme renal + P-gp amplification (`US FDA`: avoid with ALL P-gp inhibitors in DVT/PE if `CrCl <50 mL/min`; `EU EMA`: contraindicate strong P-gp inhibitors & `CrCl <30 mL/min`). Capsules must never be opened/crushed (`+75%` exposure). Omitted from comparative oncology mapping (`SRC-WP6-010`). |

---

## 4. Source Hierarchy, Inventory Separation, & Label Limitations

1. **Master Inventory Protection:** Existing WP2 inventory [`data/evidence_inventory.csv`](../../data/evidence_inventory.csv) (`67` records × `45` columns) was **not modified** to prevent violating WP2 QC invariants or duplicating WP1–WP5 records. All `14` newly inspected Tier 1 regulatory labels and Tier 3 DDI papers are tracked in [`docs/phase1/wp6_source_inventory.csv`](wp6_source_inventory.csv) (`SRC-WP6-001`–`014`), while existing sources (`SRC-CH-001`, `SRC-ADD-001`–`004`, `SRC-ADD-008`, `SRC-WP1-005`, `SRC-WP1-036`, `SRC-WP1-049`–`052`) are reused directly by ID. *(Note: Master CSV retains `SRC-ADD-004` ITAC 2022 as `full_text_located` per WP2; WP6 additionally retrieved and read `PMC9236567` Panel 2 & Treatment text for DDI guideline alignment.)*
2. **Functional 3-Tier Role Separation (Not Interchangeable):**
   - **Tier 1 — Regulatory Prescribing Information:** Complete US FDA innovator DailyMed SPL XMLs (`SRC-WP6-001`–`004`) and EU EMA EPAR English PDFs (`SRC-WP6-005`–`008`). **India CDSCO Limitation (`SRC-WP6-009`):** Public CDSCO SEC records confirm regulatory updates/approvals in India for all four drugs, but complete official Indian package-insert PDFs are **not** publicly downloadable on CDSCO portals (`landing_page_only`).
   - **Tier 2 — CAT Guidelines & Consensus:** `ITAC 2022` (`SRC-ADD-004`) and `Bhave et al. 2026` India Delphi (`SRC-ADD-008`) endorse DOACs only in absence of strong DDIs/malabsorption but omit granular oncology drug tables; `ASH 2021`, `ESMO 2023`, `ASCO 2023`, and `NCCN v2.2024` remain restricted/abstract-only (`WP6-Q-12`).
   - **Tier 3 — Peer-Reviewed Oncology DDI & Outcome Studies:** Full PMC XMLs retrieved & read (`SRC-WP6-010`–`014`).
3. **Strict Evidence-Interpretation Rules Enforced:**
   - Pharmacokinetic AUC/Cmax shifts in healthy volunteers != proven clinical bleeding/thrombotic failure in oncology patients.
   - Theoretical enzymatic/transporter mechanism != clinically significant interaction (e.g., `dexamethasone` `SRC-WP6-013`, `enzalutamide`/`abiraterone` `SRC-WP6-014`).
   - Label precaution/warning != universal contraindication across every indication/dose.
   - Absence of a listed drug warning or `not_covered` status != evidence of clinical safety.

---

## 5. Unknown Medication & Unresolved Interaction Handling Specification (`No Code Changes in WP6`)

Aligning directly with WP4 (`WP4-UNK-007`, `WP4-UNK-008`, WP3 Output Category 6) and WP5 (`FLD-E-001`–`FLD-E-006`, already scaffolded in [`backend/app/schemas/case.py`](../../backend/app/schemas/case.py)):

| Case Input / Evidence Condition | WP4 / WP5 Linkage | Required Future System Behaviour *(Pending WP7 Clinician Sign-Off)* |
|---|---|---|
| **1. Medication list is `known` and `confirmed_complete` (`[]` or enumerated)** | `FLD-E-002 = known`, `FLD-E-003 = confirmed_complete` | Proceed to evaluate each listed medicine individually against clinician-approved WP6/WP7 source mapping; empty list `[]` accepted as no concurrent drugs **only** when completeness is explicitly `confirmed_complete`. |
| **2. Medication list is `unknown`, `undocumented`, or `partial_or_unverified`** | `FLD-E-002 = unknown` or `FLD-E-003 != confirmed_complete` (`WP4-UNK-008`) | **Withhold DDI clearance (WP3 Category 2 Missing Information).** Never assume zero interacting medications; output exact missing reconciliation notice and block positive agent suitability approval. |
| **3. Known medication is absent from curated WP6/WP7 DDI resource** | Known drug name outside curated DDI list (`WP4-UNK-007`) | **Return WP3 Category 6 (*Unverified interaction / safety concern*).** Explicitly state the named agent is not covered by the verified interaction table (`absence of detection != safety`), recommend official prescribing-label & clinical-pharmacy verification, and log uncertainty in audit metadata. |
| **4. Medication is represented, but DDI evidence is incomplete (`partial` / `not_covered`, e.g. antiemetics or non-St. John's wort herbals)** | `coverage_status in {partial_source_coverage, not_covered}` (`DDI-021`, `DDI-032`) | Present available regulatory/mechanism scope honestly without fabricating clinical safety; require pharmacist/clinician confirmation and emit explicit partial-coverage disclaimer. |
| **5. Authoritative sources conflict (e.g., FDA vs. EMA; EHRA vs. Janusmed/SPC; CDS warning vs. cohort null result)** | `coverage_status = conflicting_evidence` (`DDI-001/002`, `004`, `008`, `013–016`) | **Return WP3 Category 5 (*Conflicting evidence*).** Surface both positions side by side with exact `source_id` citations (never pick one side silently or auto-adjust doses) and escalate to clinician review. |
| **6. Interaction cannot be assessed because organ/absorption inputs are missing (`renal`, `hepatic`, or `GI surgery/emesis` is `unknown`)** | `WP4-UNK-003`, `004`, `FLD-D-019` (`DDI-034`, `031`) | Block affected renal/hepatic-coupled DDI assessment (`rivaroxaban` moderate inhibitors, `dabigatran` CrCl `<50` rule, `edoxaban` 30 mg rule) and withhold GI-absorption assurances while preserving exact missing parameter IDs in audit metadata. |

**Hard Prohibitions:** Never treat missing medications as none; never treat an unlisted medicine as safe; never auto-calculate dose reductions; never emit DOAC safety clearance from partial DDI coverage.

---

## 6. Traceability to WP3, WP4 & WP5 (Plus Future WP5 Change Requests)

- **WP4 Questions Informed by WP6:**
  - **`WP4-Q-13` (DDI authority & `WP4-UNK-007`/`008`):** Directly mapped across `36` evidence claims, EU/US label divergences (`WP6-Q-01`–`03`), and CDS discrepancies (`WP6-Q-04`–`08`).
  - **`WP4-Q-16` & `WP4-Q-19` (Mechanical valves & Triple-positive APS):** Closed prior WP4 empty-inventory gap (`DDI-033`: verified across all 4 FDA labels `SRC-WP6-001`–`004`), transferring policy selection cleanly to WP7 clinician review (`WP6-Q-11`).
  - **`WP4-Q-17` (GI surgery & non-surgical chemotherapy emesis):** FDA food/distal-gastric rules (`DDI-028`) and intact-capsule prohibition (`DDI-030`) verified; chemotherapy vomiting threshold remains `unresolved` (`DDI-031`, `WP6-Q-10`).
  - **`WP4-Q-18` (Dabigatran):** Label P-gp + CrCl `<50 mL/min` DVT/PE exclusion and capsule restriction add regulatory evidence alongside `SRC-CH-001` STMT-06 (`WP6-Q-11`).
  - **`WP4-Q-02` (Topic 2 / AF antiplatelet overlap) & `WP4-Q-10` (Renal/Hepatic):** `DDI-024` (antiplatelets/DAPT PD risk) and `DDI-034` (renal/hepatic DDI compounding) confirm why DDI evaluation depends on organ state and Topic 2 boundaries.
- **Future WP5 Change Requests (Recorded Only — WP5 Dictionary Unmodified):**
  1. Split optional boolean/enum sub-fields or dedicated flags under Domain D/E if WP7 separates **chemotherapy-induced vomiting** from **chronic surgical malabsorption** (`FLD-D-019` currently groups surgical, malabsorption, and active emesis in one enum), and consider explicit sub-capture for **antiemetics / SSRIs-SNRIs / herbal supplements** alongside `concurrent_medications` (`FLD-E-002`).
  2. Add structured `antiplatelet_co_therapy` extraction validation when `concurrent_medications` lists aspirin/P2Y12 agents alongside Topic 2 overlap.
