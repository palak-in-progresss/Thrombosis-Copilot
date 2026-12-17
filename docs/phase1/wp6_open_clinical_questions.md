# Thrombosis Copilot — Phase 1, WP6: Open Drug-Interaction Questions for Clinician Review

**Project:** Thrombosis Copilot  
**Pathway:** ASH Topic 6 — Direct Oral Anticoagulants (DOACs) in Cancer-Associated Thrombosis (CAT)  
**Companion Deliverables:** [`wp6_interaction_scope.md`](wp6_interaction_scope.md), [`wp6_source_inventory.csv`](wp6_source_inventory.csv), [`wp6_interaction_evidence.csv`](wp6_interaction_evidence.csv), [`wp6_coverage_matrix.csv`](wp6_coverage_matrix.csv)  
**Date:** 17 December 2026  
**Status:** **`DRAFT v0.1 — ALL 12 QUESTIONS UNRESOLVED (pending clinician review)`**

> **Governance Rule:** Zero clinical interaction rules, drug exclusions, or severity grades are finalized in WP6. Every question below remains **`pending`** clinician adjudication in WP7 alongside [`wp4_open_clinical_questions.md`](wp4_open_clinical_questions.md) (`WP4-Q-01`–`WP4-Q-19`).

---

## Summary Table (`12` Open Questions)

| Question ID | Topic | Related WP4 Question | Blocking Impact on Later Implementation | Status |
|---|---|---|---|---|
| **WP6-Q-01** | Jurisdiction divergence for apixaban + strong dual CYP3A4/P-gp inhibitors (US FDA 50% reduction vs. EU EMA *"not recommended"* & naming voriconazole/posaconazole) | `WP4-Q-13` | **Yes — blocks executable apixaban DDI rules** | `pending` |
| **WP6-Q-02** | Clarithromycin conflict (US FDA/EMA PK no-adjustment vs. retrospective major-bleeding hospitalization cohort) | `WP4-Q-13` | **Yes — blocks executable strong-inhibitor exception rule** | `pending` |
| **WP6-Q-03** | Edoxaban P-gp inhibitor handling across indication/jurisdiction (US VTE 30 mg vs. US NVAF no reduction vs. EU 4-drug 30 mg list) & India availability | `WP4-Q-13` | **Yes — blocks executable edoxaban P-gp rules** | `pending` |
| **WP6-Q-04** | Oncology TKIs (`imatinib`, `crizotinib`, `vandetanib`, `sunitinib`, `ibrutinib`, `dasatinib`, `acalabrutinib`): reconciling EHRA *"contraindicated"* vs. Janusmed Grade B/C/`No DDI` & BTK/VEGFR PD bleeding | `WP4-Q-13` | **Yes — blocks oncology targeted-therapy DDI rules** | `pending` |
| **WP6-Q-05** | Disputed cytotoxic P-gp induction warnings (`doxorubicin`, `vinblastine`: EHRA *"contraindicated"* vs. SmPC/Janusmed `No DDI`) | `WP4-Q-13` | **Yes — blocks chemotherapy DDI rules** | `pending` |
| **WP6-Q-06** | Prostate cancer ARPIs (`enzalutamide`, `apalutamide`, `abiraterone`): CDS/PK bans vs. Wang et al. 2026 observational HR null results | `WP4-Q-13` | **Yes — blocks hormonal-oncology DDI rules** | `pending` |
| **WP6-Q-07** | Dexamethasone (high-dose oncology pulse/maintenance regimens vs. mixed N3C COVID cohort null result & edoxaban divergence) | `WP4-Q-13` | **Yes — blocks corticosteroid DDI gating** | `pending` |
| **WP6-Q-08** | Oncology supportive antiemetics (`aprepitant`, `fosaprepitant`, `netupitant`, `ondansetron`) & non-covered concurrent medications fallback | `WP4-Q-13` | **Yes — governs Category 6 unverified-DDI trigger** | `pending` |
| **WP6-Q-09** | Pharmacodynamic co-medications (`antiplatelets` / Topic 2 overlap, chronic `NSAIDs`, `SSRIs`/`SNRIs`) caution vs. contraindication thresholds | `WP4-Q-02`, `WP4-Q-13` | **Yes — blocks PD bleeding-flag severity logic** | `pending` |
| **WP6-Q-10** | GI surgical resection vs. active chemotherapy vomiting / inability to retain oral tablets (`rivaroxaban` food/distal-gastric exclusion vs. `apixaban`/`edoxaban` rules) | `WP4-Q-17` | **Yes — blocks GI absorption/vomiting refusal rules** | `pending` |
| **WP6-Q-11** | Herbal products beyond St. John's wort & triple-positive APS / mechanical heart valves (closing `WP4-AGT-006`/`012` against FDA labels) | `WP4-Q-13`, `WP4-Q-16`, `WP4-Q-18`, `WP4-Q-19` | **Partial/Yes — blocks APS, valve, dabigatran & herbal policy** | `pending` |
| **WP6-Q-12** | Procurement/verification of India CDSCO-approved product inserts & full-text `ASH 2021`, `ESMO 2023`, `ASCO 2023`, `NCCN`, `TacDOAC` before coding rules | `WP4-Q-13`, `WP4-Q-15` | **Yes — blocks regulatory jurisdiction parity & full appraisal** | `pending` |

---

## Detailed Question Specifications

### WP6-Q-01 — US FDA vs. EU EMA Divergence on Apixaban + Strong Dual CYP3A4 / P-gp Inhibitors
- **Why it matters:** For strong dual CYP3A4 + P-gp inhibitors (ketoconazole, itraconazole, ritonavir — and explicitly **voriconazole / posaconazole** in EMA), US FDA Eliquis allows a **50% dose reduction** for 5/10 mg BID (`avoid` at 2.5 mg BID), whereas EU EMA Eliquis states **apixaban is not recommended**. Oncology patients frequently receive voriconazole or posaconazole for invasive fungal infections.
- **Evidence reviewed:** `SRC-WP6-001` (FDA Eliquis Sec 7.1), `SRC-WP6-005` (EMA Eliquis Sec 4.5).
- **What remains uncertain:** Which jurisdiction stance Version 1 should adopt (or whether it should pause and display both FDA/EMA texts while refusing automated dosing adjustment in strong dual azole/HIV-PI combinations).
- **Blocks later implementation?** **Yes** — blocks executable apixaban DDI rules and antifungal warnings.

### WP6-Q-02 — Clarithromycin Label PK Exemption vs. Retrospective Bleeding Signal
- **Why it matters:** Both US FDA Eliquis/Xarelto labels and EU EMA summaries state clarithromycin (a strong CYP3A4 + P-gp inhibitor) requires **no dose adjustment** based on healthy-volunteer PK (`1.5–1.6x` AUC), yet a retrospective clinical cohort cited in `SRC-WP6-012` reported higher major-bleeding hospitalizations with clarithromycin vs. azithromycin.
- **Evidence reviewed:** `SRC-WP6-001`, `SRC-WP6-002`, `SRC-WP6-005`, `SRC-WP6-006`, `SRC-WP6-012` (`PMC9308105`).
- **What remains uncertain:** Whether clarithromycin triggers an explicit caution/bleeding alert or follows regulatory non-adjustment wording in active CAT.
- **Blocks later implementation?** **Yes** — blocks executable macrolide exception logic.

### WP6-Q-03 — Edoxaban P-gp Inhibitor Dosing Divergence & Renal Coupling
- **Why it matters:** EU EMA Lixiana mandates a **30 mg once-daily dose reduction** for ciclosporin, dronedarone, erythromycin, and ketoconazole (but keeps 60 mg for quinidine/verapamil/amiodarone/clarithromycin). US FDA Savaysa forbids dose reduction in NVAF (Sec 7.3) yet reduces to 30 mg once daily for certain P-gp inhibitors in DVT/PE (Sec 2.2) alongside CrCl 15–50 mL/min and weight <= 60 kg.
- **Evidence reviewed:** `SRC-WP6-003` (FDA Savaysa Sec 2.2, 7.3, 12.3), `SRC-WP6-007` (EMA Lixiana Sec 4.5), `SRC-WP6-012`.
- **What remains uncertain:** Exact list of *"certain P-gp inhibitor medications"* enforced for VTE in Version 1, combined renal/weight interaction thresholds, and whether Indian edoxaban product inserts align with EU Lixiana or US Savaysa.
- **Blocks later implementation?** **Yes** — blocks executable edoxaban P-gp and dose-reduction awareness rules.

### WP6-Q-04 — Oncology Tyrosine Kinase Inhibitors (TKIs): Conflicting CDS Bans vs. Scarcity of Outcome Trials
- **Why it matters:** In `SRC-WP6-011` (`257` oncology/supportive drugs), TKIs were the cancer class most associated with DOAC PK DDIs (`OR 4.63–6.60`), plus BTK/VEGFR TKIs (`ibrutinib`, `acalabrutinib`, `dasatinib`, `sunitinib`) introduce independent antiplatelet/bleeding toxicity. Yet in `SRC-WP6-010`, EHRA marks `imatinib`, `crizotinib`, `vandetanib`, and `sunitinib` *"contraindicated/not advisable"* while Janusmed grades them Caution Grade B/C or `No DDI`.
- **Evidence reviewed:** `SRC-WP6-010` (`PMC12299613`), `SRC-WP6-011` (`PMC7466894`), `SRC-WP1-005` (`TacDOAC` abstract only).
- **What remains uncertain:** Whether conflicts across EHRA/Janusmed/SPCs trigger an explicit **Category 5/6 conflict & specialist clinical-pharmacy flag** rather than a hard categorical drug ban, and which TKIs require LMWH consideration.
- **Blocks later implementation?** **Yes** — blocks oncology TKI DDI lookup table encoding.

### WP6-Q-05 — Disputed Cytotoxic P-gp Induction Warnings (`Doxorubicin`, `Vinblastine`)
- **Why it matters:** Doxorubicin and vinblastine are backbone chemotherapies in lymphoma, sarcoma, breast, and bladder oncology. EHRA/AHA classify doxorubicin and vinblastine as strong P-gp inducers (*"contraindicated/not advisable"* with FXa inhibitors), whereas SPCs and Swedish Janusmed report **`No DDI`**.
- **Evidence reviewed:** `SRC-WP6-010` (`PMC12299613` Table 2), `SRC-WP6-011` (`PMC7466894`).
- **What remains uncertain:** Clinician policy on whether to surface the EHRA-vs-SPC discrepancy transparently or follow oncology society guidance (`ASH`/`ASCO`/`ESMO`/`ITAC` full texts pending).
- **Blocks later implementation?** **Yes** — blocks cytotoxic regimen DDI rules.

### WP6-Q-06 — Prostate Cancer Androgen-Receptor Pathway Inhibitors (`Enzalutamide`, `Apalutamide`, `Abiraterone`)
- **Why it matters:** Enzalutamide and apalutamide are strong CYP3A4/P-gp inducers in CDS/EHRA references (*"contraindicated/not advisable"* for enzalutamide), and abiraterone is marked *"contraindicated"* by EHRA yet `No DDI` by Janusmed. However, Wang et al. (2026, `n = 2,997`) found no significant excess thrombosis (`pooled HR 0.83, 95% CI 0.36–1.93`) or bleeding (`pooled HR 1.16, 95% CI 0.10–13.99`) with DOACs vs. non-DOACs, though wide confidence intervals preclude proving equivalence.
- **Evidence reviewed:** `SRC-WP6-010`, `SRC-WP6-014` (`PMC12968589`), `SRC-WP6-012`.
- **What remains uncertain:** How Version 1 reconciles PK induction warnings with imprecise observational cohort reassurance in prostate cancer CAT.
- **Blocks later implementation?** **Yes** — blocks ARPI hormone-therapy DDI rules.

### WP6-Q-07 — Dexamethasone in High-Dose Oncology Regimens
- **Why it matters:** Dexamethasone is ubiquitous in myeloma, brain-tumour oedema, and emesis prophylaxis. `SRC-WP6-013` found no excess VTE with apixaban/rivaroxaban + dexamethasone (`aOR 1.2, 95% CI 0.3–4.2`) in an N3C hospital/COVID cohort, and `SRC-WP6-010` found consistent `No DDI` for edoxaban, yet N3C authors caution higher-dose/prolonged schedules remain unexcluded.
- **Evidence reviewed:** `SRC-WP6-013` (`PMC9806069`), `SRC-WP6-010` (`PMC12299613` §2.1).
- **What remains uncertain:** Whether pulse high-dose oncology dexamethasone triggers a conditional uncertainty caution for apixaban/rivaroxaban or passes without DDI restriction.
- **Blocks later implementation?** **Yes** — blocks corticosteroid rule handling in oncology supportive regimens.

### WP6-Q-08 — Oncology Supportive Antiemetics (`Aprepitant`, `Fosaprepitant`, `Netupitant`, `Ondansetron`) & Unlisted Drug Fallback
- **Why it matters:** NK1 receptor antagonists and 5-HT3 antagonists are co-prescribed routinely with emetogenic chemotherapy, yet reviewed sources documented aprepitant-warfarin CYP2C9 interactions while leaving clinical DOAC-antiemetic DDI evidence unverified (`not_covered`). Similarly, any medication omitted from the curated WP6 list must never return *"no interaction."*
- **Evidence reviewed:** `SRC-WP6-011`, `SRC-WP6-012`, `WP4-UNK-007`, `WP4-UNK-008`.
- **What remains uncertain:** Specific clinical-pharmacy reference source (e.g., Liverpool Cancer Drug Interactions / full `SRC-WP6-011` appendix appraisal in WP7) for NK1/5-HT3 agents and exact **Category 6** escalation phrasing.
- **Blocks later implementation?** **Yes** — governs supportive-care rules and unlisted-drug fallback behaviour.

### WP6-Q-09 — Pharmacodynamic Co-Medications (`Antiplatelets`, `NSAIDs`, `SSRIs`/`SNRIs`)
- **Why it matters:** Regulatory labels establish robust pharmacodynamic bleeding risks for antiplatelets/DAPT (Topic 2 / CAD/AF overlaps), chronic NSAIDs, and SSRIs/SNRIs, separate from CYP3A4/P-gp metabolism.
- **Evidence reviewed:** `SRC-WP6-001`–`008`, `SRC-WP6-012`, `SRC-ADD-004`.
- **What remains uncertain:** Whether SSRIs/SNRIs or intermittent NSAIDs trigger informational bleeding cautions while chronic DAPT/antiplatelets trigger specialist Topic 2 deferral (`WP4-Q-02`).
- **Blocks later implementation?** **Yes** — blocks PD bleeding-flag disposition tiers.

### WP6-Q-10 — GI Surgery, Malabsorption & Chemotherapy-Induced Vomiting
- **Why it matters:** FDA labels mandate food for `15/20 mg` rivaroxaban and warn against post-gastric delivery (`-29%` to `-56%` exposure), and prohibit opening dabigatran capsules (`+75%` bioavailability jump). Meanwhile, no RCT defines when acute chemotherapy-induced vomiting or non-surgical mucositis/diarrhoea invalidates oral apixaban or edoxaban (`DDI-031` unresolved).
- **Evidence reviewed:** `SRC-WP6-002`, `SRC-WP6-003`, `SRC-WP6-004`, `SRC-WP6-007`, `SRC-CH-001` (Tables 3–4), `SRC-ADD-004` (`ITAC 2022`), `SRC-WP1-049`–`052`.
- **What remains uncertain:** Clinical operational threshold for *"inability to retain oral medication"* routing from oral DOACs to parenteral LMWH (`WP4-Q-17`).
- **Blocks later implementation?** **Yes** — blocks GI absorption and emesis refusal/caution logic.

### WP6-Q-11 — Dabigatran, Triple-Positive APS, Mechanical Valves & Non-Standardized Herbals
- **Why it matters:** Official FDA labels now supply authoritative warnings against all four DOACs in **triple-positive APS** and prosthetic/mechanical valves (contrasting Pradaxa's explicit contraindication vs. factor Xa *"use not recommended"*), closing the WP4 empty-inventory gap (`WP4-AGT-006`, `WP4-AGT-012`). St. John's wort is labeled as an inducer to avoid, whereas non-St. John's wort oncology herbs/supplements lack clinical DOAC evidence (`SRC-WP6-012`).
- **Evidence reviewed:** `SRC-WP6-001`–`004`, `SRC-WP6-008`, `SRC-WP6-012`, `SRC-CH-001` (STMT-06).
- **What remains uncertain:** Confirmation of dabigatran hard non-recommendation in CAT (`WP4-Q-18`), whether triple-positive APS and mechanical valves remain agent-specific warnings or exit CAT assessment (`WP4-Q-16`, `WP4-Q-19`), and unlisted-herbal caution wording.
- **Blocks later implementation?** **Yes / Partial** — blocks APS/valve/dabigatran dispositions and herbal disclaimer policy.

### WP6-Q-12 — India CDSCO Product Inserts & Paywalled Guideline Full-Text Procurement
- **Why it matters:** Complete CDSCO-approved Indian product inserts are not downloadable from the public CDSCO portal (`SRC-WP6-009`), and complete full texts of `ASH 2021` (`SRC-ADD-001`), `ASCO 2023` (`SRC-ADD-002`), `ESMO 2023` (`SRC-ADD-003`), `NCCN v2.2024` (`SRC-WP1-036`), and `TacDOAC` (`SRC-WP1-005`) remain restricted/abstract-only in the workspace inventory.
- **Evidence reviewed:** `SRC-WP6-009`, `data/evidence_inventory.csv`.
- **What remains uncertain:** Whether India-specific label wording diverges from EU EMA / US FDA for apixaban, rivaroxaban, edoxaban, or dabigatran, and exact GRADE DDI caveats inside institutional paywalled guidelines.
- **Blocks later implementation?** **Yes** — blocks India-specific regulatory parity claims and full clinical guideline appraisal prior to WP7 clinician sign-off.
