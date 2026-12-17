# Phase 1, Work Package 1 — Completion Report

**Final Status:** `WP1: COMPLETE`  
**Completion date:** 17 December 2026  

---

## 1. What Was Reviewed

- **Assigned chapter:** Desai R, Jaglal M. *"No shots needed: direct oral anticoagulants in cancer-associated thrombosis—10-year follow-up."* *Hematology: the American Society of Hematology Education Program*. 2025 Dec 2;2025(1):80–86. DOI: `10.1182/hematology.2025000690`, PMID: `41347967`, PMCID: `PMC12891429`.
- **Existing repository context checked beforehand:** `README.md`, `docs/intended_use.md`, `docs/scope_decision.md`, `docs/regulatory_notes.md`, `docs/`, and `data/`.

## 2. Source Verification Details

- **URL correction verified:** The candidate URL `https://pmc.ncbi.nlm.nih.gov/articles/PMC12745514/` was inspected and verified to belong to a **different article** (*Anticoagulation Timing After Stroke in Atrial Fibrillation: Evidence from a Systematic Review and Meta-Analysis*, Moawad et al., DOI `10.1177/10760296251410869`).
- **Correct chapter located and verified:** The assigned chapter matching title, authors, journal, and DOI `10.1182/hematology.2025000690` is hosted at **`https://pmc.ncbi.nlm.nih.gov/articles/PMC12891429/`** (matching PMID `41347967`).
- **Complete reading & extraction:** Yes — the complete chapter (Visual Abstract, Abstract, Learning Objectives, Introduction, CLINICAL CASE, 3 follow-up clinical question sections, Conclusion, disclosures, **Tables 1–4**, and all **52 references**) was read twice via the rendered PMC HTML viewer.

## 3. Reference Extraction & Resolution Counts

- **Complete reference list extracted:** Yes (`1`–`52` preserved with original numbering and titles).
- **Number of references extracted:** **52**
- **Number of references independently resolved:** **52**
  - `51` resolved directly against NCBI PubMed (`esummary` API) with verified PMIDs, DOIs, journals, and publication dates.
  - `1` (Ref `23`: McBane RD et al., *Blood* 2018;132:421) resolved as ASH 2018 meeting abstract DOI `10.1182/blood-2018-99-118808` (flagged for full peer-reviewed paper lookup in WP2).
- **Number of references bibliographically unverified:** **0** *(Note: **38** of 52 cited papers do not have open-access PMC full text linked on PubMed/PMC and will require institutional/publisher access or guideline-summary lookup during WP2; currency checking of all 52 citations is deferred to WP2.)*

## 4. Important Chapter Sections and Tables Identified

- **Core sections:** Visual Abstract; Abstract; Introduction; CLINICAL CASE (LMWH vs. VKA, 6 CAT DOAC RCTs, mucosal GI/GU bleeding, individualized DOAC selection); *After completing 6 months of therapy, is it appropriate to reduce the dose of therapy?*; *Could this patient's PE have been prevented?* (primary prophylaxis / Khorana score — deferred Topic 5 boundary); *The patient with adenocarcinoma has a history of multiple abdominal surgeries...*; Conclusion.
- **Tables & visual summaries:** Visual Abstract; **Table 1** (6 CAT RCTs: ADAM VTE, Hokusai VTE Cancer, SELECT-D, Caravaggio, CASTA-DIVA, CANVAS); **Table 2** (DOAC pharmacology: dosing, half-life, renal clearance, bioavailability, CYP3A4, P-gp); **Table 3** (DOACs and GI/bariatric surgery); **Table 4** (DOACs and food effect). No decision-tree flowchart figure is present in the chapter.

## 5. Major Evidence Gaps Identified

- **Omitted safety domains in the chapter:** Hepatic impairment (`0` mentions), thrombocytopenia / platelet-count thresholds (`0` threshold discussions), Cockcroft–Gault CrCl vs. eGFR dosing formula distinctions (`0` mentions of CrCl), body-weight dosing cut-offs, pregnancy, mechanical heart valves, and triple-positive antiphospholipid syndrome are `not found in chapter`.
- **Omitted guidelines:** The chapter cites ASCO 2020 (Ref `34`), ISTH SSC 2018 (Ref `35`), NCCN v2.2024 (Ref `36`), and ISTH obesity 2021 (Ref `48`), **but does not cite ASH 2021 VTE-in-cancer guidelines (`PMC7903232`)** or ESMO 2023.
- **Interaction granularity:** P-gp and CYP3A4 pathways are discussed at the mechanism/class level without an agent-by-agent oncology drug-interaction table.

## 6. Questions Requiring Primary-Source Verification (WP2)

1. Are ASCO 2020 (`34`) and NCCN v2.2024 (`36`) superseded by newer guideline versions as of 2026?
2. What are the exact eligibility/exclusion thresholds (CrCl, platelets, hepatic function, GI/GU lesions, CNS lesions) in ASH 2021 (`PMC7903232`), NCCN, ISTH, and pivotal RCTs (`22–27`, `42–43`), plus official DOAC prescribing labels?
3. What explains the bleeding-endpoint divergence between EVE (`42`) and API-CAT (`43`) for extended reduced-dose apixaban?
4. What is the full peer-reviewed publication citation and safety data behind Ref `23` (cited as the 2018 ASH *Blood* abstract)?

## 7. Questions Requiring Clinician Review (WP3–WP7)

1. Which treatment phases (initial parenteral/loading, 3–6 mo, and/or >6 mo extended therapy) should Version 1 cover?
2. Which boundary conditions (unresected GI/GU tumours, metastatic intracranial disease, prior gastric/small-bowel surgery, thrombocytopenia, renal/hepatic thresholds) should trigger refusal vs. caution/LMWH-preference output?
3. Should incidental VTE or catheter-related VTE be supported or excluded initially?
4. How should Cockcroft–Gault CrCl vs. lab-reported eGFR be specified and enforced?
5. Confirm that Khorana scoring and primary prophylaxis (`44–47`) remain excluded / `not_applicable` for Topic 6 acute VTE treatment.

## 8. Files Created

1. [docs/phase1/ash_topic6_reading_notes.md](ash_topic6_reading_notes.md)
2. [docs/phase1/ash_topic6_references.md](ash_topic6_references.md)
3. [docs/phase1/reference_triage.md](reference_triage.md)
4. [docs/phase1/wp1_completion_report.md](wp1_completion_report.md)

## 9. Access & Copyright Limitations

- Copyright © 2025 The American Society of Hematology. The chapter was read in full via the public PMC HTML viewer (`PMC12891429`); publisher bulk XML download is disabled (`<!--The publisher of this article does not allow downloading of the full text in XML form.-->`), and the ASH journal site is gated.
- Consistent with project copyright rules, full copyrighted text and full verbatim tables were **not** copied into the repository; only structured paraphrases, metadata, and reference citations were recorded.
- Among the 52 cited references, 14 have open-access PMC full text and 38 require publisher/institutional access in WP2.
