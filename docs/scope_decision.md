# Thrombosis Copilot — Phase 0 Scope Decision

**Document status:** Phase 0 (Provisional Scope Lock) — Documentation only; no clinical rules or thresholds implemented.  
**Last updated:** 17 December 2026  

---

## 1. Selected Initial Pathway

**Selected Pathway:** **ASH Topic 6 — Direct Oral Anticoagulants (DOACs) in Cancer-Associated Thrombosis**  

**Provisional Target Population:** Adults with active cancer presenting with acute venous thromboembolism (VTE), modeled exclusively via synthetic profiles.

**Rationale for single-pathway lock:** Limiting the initial prototype to one well-bounded clinical decision domain prevents scope creep across unrelated cardiovascular and haematologic indications, allowing rigorous clinical specification, golden-case testing, and safety verification before any expansion.

---

## 2. Primary Clinical Sources Identified (Verification Status)

| Source | Relevance to Topic 6 | Access & Verification Status |
| :--- | :--- | :--- |
| **ASH Education Book 2025 chapter:** Desai R, Jaglal M. *No shots needed: direct oral anticoagulants in cancer-associated thrombosis—10-year follow-up*. *Hematology, ASH Education Program*. 2025 Dec 2;2025(1):80–86. | Primary assigned ASH Education Book chapter for Topic 6 ([DOI](https://doi.org/10.1182/hematology.2025000690), [PubMed 41347967](https://pubmed.ncbi.nlm.nih.gov/41347967), [PMC12891429](https://pmc.ncbi.nlm.nih.gov/articles/PMC12891429/), [ashpublications.org](https://ashpublications.org/hematology/article/2025/1/80/556839/No-shots-needed-direct-oral-anticoagulants-in)). | Indexed in PubMed Central (`PMC12891429`); automated extraction retrieved metadata and abstract, while full body text has not yet been retrieved/verified in the repository (and publisher page remains gated). Must be verified and clinician-reviewed before Phase 1 rule extraction. |
| **ASH 2021 VTE in Cancer Guideline:** Lyman GH et al., *American Society of Hematology 2021 guidelines for management of venous thromboembolism: prevention and treatment in patients with cancer*, *Blood Advances* 2021;5(4):927–974 ([DOI](https://doi.org/10.1182/bloodadvances.2020003442), [PubMed 33570602](https://pubmed.ncbi.nlm.nih.gov/33570602), [PMC7903232](https://pmc.ncbi.nlm.nih.gov/articles/PMC7903232/)). | Peer-reviewed GRADE recommendations for initial, short-term, and long-term VTE treatment in cancer (including DOACs vs. LMWH). | Open-access full text hosted on PMC (`PMC7903232`); full recommendation text not yet ingested or extracted into `data/`. Requires full-text review and clinician confirmation of current validity (including newer post-2021 trial evidence such as extended reduced-dose regimens). |
| **Additional candidate guidelines/labels (Phase 1 evaluation):** ISTH, ESMO 2023, CHEST, and official prescribing labels for candidate agents. | Cross-checks for bleeding risk, GI/GU lesions, renal/hepatic cut-offs, and P-gp/CYP3A4 drug interactions. | Not yet retrieved or verified; requires Phase 1 source registry and clinician selection. |

*Limitation notice:* Full body text of the assigned 2025 ASH Education Book chapter (`PMC12891429`) and full ASH 2021 guideline (`PMC7903232`) have not yet been ingested or verified inside the repository; no specific clinical thresholds, dosing regimens, or drug-selection rules are assumed or encoded in Phase 0.

---

## 3. Candidate Clinical Factors to Investigate (Phase 1)

The following clinical factors are flagged for structured investigation, unit/range specification, and missing-data rules during Phase 1 (no clinical thresholds are invented here):

1. **Renal function and creatinine clearance:** Distinction between Cockcroft–Gault CrCl and lab-reported eGFR, and how drug-specific renal boundaries apply.
2. **Platelet count and thrombocytopenia:** Thresholds requiring dose modification, transition away from DOACs, or withholding/refusal.
3. **Bleeding risk:** Active bleeding, recent major bleeding, and bleeding-risk assessment tools applicable (or inapplicable) to cancer patients.
4. **Gastrointestinal and genitourinary malignancies:** Intact vs. resected luminal GI/GU lesions and bleeding considerations highlighted in CAT trials/guidelines.
5. **Drug interactions involving P-glycoprotein (P-gp) and CYP3A4:** Strong/moderate inhibitors and inducers affecting DOAC exposure.
6. **Hepatic impairment:** Liver enzyme elevations, coagulopathy, and Child–Pugh applicability/exclusions.
7. **Body weight:** Extremes of body weight (very low or very high weight/BMI) and whether evidence supports DOACs vs. alternatives.
8. **Cancer treatment and supportive medications:** Concurrent systemic anticancer therapies, targeted agents, antiplatelets, NSAIDs, and supportive drugs (e.g., azoles, antiemetics, corticosteroids) interacting via bleeding risk or P-gp/CYP3A4.
9. **Relevant comorbidities and clinical history:** Prior VTE, incidental vs. symptomatic VTE, venous catheter status, malabsorption/GI surgery affecting oral absorption, and patient values/preferences.

---

## 4. Candidate Exclusions Requiring Evidence & Clinician Review

The following scenarios are **provisional boundaries** to evaluate in Phase 1 for whether the first version should **refuse/withhold** or route as unsupported. **These are not finalized clinical contraindications:**

- **Pregnancy** (and lactation, if applicable to adult age range).
- **Mechanical heart valves** (and whether non-cancer-specific hard exclusions such as triple-positive antiphospholipid syndrome should also trigger refusal).
- **Severe renal impairment** (exact CrCl threshold and agent-specific differences pending official labels and clinician review).
- **Severe hepatic impairment** (exact hepatic dysfunction/Child–Pugh threshold pending official labels and clinician review).
- **Significant thrombocytopenia** (exact platelet thresholds for refusal vs. specialist/LMWH consideration pending Phase 1 evidence).
- **Brain tumours or intracranial disease** (primary CNS tumours, brain metastases, or recent intracranial haemorrhage, where guideline recommendations differ and require explicit conflict/evidence review).
- **Other situations outside the selected evidence scope** (e.g., pediatric patients, arterial thrombosis, or non-VTE anticoagulation indications).

---

## 5. Important Clinical & Methodological Distinctions

Phase 1 specifications and system logic must explicitly separate the following concepts:

1. **Acute VTE Treatment vs. Primary Thromboprophylaxis:**
   - Topic 6 concerns managing **established acute VTE** (DVT/PE) in patients with active cancer.
   - **Score applicability note:** **Khorana scoring relates to VTE risk stratification and primary thromboprophylaxis in ambulatory cancer patients, not automatically to acute VTE treatment decisions.** No bleeding, recurrence, or thrombosis score may be applied without verifying its validated target population; outside that population it must return `not_applicable`.
2. **DOACs vs. Low-Molecular-Weight Heparin (LMWH):**
   - Investigate initial parenteral lead-in requirements, bleeding-risk trade-offs (especially GI/GU lesions), drug-interaction exclusions, and scenarios where LMWH or specialist management is preferred over DOACs.
3. **Treatment Initiation vs. Ongoing / Extended Treatment:**
   - Separate initial phase (first week), short-term phase (3–6 months), and extended secondary prevention beyond 6 months (including verifying how post-2021 trial evidence is handled by the clinician reviewer).
4. **Cancer-Associated Thrombosis vs. Other Anticoagulation Indications:**
   - Rules and risk scores validated in atrial fibrillation (e.g., HAS-BLED, CHA₂DS₂-VASc) or general non-cancer VTE must **not** be silently transferred to cancer-associated thrombosis without explicit evidence verification.

---

## 6. Deferred ASH Pathways

The remaining five assigned ASH topics are **explicitly deferred** outside the initial prototype scope. Deferral means they will not be modeled or coded until Topic 6 passes clinical specification, walking-skeleton integration, and validation—they are **not** permanently rejected:

1. **ASH Topic 1 — Cryptogenic stroke** (distinct diagnostic/secondary-prevention neurology pathway).
2. **ASH Topic 2 — Arterial disease + new VTE** (dual antithrombotic/antiplatelet complexity).
3. **ASH Topic 3 — Coronary and peripheral artery disease** (antiplatelet and vascular pathway outside VTE).
4. **ASH Topic 4 — Anticoagulants in haematologic malignancies** (distinct cytopenia, marrow-suppression, and disease-specific bleeding considerations; note overlap with thrombocytopenia exclusions in Topic 6 to be bounded in Phase 1).
5. **ASH Topic 5 — Cancer thromboprophylaxis** (primary prevention in surgical, medical inpatient, and ambulatory settings—distinct from acute VTE treatment).

---

## 7. Open Scope Questions & Outstanding Phase 0 Gates

**Outstanding prerequisites before Phase 1 rule encoding:**
- **Clinician review:** A named physician or clinical pharmacist reviewer and weekly review commitment remain **outstanding**; all candidate factors, exclusions, and score applicability questions below await clinician sign-off.
- **Regulatory applicability:** Legal/regulatory applicability review (see [docs/regulatory_notes.md](regulatory_notes.md)) remains **outstanding**.

1. Which exact sub-phases of Topic 6 should Version 1 cover (e.g., initial + 3–6 month treatment only, or also extended therapy >6 months)?
2. Should incidental VTE (e.g., incidental PE or splanchnic vein thrombosis) be included in Version 1 or marked unsupported/refuse initially?
3. Which bleeding-risk and drug-interaction sources are authoritative alongside ASH 2021 and the ASH 2025 Education Book chapter?
4. For patients with GI/GU malignancies or CNS metastases, should Version 1 return a structured caution/alternative comparison (e.g., LMWH discussion) or hard refusal?
5. What minimum dataset fields are strictly `required` before any Topic 6 assessment can proceed without returning `withhold_insufficient_data`?
