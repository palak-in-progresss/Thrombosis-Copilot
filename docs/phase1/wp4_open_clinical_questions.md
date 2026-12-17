# Thrombosis Copilot — Phase 1, WP4: Open Clinical Questions Requiring Clinician Resolution

**Project:** Thrombosis Copilot  
**Pathway:** ASH Topic 6 — Direct Oral Anticoagulants (DOACs) in Cancer-Associated Thrombosis  
**Companion Document:** [`docs/phase1/wp4_population_exclusion_matrix.md`](wp4_population_exclusion_matrix.md) (`DRAFT v0.1`)  
**Status:** **DRAFT v0.2 — ALL 19 QUESTIONS UNRESOLVED (`pending` clinician review)**  
**Date:** 17 December 2026  

> **Governance Rule:** No question below is marked resolved merely because a clinical practice guideline, RCT, consensus statement, or review appears in [`data/evidence_inventory.csv`](../../data/evidence_inventory.csv) (`67` records × `45` columns; `2/67` complete main-article full texts reviewed; `0/67` clinically appraised or clinician-approved). All decisions remain **`pending`** qualified clinician adjudication (WP7) after full-text extraction and official prescribing-label inventorying (WP6).

---

## Summary Table

| Question ID | Clinical Topic | WP3 Ref | Blocking Impact | Clinician Review Status |
|---|---|---|---|---|
| **WP4-Q-01** | Operational definitions of *"active cancer"*, remission cutoff, *"acute"* VTE window, and `<18` adult boundary | — | Blocks pathway specification | `pending` |
| **WP4-Q-02** | Mixed primary prophylaxis / acute-VTE queries (`Topic 5`), arterial + new VTE overlaps (`Topic 2` / `TacDOAC`), and `Topic 4` haematologic malignancy boundary | — | Blocks pathway specification | `pending` |
| **WP4-Q-03** | Inclusion vs. deferral of extended anticoagulation (`>6` months; `API-CAT`/`EVE`) in Version 1 | `UQ-1` | Blocks pathway specification | `pending` |
| **WP4-Q-04** | Scope of incidental VTE (proximal DVT/PE vs. isolated subsegmental PE vs. splanchnic/unusual-site VTE) | `UQ-2` | Blocks pathway specification | `pending` |
| **WP4-Q-05** | Inclusion vs. deferral of catheter-related thrombosis (`CVC`/`PICC`/port upper-extremity DVT) | `UQ-3` | Blocks pathway specification | `pending` |
| **WP4-Q-06** | Routing and escalation criteria for breakthrough / progressive VTE occurring while on therapeutic anticoagulation | — | Blocks pathway specification | `pending` |
| **WP4-Q-07** | Active bleeding triggers vs. recent/resolved bleeding history windows and Category 2 `unknown`-bleeding gate confirmation | `UQ-4`, `UQ-5` | Blocks pathway specification & safety gates | `pending` |
| **WP4-Q-08** | Intracranial haemorrhage (`ICH`) emergency/deferral criteria vs. primary/metastatic brain tumour handling | `UQ-4`, `UQ-5` | Blocks agent-specific assessment | `pending` |
| **WP4-Q-09** | Thrombocytopenia platelet cut-offs, nadir handling, mandatory baseline gating, and Topic 4 (haematologic malignancy) overlap | `UQ-5`, `UQ-7` | Blocks pathway & agent-specific assessment | `pending` |
| **WP4-Q-10** | Renal metric (`Cockcroft–Gault CrCl` vs. `eGFR`), renal/hepatic (`Child–Pugh`) agent cut-offs, and `unknown` organ-function withhold scope | `UQ-6` | Blocks agent-specific assessment | `pending` |
| **WP4-Q-11** | Pregnancy four-state boundaries and lactation scope (`WP4-AGT-005`, `WP4-UNK-005`) | `UQ-4` | Blocks pathway & agent-specific assessment | `pending` |
| **WP4-Q-12** | Intact vs. resected luminal GI and GU malignancy agent cautions (`WP4-AGT-008`, `WP4-AGT-009`) | `UQ-4`, `UQ-10` | Blocks agent-specific assessment | `pending` |
| **WP4-Q-13** | Curated oncology P-gp / CYP3A4 DDI authority (WP6), `unknown` medication-list withholding (`WP4-UNK-008`), and unverified-DDI fallback (`WP4-UNK-007`) | `UQ-8` | Blocks later implementation decision (WP6) & agent assessment | `pending` |
| **WP4-Q-14** | Body-weight extremes / obesity boundaries (`BMI`/kg) for agent selection or weight-based calculations | `UQ-8` | Blocks agent-specific assessment | `pending` |
| **WP4-Q-15** | Authoritative guideline hierarchy, post-2024 trial integration (`API-CAT`/`EVE`), and weight of `Bhave 2026` India Delphi consensus | `UQ-9` | Blocks pathway specification & evidence retrieval ranking | `pending` |
| **WP4-Q-16** | Concomitant mechanical heart valve agent-specific vs. whole-case disposition (`WP4-AGT-006`) | `UQ-4` | Blocks pathway & agent-specific assessment | `pending` |
| **WP4-Q-17** | Prior GI/bariatric surgery absorption rules and non-surgical chemotherapy emesis/malabsorption gap (`WP4-AGT-011`) | `UQ-8` | Blocks agent-specific assessment | `pending` |
| **WP4-Q-18** | Unsupported DOAC class member (`dabigatran`) exclusion scope (`WP4-AGT-007`) | `UQ-10` | Blocks agent-specific assessment | `pending` |
| **WP4-Q-19** | Triple-positive antiphospholipid syndrome (`APS`) handling pending WP6 drug labels (`WP4-AGT-012`) | `UQ-4` | Blocks agent-specific assessment | `pending` |

---

## Detailed Question Specifications

### WP4-Q-01 — Operational Definitions of Active Cancer, Remission Cutoff, Acute VTE Window, and Adult Age Boundary
- **Clinical topic:** Core target population boundary (`WP4-POP-001`, `WP4-EXC-001`, `WP4-EXC-002`).
- **Exact decision requiring resolution:** (a) Define exact criteria for *"active cancer"* (e.g., diagnosis/treatment within 6 months vs. recurrent/metastatic vs. non-melanoma skin exclusions); (b) define remission cutoff separating non-active cancer; (c) define time window of *"acute"* VTE initiation; and (d) confirm strict `<18` age cutoff vs. adolescent oncology exceptions.
- **Why the decision matters to the pathway:** Determines Stage 1 Scope Validation entry/refusal boundaries and prevents misclassifying cured malignancy or non-acute chronic thromboembolism as acute CAT.
- **Relevant WP3 unresolved question ID:** None (expanded from WP3 Section B row 1, row 5, and row 6 unresolved questions).
- **Relevant inventory source IDs:** `SRC-CH-001`, `SRC-WP1-022`, `024`–`027`, `SRC-ADD-001`–`004`, `006`, `008`, `009`; [`docs/scope_decision.md`](../scope_decision.md) §1, §4.
- **What evidence is currently available:** `SRC-CH-001` (`full_text_reviewed` PMC HTML narrative review) and `SRC-ADD-008` (`full_text_reviewed` main HTML) provide clinical framing; `SRC-ADD-001`/`003`/`SRC-WP1-027` (`restricted`), `SRC-ADD-004` (`full_text_located`), and pivotal RCTs/guidelines (`abstract_only`) contain varied trial definitions (e.g., `SRC-ADD-009` vs. `SRC-WP1-022` noted in WP3 Section B).
- **What evidence is missing:** Complete trial eligibility/exclusion sections and guideline definitions from full texts of `ASH 2021`, `ASCO 2023`, `ESMO 2023`, `ITAC 2022`, `Caravaggio`, `Hokusai VTE Cancer`, `SELECT-D`, `ADAM-VTE`, and `CANVAS`.
- **Blocking impact:** `blocks pathway specification`.
- **Clinician review status:** `pending`.

---

### WP4-Q-02 — Mixed Prophylaxis Queries (`Topic 5`), Dual Arterial / AF Overlaps (`Topic 2`, `TacDOAC`), and `Topic 4` Boundary
- **Clinical topic:** Mixed scope requests, competing antithrombotic indications, and deferred Topic overlaps (`WP4-EXC-003`, `WP4-EXC-004`, `WP4-POP-006`, `WP4-EXC-006`).
- **Exact decision requiring resolution:** Confirm how the system handles synthetic inputs combining an acute CAT query with (a) primary prophylaxis / Khorana questions (`Topic 5`), (b) concurrent atrial fibrillation (`SRC-WP1-005` `TacDOAC`) or arterial disease + new VTE (`Topic 2`, `WP4-POP-006`), and (c) standalone deferred haematologic-malignancy requests vs. acute VTE in active haematologic malignancy (`Topic 4`, `WP4-EXC-006`).
- **Why the decision matters to the pathway:** Prevents silent scope creep into deferred Topics 2 and 5 while ensuring patients with acute CAT plus a competing indication are not mishandled by unvalidated AF scores (`HAS-BLED`, `CHA2DS2-VASc`) or prophylaxis scores (`Khorana`).
- **Relevant WP3 unresolved question ID:** None (expanded from WP3 Section B rows 3 and 7).
- **Relevant inventory source IDs:** `SRC-CH-001`, `SRC-WP1-005`, `006`, `044`–`047`, `SRC-ADD-008` (Section B); [`docs/scope_decision.md`](../scope_decision.md) §5–6.
- **What evidence is currently available:** Phase 0 scope lock explicitly defers Topic 2 (`arterial disease + new VTE`) and Topic 5 (`prophylaxis`); `SRC-CH-001` (`full_text_reviewed`) separates Khorana prophylaxis from acute VTE treatment; `SRC-WP1-005` (`abstract_only`) mentions mixed VTE+AF DOAC exposure alongside targeted anticancer therapies.
- **What evidence is missing:** Full text of `SRC-WP1-005` (`TacDOAC`) and clinical consensus on dual-indication deferral vs. partial framing.
- **Blocking impact:** `blocks pathway specification`.
- **Clinician review status:** `pending`.

---

### WP4-Q-03 — Inclusion vs. Deferral of Extended Anticoagulation (`>6` Months) in Version 1
- **Clinical topic:** Acute vs. extended treatment phase scope (`WP4-POP-002`).
- **Exact decision requiring resolution:** Decide whether Version 1 limits scope strictly to initial/ongoing acute CAT (`0–6` months) or adds a distinct conditional branch for extended secondary prevention (`>6` months), and how `EVE` vs. `API-CAT` reduced-dose apixaban data should be framed.
- **Why the decision matters to the pathway:** Directly governs entry gating, retrieval filters (`acute_CAT_treatment` vs. `extended_CAT_treatment`), and prevents erroneously applying reduced-dose extended-phase regimens to newly diagnosed acute VTE.
- **Relevant WP3 unresolved question ID:** `UQ-1`.
- **Relevant inventory source IDs:** `SRC-CH-001`, `SRC-WP1-039`, `040`, `041`, `042` (`EVE`), `043` (`API-CAT`), `SRC-ADD-001`, `008` (Sections D/E), `009`–`012`.
- **What evidence is currently available:** `SRC-CH-001` (`full_text_reviewed`) summarizes `EVE` (`n=360`) and `API-CAT` (`n=1766`) and notes guidelines recommend >=6 months followed by indefinite therapy in active cancer; `SRC-ADD-008` main HTML (`full_text_reviewed`) gives non-GRADE Indian Delphi views (`D3` failed consensus); `SRC-WP1-039`, `040`, `SRC-ADD-010`, `012` are `full_text_located` (unread); `EVE`, `API-CAT`, `Hokusai` post-hoc (`SRC-WP1-041`), and `SRC-ADD-009` are `abstract_only`; `SRC-ADD-011` is `metadata_only`.
- **What evidence is missing:** Complete primary trial papers and protocol inclusion/exclusion details for `API-CAT` (`SRC-WP1-043`) and `EVE` (`SRC-WP1-042`), full guideline texts (`ASH 2021`, `ASCO 2023`, `ITAC 2022`, `ESMO 2023`), and clinical adjudication of `SRC-WP1-041`'s methodological classification (`acute_CAT_treatment` late sensitivity vs. `extended_CAT_treatment`).
- **Blocking impact:** `blocks pathway specification`.
- **Clinician review status:** `pending`.

---

### WP4-Q-04 — Scope of Incidental VTE, Isolated Subsegmental PE, and Splanchnic/Unusual-Site VTE
- **Clinical topic:** Thrombus presentation mode and anatomical site eligibility (`WP4-POP-003`).
- **Exact decision requiring resolution:** Determine whether Version 1 includes incidental proximal DVT/PE as in-scope, and whether isolated subsegmental PE (`SSPE`) or splanchnic/unusual-site VTE triggers pathway exclusion, agent caution, or specialist escalation.
- **Why the decision matters to the pathway:** Governs Section B scope gates and prevents silently extrapolating symptomatic lower-limb DVT / lobar-segmental PE trial results to anatomies with uncertain evidence.
- **Relevant WP3 unresolved question ID:** `UQ-2`.
- **Relevant inventory source IDs:** `SRC-WP1-022`, `025`, `026`, `043`, `SRC-WP1-036`, `SRC-ADD-001`–`004`, `007`.
- **What evidence is currently available:** Abstract-level summaries and WP1 chapter table metadata indicating varied inclusion of incidental VTE across `Caravaggio`, `Hokusai VTE Cancer`, `SELECT-D`, and `API-CAT`; `SRC-ADD-004` (`ITAC 2022`) is `full_text_located` (unread), `ASH 2021`/`ESMO 2023` are `restricted`, remaining guidelines are `abstract_only`.
- **What evidence is missing:** Exact full-text guideline recommendations and trial protocol subgroup specifications for incidental VTE, isolated subsegmental PE, and splanchnic thrombosis.
- **Blocking impact:** `blocks pathway specification`.
- **Clinician review status:** `pending`.

---

### WP4-Q-05 — Inclusion vs. Deferral of Catheter-Related Thrombosis (`CVC`/`PICC`/Port)
- **Clinical topic:** Central venous access-associated upper-extremity DVT (`WP4-POP-004`).
- **Exact decision requiring resolution:** Decide whether upper-extremity catheter-related thrombosis is excluded/deferred from Version 1 or supported under an explicit guideline-backed branch (including line-removal/retention context).
- **Why the decision matters to the pathway:** Venous access devices are ubiquitous in active oncology, yet `SRC-CH-001` provides no CVC-specific DOAC guidance and pivotal RCTs mainly studied lower-limb DVT/PE.
- **Relevant WP3 unresolved question ID:** `UQ-3`.
- **Relevant inventory source IDs:** `SRC-CH-001` (§8 gap), `SRC-ADD-001`–`004`, `SRC-WP1-036`.
- **What evidence is currently available:** Chapter gap confirmed by WP1 full-text reading (`SRC-CH-001`); guideline coverage cannot be verified from `restricted`/`abstract_only`/`full_text_located` (unread) records.
- **What evidence is missing:** Full text of `ASH 2021`, `ASCO 2023`, `ESMO 2023`, `ITAC 2022`, and `NCCN v2.2024` (or `v1.2026`), plus any CVC-specific CAT trial literature.
- **Blocking impact:** `blocks pathway specification`.
- **Clinician review status:** `pending`.

---

### WP4-Q-06 — Breakthrough / Recurrent VTE While on Therapeutic Anticoagulation
- **Clinical topic:** Recurrent or progressive VTE despite active anticoagulation (`WP4-POP-005`).
- **Exact decision requiring resolution:** Define exact routing and urgency criteria distinguishing acute clinical decompensation, progression, and possible non-adherence/malabsorption during therapeutic anticoagulation (`vs.` naive first-line initiation).
- **Why the decision matters to the pathway:** First-line naive initiation rules must never be run on a patient who has already thrombosed while receiving therapeutic LMWH or DOAC therapy, without prejudging every breakthrough event as identical urgency.
- **Relevant WP3 unresolved question ID:** None (expanded from WP3 Section C row 3).
- **Relevant inventory source IDs:** [`docs/phase1/wp3_clinical_workflow.md`](wp3_clinical_workflow.md) C.3; `SRC-CH-001` (Tables 3–4 absorption context); `SRC-WP1-051`; Candidate guidelines: `SRC-ADD-001`–`004`, `007` *(specific content not verified for this factor)*.
- **What evidence is currently available:** `SRC-CH-001` (`full_text_reviewed`) discusses oral absorption factors relevant to failure; `SRC-WP1-051`, `SRC-ADD-002`, `007` are `abstract_only`; `SRC-ADD-001` (`restricted`), `SRC-ADD-003` (`restricted; ABS:False`), and `SRC-ADD-004` (`full_text_located`, unread) are candidate guidelines. *(Post-cessation `SRC-WP1-039` and extended-phase `SRC-ADD-011` do not establish management of breakthrough VTE on active therapy.)*
- **What evidence is missing:** Complete guideline sections on breakthrough VTE recurrence management and malabsorption/adherence failure workup.
- **Blocking impact:** `blocks pathway specification`.
- **Clinician review status:** `pending`.

---

### WP4-Q-07 — Active Bleeding Criteria, Bleeding History Recency, and `unknown`-Bleeding Withhold Gate
- **Clinical topic:** Active bleeding, undocumented bleeding status, and resolved prior bleeding (`WP4-URG-001`, `WP4-UNK-001`, `WP4-CTX-001`).
- **Exact decision requiring resolution:** (a) Define what constitutes active/suspected bleeding triggering urgent human assessment (`Category 4`); (b) define recent/prior non-active bleeding timeframes and severity distinctions triggering caution vs. deferral; and (c) confirm universal baseline gating for `unknown` / undocumented bleeding status in `Category 2` (never imputed absent or auto-escalated as an emergency).
- **Why the decision matters to the pathway:** Establishes the safety boundary between urgent clinical escalation (`WP4-URG-001`), missing-data withholding (`WP4-UNK-001`), and historical context (`WP4-CTX-001`) without inventing arbitrary day windows.
- **Relevant WP3 unresolved question ID:** `UQ-4`, `UQ-5`.
- **Relevant inventory source IDs:** `SRC-WP1-022`, `025`, `026`, `031`, `032`, `SRC-ADD-001`–`004`, `008` (Section F), `009`.
- **What evidence is currently available:** `SRC-CH-001` (`full_text_reviewed`) discusses mucosal bleeding sites without specifying bleeding-recency exclusion windows; `SRC-ADD-008` main HTML (`full_text_reviewed`) provides non-GRADE Delphi Section F opinions; RCTs/guidelines remain largely `abstract_only`/`restricted`/`full_text_located` (unread).
- **What evidence is missing:** Full trial protocol exclusion tables (defining recent major bleeding windows) and primary full-text guideline contraindications.
- **Blocking impact:** `blocks pathway specification` and `blocks agent-specific assessment`.
- **Clinician review status:** `pending`.

---

### WP4-Q-08 — Intracranial Haemorrhage (`ICH`) vs. Primary/Metastatic Brain Tumours
- **Clinical topic:** CNS malignancy and intracranial bleeding (`WP4-URG-002`, `WP4-AGT-001`).
- **Exact decision requiring resolution:** Define (a) acute vs. prior ICH emergency/exclusion boundaries, and (b) whether primary brain tumours or brain metastases without active ICH trigger a Version 1 hard exclusion, an apixaban-specific restriction (`Caravaggio`/`API-CAT` exclusion), or a structured specialist caution referencing observational data.
- **Why the decision matters to the pathway:** Pivotal trial eligibility differed markedly from real-world oncology practice; unreviewed trial exclusions cannot safely be extrapolated without clinician policy.
- **Relevant WP3 unresolved question ID:** `UQ-4`, `UQ-5`.
- **Relevant inventory source IDs:** `SRC-CH-001` (§8), `SRC-WP1-022`, `037`, `043` (`SRC-ADD-009`), `SRC-ADD-001`–`004`, `008` (Section G).
- **What evidence is currently available:** `SRC-CH-001` flags metastatic intracranial tumours as a selection factor without giving rules; `SRC-WP1-022` & `SRC-ADD-009` abstracts note exclusions for primary brain tumours/intracerebral metastases; `SRC-WP1-037` (`abstract_only`) reports retrospective ICH data in brain tumours; `SRC-ADD-008` main HTML gives non-GRADE Delphi discussion.
- **What evidence is missing:** Full guideline recommendations (`ASH 2021`, `ASCO 2023`, `ESMO 2023`, `ITAC 2022`), full text of `SRC-WP1-037` (`Carney 2019`), and histologic risk stratification (`e.g., high-haemorrhage metastases`).
- **Blocking impact:** `blocks agent-specific assessment`.
- **Clinician review status:** `pending`.

---

### WP4-Q-09 — Thrombocytopenia Cut-Offs, Nadir Handling, and Topic 4 (Haematologic Malignancy) Boundary
- **Clinical topic:** Platelets, chemotherapy nadir, and haematologic malignancy acute VTE (`WP4-AGT-002`, `WP4-UNK-002`, `WP4-CTX-002`).
- **Exact decision requiring resolution:** Specify (a) whether Version 1 includes haematologic malignancies with acute VTE or defers them entirely to Topic 4; (b) mandatory platelet gating when `unknown`; and (c) clinician-approved platelet cut-offs separating agent suitability, dose adjustment/LMWH alternatives, withholding, and urgent specialist escalation.
- **Why the decision matters to the pathway:** `SRC-CH-001` completely omits platelet thresholds, while oncology chemotherapy nadirs make thrombocytopenia one of the highest-risk safety boundaries in CAT.
- **Relevant WP3 unresolved question ID:** `UQ-5`, `UQ-7`.
- **Relevant inventory source IDs:** `SRC-CH-001` (§8 gap), `SRC-ADD-001`–`004`, `008` (Section G), `009`, `SRC-WP1-036`; [`docs/scope_decision.md`](../scope_decision.md) §4, §6.
- **What evidence is currently available:** `SRC-CH-001` (`full_text_reviewed`) confirms gap (only mentions normal vignette platelet `185,000/L`); `SRC-ADD-009` (`abstract_only`) reports anaemia/thrombocytopenia bleeding predictor signal in extended apixaban; `SRC-ADD-008` (`full_text_reviewed` main HTML) offers non-GRADE Delphi consensus only.
- **What evidence is missing:** Full texts of `ASH 2021`, `ASCO 2023`, `ITAC 2022`, `ESMO 2023`, `NCCN`, and official drug labels (WP6) detailing thrombocytopenia management.
- **Blocking impact:** `blocks pathway specification` and `blocks agent-specific assessment`.
- **Clinician review status:** `pending`.

---

### WP4-Q-10 — Renal Metric (`CrCl` vs. `eGFR`), Renal/Hepatic Thresholds, and `unknown` Organ-Function Withholding
- **Clinical topic:** Renal and hepatic impairment assessment (`WP4-AGT-003`, `WP4-UNK-003`, `WP4-AGT-004`, `WP4-UNK-004`).
- **Exact decision requiring resolution:** (a) Establish whether `Cockcroft–Gault CrCl` is mandatory over lab `eGFR`; (b) lock per-agent renal and hepatic (`Child–Pugh`/transaminase) boundary rules from WP6 official labels; and (c) confirm whether `unknown` renal or hepatic function blocks only renally/hepatically dependent agent assessments or triggers pathway-wide withholding (`Category 2`).
- **Why the decision matters to the pathway:** DOACs differ widely in renal clearance (`27%–80%`), `SRC-CH-001` omits all CrCl and hepatic cut-offs, and `WP5` unit/formula validation depends directly on the chosen metric.
- **Relevant WP3 unresolved question ID:** `UQ-6`.
- **Relevant inventory source IDs:** `SRC-CH-001` (Table 2, §8 gap), `SRC-ADD-001`–`004`, `008` (Section G); **WP6 Official Drug Labels (not yet inventoried)**.
- **What evidence is currently available:** `SRC-CH-001` (`full_text_reviewed`) provides only renal clearance percentages; `SRC-ADD-008` (`full_text_reviewed` main HTML) discusses `eGFR <50 mL/min` and Child–Pugh classes via non-GRADE expert opinion.
- **What evidence is missing:** Official FDA/EMA/CDSCO drug labels for all candidate DOACs and LMWHs (deferred to WP6) and full guideline sections (`ASH`/`ITAC`/`ASCO`/`ESMO`/`NCCN`).
- **Blocking impact:** `blocks agent-specific assessment` (and blocks WP5 renal-unit schema).
- **Clinician review status:** `pending`.

---

### WP4-Q-11 — Pregnancy Four-State Policy and Lactation Scope
- **Clinical topic:** Pregnancy states and lactation in acute CAT (`WP4-AGT-005`, `WP4-UNK-005`).
- **Exact decision requiring resolution:** (a) Confirm whether `known pregnant` exits Version 1 whole-pathway scope or applies an agent-specific DOAC exclusion with obstetric-haematology referral (and clarify lactation scope); and (b) verify documentation rules for `unknown` vs. `explicitly documented not_applicable` pregnancy status without demographic inference.
- **Why the decision matters to the pathway:** Prevents clinically unsafe demographic assumptions about pregnancy and avoids classifying pregnancy automatically as an urgent haemorrhage-style emergency without clinician-approved criteria.
- **Relevant WP3 unresolved question ID:** `UQ-4`.
- **Relevant inventory source IDs:** [`docs/scope_decision.md`](../scope_decision.md) §4; [`docs/phase1/wp3_clinical_workflow.md`](wp3_clinical_workflow.md) B, C.8, D.1, H (`UQ-4`); `SRC-CH-001` (§8 gap); Candidate guidelines: `SRC-ADD-001`–`004` *(specific content not verified for this factor)*; **WP6 Official Drug Labels (not yet inventoried)**.
- **What evidence is currently available:** Pregnancy/lactation guidance is omitted from `SRC-CH-001` (`full_text_reviewed`); candidate guidelines (`SRC-ADD-001` `restricted`, `SRC-ADD-002` `abstract_only`, `SRC-ADD-003` `restricted; ABS:False`, `SRC-ADD-004` `full_text_located` unread) and WP6 official drug labels have not been retrieved/reviewed.
- **What evidence is missing:** Official drug labels for DOAC pregnancy/lactation contraindications (WP6) and full CAT guideline sections on obstetric VTE.
- **Blocking impact:** `blocks pathway specification` and `blocks agent-specific assessment`.
- **Clinician review status:** `pending`.

---

### WP4-Q-12 — Intact vs. Resected Luminal GI and GU Malignancy Agent Cautions
- **Clinical topic:** Luminal GI and GU tumour mucosal bleeding differentials (`WP4-AGT-008`, `WP4-AGT-009`).
- **Exact decision requiring resolution:** Specify how unresected/intact luminal GI (esophageal/gastric vs. colorectal) and GU tumours affect apixaban vs. edoxaban/rivaroxaban vs. LMWH notices without collapsing all GI or GU malignancies into automatic whole-pathway or blanket drug exclusions.
- **Why the decision matters to the pathway:** Core clinical trade-off of ASH Topic 6 where preliminary abstract-level trial comparisons diverge across agents and resection states.
- **Relevant WP3 unresolved question ID:** `UQ-4`, `UQ-10`.
- **Relevant inventory source IDs:** `SRC-CH-001` (Theme 2, STMT-04), `SRC-WP1-022`, `025`, `026`, `031`, `032`, `033` *(non-CAT background)*, `SRC-ADD-008`; Candidate guidelines: `SRC-ADD-001`–`004` *(specific content not verified for this factor)*.
- **What evidence is currently available:** `SRC-CH-001` (`full_text_reviewed`) summarizes trial GI/GU mucosal differences; `SRC-ADD-008` main HTML (`full_text_reviewed`, Suppl. 1 unreviewed) captures Indian Delphi views; `SRC-WP1-032` and `033` (non-CAT general GI review) are `full_text_located` (unread); `Caravaggio`, `Hokusai VTE Cancer`, `SELECT-D`, and `SRC-WP1-031` are `abstract_only`; candidate guidelines `SRC-ADD-001`–`004` remain unverified at full text.
- **What evidence is missing:** Full RCT subgroup publications and complete guideline texts (`ASH 2021`, `ASCO 2023`, `ESMO 2023`, `ITAC 2022`).
- **Blocking impact:** `blocks agent-specific assessment`.
- **Clinician review status:** `pending`.

---

### WP4-Q-13 — Curated P-gp / CYP3A4 DDI Authority (WP6), `unknown` Medication-List Gate (`WP4-UNK-008`), & Unverified-DDI Fallback
- **Clinical topic:** Oncology and supportive-care drug interactions and missing medication lists (`WP4-AGT-010`, `WP4-UNK-007`, `WP4-UNK-008`).
- **Exact decision requiring resolution:** (a) Define authoritative DDI sources for WP6 (`official labels`, `DDInter`, `Lexicomp`/`FDA` DDI lists) and policy on strong vs. moderate dual CYP3A4/P-gp modifiers and concurrent antiplatelets/NSAIDs; (b) confirm **Category 2 withholding (`WP4-UNK-008`)** when the concurrent medication list is `unknown` or undocumented; and (c) confirm **Category 6 (`Unverified interaction / safety concern`, `WP4-UNK-007`)** whenever a known drug is absent from curated WP6 tables.
- **Why the decision matters to the pathway:** Prevents inventing ad-hoc DDI lists, prevents treating an `unknown` medication list as *"no interacting drugs present"*, and prevents treating WP6 table absence as proof of safety (`absence of detection != safety`).
- **Relevant WP3 unresolved question ID:** `UQ-8`.
- **Relevant inventory source IDs:** `SRC-CH-001` (Table 2, §8 gap), `SRC-WP1-005` (`TacDOAC`), `038` *(non-CAT cardiology review)*; Candidate guidelines: `SRC-ADD-001`–`004` *(specific content not verified for this factor)*; **WP6 Official Labels & DDI Database (not yet inventoried)**.
- **What evidence is currently available:** `SRC-CH-001` (`full_text_reviewed`) maps substrate pathways; `SRC-WP1-005` is `abstract_only`; `SRC-WP1-038` is a `restricted` 2018 general cardiology review not covering newer targeted oncology agents.
- **What evidence is missing:** Official drug labels for all agents and curated oncology-anticoagulant DDI matrices (scheduled for WP6).
- **Blocking impact:** `blocks later implementation decision` (WP6 rules/DDI DB) and `blocks agent-specific assessment`.
- **Clinician review status:** `pending`.

---

### WP4-Q-14 — Body-Weight Extremes and Obesity Boundaries
- **Clinical topic:** Very low body weight and class II/III obesity (`WP4-CTX-003`).
- **Exact decision requiring resolution:** Determine whether extreme low weight or high weight/BMI triggers contextual caution, Cockcroft–Gault weight sensitivity notices, or agent-specific restrictions in Topic 6 acute CAT.
- **Why the decision matters to the pathway:** Cancer cachexia and obesity frequently co-occur in oncology, directly affecting exposure and renal clearance estimation.
- **Relevant WP3 unresolved question ID:** `UQ-8`.
- **Relevant inventory source IDs:** [`docs/scope_decision.md`](../scope_decision.md) §3; `SRC-CH-001` (§8 gap), `SRC-WP1-048` (`ISTH SSC 2021 Obesity`); Candidate guidelines: `SRC-ADD-001`–`004` *(specific content not verified for this factor)*; **WP6 Official Labels (missing)**.
- **What evidence is currently available:** `SRC-WP1-048` is a **non-CAT-specific** SSC communication (`abstract_only`); `SRC-CH-001` mentions `Ref 48` only under weight-reduction/bariatric surgery.
- **What evidence is missing:** Full text of `SRC-WP1-048`, CAT guideline weight subgroup guidance, and official drug labels (WP6).
- **Blocking impact:** `blocks agent-specific assessment`.
- **Clinician review status:** `pending`.

---

### WP4-Q-15 — Authoritative Guideline Hierarchy, Post-2024 Evidence (`API-CAT`/`EVE`), and `Bhave 2026` Weight
- **Clinical topic:** Source authority, conflict arbitration, and currency precedence (`WP4-POP-001`, `WP4-POP-002`).
- **Exact decision requiring resolution:** Establish (a) comparative weighting across `ASH 2021`, `ASCO 2023`, `ESMO 2023`, `ITAC 2022`, `CHEST 2024` (contextual general VTE), and `NCCN` (`v2.2024` potentially superseded by `v1.2026`); (b) how post-guideline `2024–2025` trials (`EVE`, `API-CAT`) are reconciled alongside `2021–2024` guidelines; and (c) whether/how `Bhave 2026` (`SRC-ADD-008`, India non-GRADE Delphi consensus with CAHO/Pfizer disclosures and `Abstract` `29/32` vs. `Results` `28+1+3` discrepancy) is weighted.
- **Why the decision matters to the pathway:** Governs Stage 5 Evidence Relevance Filtering, retrieval prioritization, and mandatory Category 5 conflict disclosures.
- **Relevant WP3 unresolved question ID:** `UQ-9`.
- **Relevant inventory source IDs:** `SRC-ADD-001`–`005`, `007`, `008`, `SRC-WP1-034` (`Superseded`), `035` (`Unverified`), `036` (`Potentially superseded`), `041`, `042`, `043`.
- **What evidence is currently available:** Inventory tracks `guidance_currency_status` and `methodology_status` (`verified=1` [`SRC-ADD-008` main HTML], `abstract_only=8`, `unknown=2`); full texts of all `9` formal guidelines remain unread.
- **What evidence is missing:** Complete guideline documents for methodology appraisal, GRADE certainty extraction, and formal clinician governance review in WP7.
- **Blocking impact:** `blocks pathway specification` and retrieval/explanation ranking (`Category 5`).
- **Clinician review status:** `pending`.

---

### WP4-Q-16 — Concomitant Mechanical Heart Valve Agent-Specific vs. Whole-Case Disposition
- **Clinical topic:** Mechanical heart valves in adults with active cancer and acute VTE (`WP4-AGT-006`).
- **Exact decision requiring resolution:** Confirm that a concomitant **mechanical heart valve + acute CAT** operates as an **agent-specific DOAC limitation** (withholding/excluding DOAC options while preserving broader CAT context/referral) rather than an automatic whole-pathway exclusion.
- **Why the decision matters to the pathway:** A patient with both a mechanical valve and acute CAT still has active-cancer VTE even though DOACs carry valvular restrictions; separating agent limitation from whole-pathway exit prevents silent case rejection.
- **Relevant WP3 unresolved question ID:** `UQ-4`.
- **Relevant inventory source IDs:** [`docs/scope_decision.md`](../scope_decision.md) §4; [`docs/phase1/wp3_clinical_workflow.md`](wp3_clinical_workflow.md) B, C.11; `SRC-CH-001` (§8 gap); Candidate guidelines: `SRC-ADD-001`–`004` *(specific content not verified for this factor)*; **WP6 Official Drug Labels (not yet inventoried)**.
- **What evidence is currently available:** Mechanical valves are omitted from clinical guidance in `SRC-CH-001` (`full_text_reviewed`); candidate guidelines remain unread/restricted and official prescribing labels are missing until WP6.
- **What evidence is missing:** Official DOAC prescribing-label mechanical-valve contraindications (WP6) and full CAT guideline recommendations on competing valvular anticoagulation.
- **Blocking impact:** `blocks pathway specification` and `blocks agent-specific assessment`.
- **Clinician review status:** `pending`.

---

### WP4-Q-17 — Prior GI/Bariatric Surgery Absorption and Non-Surgical Chemotherapy Emesis/Malabsorption Gap
- **Clinical topic:** Surgical GI anatomy, oral drug-food bioavailability, and chemotherapy-related malabsorption (`WP4-AGT-011`).
- **Exact decision requiring resolution:** Specify (a) GI/bariatric surgery agent-specific cautions vs. exclusions (`SRC-CH-001` Tables 3–4), and (b) explicit prototype handling for **non-surgical chemotherapy-induced emesis or malabsorption**.
- **Why the decision matters to the pathway:** Prior gastric/small-bowel resections alter pH and surface-area absorption, while surgical GI papers (`SRC-WP1-049`–`052`) do not establish rules for acute oncology nausea, vomiting, or mucositis.
- **Relevant WP3 unresolved question ID:** `UQ-8`.
- **Relevant inventory source IDs:** `SRC-CH-001` (Tables 3–4, STMT-12, STMT-13), `SRC-WP1-049`, `050`, `051`, `052`; **WP6 Official Drug Labels (not yet inventoried)**.
- **What evidence is currently available:** `SRC-CH-001` (`full_text_reviewed`) summarizes site-specific absorption (`Table 3`/`4`) and confirms DOAC level monitoring lacks prospective validation; `SRC-WP1-052` (`full_text_located`, unread) and `SRC-WP1-049`–`051` (`abstract_only`) address surgical/food effects; non-surgical emesis/malabsorption is unaddressed in verified sources.
- **What evidence is missing:** Official prescribing-label administration/absorption limits (WP6), full texts of `SRC-WP1-049`–`052`, and clinician rules for acute vomiting/malabsorption.
- **Blocking impact:** `blocks agent-specific assessment`.
- **Clinician review status:** `pending`.

---

### WP4-Q-18 — Unsupported DOAC Class Member (`Dabigatran`) Exclusion Scope
- **Clinical topic:** Dabigatran exclusion in Version 1 CAT acute treatment (`WP4-AGT-007`).
- **Exact decision requiring resolution:** Confirm whether **dabigatran** is permanently excluded as a first-line CAT agent in Version 1 based on the absence of CAT-specific RCTs noted in `SRC-CH-001`.
- **Why the decision matters to the pathway:** Separating agent-level exclusion of dabigatran from clinical comorbidities prevents confounding drug availability with patient contraindications.
- **Relevant WP3 unresolved question ID:** `UQ-10`.
- **Relevant inventory source IDs:** `SRC-CH-001` (STMT-06, Table 2), `SRC-WP1-020`, `021` (`general_VTE_treatment` context only); **WP6 Official Drug Labels (not yet inventoried)**.
- **What evidence is currently available:** `SRC-CH-001` (`full_text_reviewed`) explicitly states dabigatran is not recommended as first-line CAT therapy due to lack of prospective CAT RCTs; `SRC-WP1-020` and `021` (`abstract_only`) are non-cancer general-VTE warfarin trials cited only to contextualize that gap.
- **What evidence is missing:** Full CAT guideline statements and official prescribing-label verification in WP6.
- **Blocking impact:** `blocks agent-specific assessment`.
- **Clinician review status:** `pending`.

---

### WP4-Q-19 — Triple-Positive Antiphospholipid Syndrome (`APS`) Handling Pending WP6 Drug Labels
- **Clinical topic:** Triple-positive APS in active-cancer acute VTE (`WP4-AGT-012`).
- **Exact decision requiring resolution:** Confirm how triple-positive APS should be classified (`agent-specific DOAC limitation / exclusion vs. deferral`) once WP6 official drug labels and authoritative clinical guidance are retrieved.
- **Why the decision matters to the pathway:** Phase 0 flagged triple-positive APS as a candidate exclusion, but **no verified clinical source in the current inventory establishes a project-specific APS conclusion**; an APS exclusion rule cannot be invented prematurely.
- **Relevant WP3 unresolved question ID:** `UQ-4`.
- **Relevant inventory source IDs:** [`docs/scope_decision.md`](../scope_decision.md) §4 *(Phase 0 review flag only)*; **WP6 Official Drug Labels (not yet inventoried)** *(zero verified clinical source currently in [`data/evidence_inventory.csv`](../../data/evidence_inventory.csv))*.
- **What evidence is currently available:** Phase 0 review note (`docs/scope_decision.md` §4) only; zero inventory clinical trials or reviewed guidelines in `v0.6` address APS directly.
- **What evidence is missing:** Official DOAC prescribing-label APS warnings/contraindications (WP6) and primary CAT/VTE guideline text covering APS.
- **Blocking impact:** `blocks agent-specific assessment`.
- **Clinician review status:** `pending`.
