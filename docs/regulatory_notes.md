# Thrombosis Copilot — Preliminary Regulatory Research Notes

**Document status:** Phase 0 (Preliminary Research Only — Not Legal Advice)  
**Last updated:** 17 December 2026  

> **Regulatory Caution:** A disclaimer stating *"research prototype, not for clinical use"* does **not** automatically determine legal or regulatory status in any jurisdiction. Classification depends on intended purpose, software functionality, target users, claims, and how outputs influence clinical decisions. This document summarizes primary regulatory texts inspected to date and identifies questions requiring qualified regulatory/legal advice; it does **not** issue a definitive legal classification.

---

## 1. India — CDSCO Medical Device Software Guidance (`CDSCO/MD/GD/MDSW/01/2026`)

### 1.1 Document Metadata (Directly Verified from Official Source)

- **Exact Title:** *Guidance Document on Medical Device Software*
- **Document Identifier:** `CDSCO/MD/GD/MDSW/01/2026`
- **Issuing Authority:** Central Drugs Standard Control Organization (Medical Devices & IVD Division), Ministry of Health and Family Welfare, Government of India
- **Publication / Circular Date:** **21 July 2026** (finalizing the draft issued on `21 October 2025`)
- **Statutory Basis Cited:** Drugs and Cosmetics Act, 1940 and Medical Devices Rules, 2017 (`MDR-2017`)
- **Official Source Link:** [cdsco.gov.in — Guidance-document-on-Medical-Device-Software-under-MDR-2017.pdf](https://www.cdsco.gov.in/opencms/export/sites/CDSCO_WEB/Pdf-documents/Guidance-document-on-Medical-Device-Software-under-MDR-2017.pdf) (62 pages; note a prior draft dated `21.10.2025` is also archived on `cdsco.gov.in`)
- **Document Legal-Status Caveat:** The official PDF explicitly states that *"This Guidance Document reflects current practices under the MDR-2017 and should not be misconstrued as a new regulatory control on MDSW (including In vitro Diagnostic (IVD) MDSW)"*, and its Page 1 Notice states that it *"is aimed only for creating public awareness about Regulations of Medical Device Software and is not meant to be used for legal or professional purposes. The readers are advised to refer to the statutory provisions of Drugs and Cosmetics Act and the Medical Devices Rules, 2017 and respective Guidelines/Clarifications issued by CDSCO from time to time for all their professional needs."*

### 1.2 Documented Provisions Observed in `CDSCO/MD/GD/MDSW/01/2026`

- **Legal Status & Non-Statutory Caveat (Page 1):** Reflects existing practices under MDR-2017 rather than creating new statutory controls; explicitly marked as public-awareness guidance only and not for legal or professional reliance in place of the Drugs and Cosmetics Act, 1940 and MDR-2017.
- **Purpose & Scope (Sections 1.0–2.0):** Provides guidance to *"stakeholders (manufacturers, importers and innovators/researchers, etc.)"* regarding software attracting the definition of a Medical Device under MDR-2017—referred to as Medical Device Software (**MDSW**), covering standalone software (**SaMD**), software driving/influencing hardware (**SiMD**), and IVD MDSW.
- **Medical Purpose Definition (Sections 4.9–4.11):** Software intended for diagnosis, prevention, monitoring, treatment, or alleviation of any disease/disorder (plus a Note covering mitigation and prediction) constitutes MDSW when intended for a medical purpose.
- **Software Outside MDR-2017 (Section 5.2):** Excludes software that does not attract the Medical Device definition—illustrated by general wellness/fitness tracking without a medical purpose, ERP/QMS/manufacturing automation, or pure data-encryption/transmission utilities.
- **Clinical Decision Support & AI Risks (Risk Table):** The guidance explicitly identifies *"treatment recommendations, clinical decision support errors"* under **Clinical Risks**, and *"Bias, lack of explainability, model drift, poor generalizability... drift and hallucination for AI / ML based MDSW"* under **Algorithmic Risks**.
- **Intended Use & Risk Classification (Sections 6.0–7.0):** MDSW is classified into **Class A (low)** to **Class D (high)** under Rule 4 and the First Schedule of MDR-2017 based fundamentally on its **intended use** and First Schedule parameters.
- **QMS & Standards (Sections 8.0–9.0):** References QMS under the Fifth Schedule of MDR-2017 and software/risk/security lifecycle documentation (architecture, SRS, SDS, version/release control, lifecycle protocols).
- **Test Licence for Non-Commercial Evaluation (Section 12.1):** Describes obtaining a Test Licence (**Form MD-12 / Form MD-13** via the NSWS portal under Rule 31) for *"Clinical Investigations or Test or Evaluation or Demonstration or Training of Medical Device Software, Not for Commercialization."*

### 1.3 Questions & Implications Requiring Regulatory Review (India / CDSCO)

*(Distinct from documented text above; these are open questions for qualified regulatory counsel:)*

1. **Pure synthetic research vs. regulated MDSW:** Does a strictly offline/synthetic-data software prototype with no patient involvement and no clinical use fall outside MDR-2017 Section 4.9/4.10 ("medical purpose"), or at what point (e.g., usability testing with clinicians, demonstration, or prospective evaluation) could Section 12.1 (Test Licence for evaluation/demonstration/training) become relevant?
2. **CDS & AI/ML requirements if ever translated toward clinical evaluation:** Because `CDSCO/MD/GD/MDSW/01/2026` explicitly calls out *clinical decision support errors* and *AI/ML hallucinations* as MDSW risks, any future move beyond synthetic research would likely require MDR-2017 classification assessment (Class A–D), QMS/SRS/risk-file documentation, and potential Test Licence compliance.

---

## 2. United States — FDA Clinical Decision Support Software Guidance (Comparative Background)

> **Jurisdiction Distinction:** U.S. FDA guidance reflects U.S. federal statutory exclusions under the FD&C Act and **does not govern regulatory compliance in India**. Indian MDR-2017 / CDSCO rules do not contain an identical statutory Non-Device CDS carve-out.

### 2.1 Document Metadata (Directly Verified from Official FDA Sources)

- **Exact Title:** *Clinical Decision Support Software — Guidance for Industry and Food and Drug Administration Staff*
- **Issuing Authority:** U.S. Food and Drug Administration (CDRH, CBER, CDER)
- **Docket Number:** `FDA-2017-D-6569`
- **Publication Dates:** Dated **January 2026** on the official FDA guidance page; the FDA CDRH Town Hall page confirms final guidance was issued **January 6, 2026** and re-issued **January 29, 2026**.
- **Official Source Links:**
  - [FDA Guidance Page — Clinical Decision Support Software (January 2026)](https://www.fda.gov/regulatory-information/search-fda-guidance-documents/clinical-decision-support-software)
  - [FDA Town Hall Page (03/11/2026)](https://www.fda.gov/medical-devices/medical-devices-news-and-events/town-hall-clinical-decision-support-software-final-guidance-03112026)
  - [FDA CDRH Town Hall Official Transcript PDF](https://www.fda.gov/media/191560/download)

### 2.2 Documented Provisions Observed in FDA Sources

- **Statutory Non-Device CDS Criteria (FD&C Act § 520(o)(1)(E), added by 21st Century Cures Act § 3060(a)):** To fall outside the FDA medical-device definition as Non-Device CDS, a software function must satisfy **all four** criteria simultaneously:
  1. **Not** intended to acquire, process, or analyze a medical image, IVD signal, or signal from a signal acquisition system.
  2. Intended to display, analyze, or print medical information about a patient or other medical information (such as peer-reviewed clinical practice guidelines).
  3. Intended to support or provide recommendations to a **Health Care Professional (HCP)** (functions intended for patients or caregivers do not qualify).
  4. Intended to enable the HCP to **independently review the basis** for the recommendations so the HCP does not rely primarily on the recommendation.
- **Transparency, Automation Bias & LLMs (Town Hall Slides 17 & 40):** FDA staff explicitly noted that underlying sources and logic must be presented in plain language without information overload, and that **LLM-enabled software** can only meet Criterion 4 if it sufficiently enables an HCP to independently review the basis for its outputs.

### 2.3 Comparative Design Alignment (Not a Legal Determination)

- Thrombosis Copilot's architectural choices—no image/signal processing, HCP/researcher-facing design, deterministic rules showing exact thresholds and guideline sources, RAG citations with source/version/date, and surfacing alternatives/uncertainties—align conceptually with transparency principles emphasized in FDA Criterion 4 and CDSCO's explainability/hallucination risk focus.
- **However**, alignment with design principles does **not** grant Non-Device CDS status or CDSCO exemption. In particular, acute/time-critical VTE scenarios, directive drug/dose outputs, or any clinician reliance without independent verification could trigger device regulation in either jurisdiction if used clinically.

---

## 3. Matters Requiring Qualified Regulatory & Legal Advice *(Outstanding)*

**Status:** Regulatory applicability to Thrombosis Copilot (and clinician review of intended-use boundaries) remains **explicitly outstanding** at the end of Phase 0.

1. Exact boundary between academic/synthetic software prototyping and CDSCO Section 12.1 Test Licence requirements (`Form MD-12/MD-13`) if clinicians evaluate the prototype interface in India.
2. Whether any future clinical study (even retrospective or silent-mode evaluation on real patient data) triggers CDSCO Form MD-22/MD-23 clinical investigation rules or institutional ethics review.
3. Copyright and licensing review of ASH Education Book chapters, clinical guidelines, and drug-interaction databases (e.g., DDInter 2.0) prior to RAG ingestion or public demonstration.
4. Data-protection obligations (e.g., India DPDP Act / HIPAA / institutional policies) if the project ever transitions away from strictly synthetic data.
