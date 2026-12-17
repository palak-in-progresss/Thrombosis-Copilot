# Evidence Inventory Methodology (Phase 1 — Work Package 2, Evidence-Status Correction v0.6)

**Project:** Thrombosis Copilot  
**Pathway:** ASH Topic 6 — DOACs in cancer-associated thrombosis (provisional population: adults with active cancer and acute VTE)  
**Document Date:** 2026-12-17  
**Inventory File:** [`data/evidence_inventory.csv`](../../data/evidence_inventory.csv) (`67` records, `45` columns)  
**Clinical Approval Status:** **NOT clinically approved** — structural inventory and bibliographic reconciliation only.

---

## 1. Purpose and Scope Boundary

This methodology governs how candidate evidence sources are identified, bibliographically verified, evaluated for full-text lifecycle status (`located`, `retrieved`, `reviewed`), separated between independent trials and secondary analyses, checked for currency, and prepared for secondary audit and clinician review.

The inventory is **not** a clinical guideline, clinical rules database, dosing table, or evidence hierarchy:
- Recording or verifying metadata in the inventory does **not** establish clinical validity or guideline precedence.
- Recording a full-text URL does **not** imply that complete article text was retrieved or read.
- All outputs remain unapproved for clinical rules or refusal logic until full-text appraisal (WP3–WP6) and formal clinician sign-off (WP7).

---

## 2. Explicit Separation of the Seven Verification and Approval Stages

To eliminate ambiguity between registry checks and clinical sign-off, Thrombosis Copilot strictly separates seven sequential stages:

| Stage | Definition | Scope of Current WP2 Revision | Evidence Standard / Gate |
|---|---|---|---|
| **1. Bibliographic verification** | Confirming title, authors, publication, date, DOI, PMID, PMCID, and landing URL against primary registries (NCBI PubMed XML, Crossref, official agency portals). | **Complete** (`66` Verified, `1` Partially verified unindexed conference abstract) | Does **not** validate clinical findings |
| **2. Full-text location** | Confirming a legitimate full-text endpoint exists with verifiable full-text body (`full_text_located = Yes`), rejecting HTTP 200 JS-only loader shells or paywall previews. | **Complete for registry/open-access pass** (`18` located, `49` not located/restricted/abstract/landing-page/metadata/unavailable) | Distinguishes PMC XML `<body`, verified open HTML, and verified public PDF endpoints from stub/landing pages |
| **3. Full-text retrieval** | Downloading or extracting the complete readable article/document body into active project work (`full_text_retrieved = Yes`). | **Incomplete** (`2` complete primary/main articles retrieved; `65` unretrieved) | Required before claiming complete-document retrieval (targeted excerpts do not qualify) |
| **4. Full-text review** | Reading complete main-article/document sections (`full_text_reviewed = Yes`). | **Incomplete** (`2` complete main articles reviewed; `65` unreviewed) | Never inferred from URLs, abstracts, landing pages, or targeted excerpts; supplementary files tracked separately |
| **5. Evidence appraisal** | Evaluating trial risk of bias, sample-size power, absolute risks, subgroup validity, and GRADE certainty from full texts. | **Pending** (WP3–WP6) | Full text + methodological review |
| **6. Clinical interpretation** | Reconciling guideline disagreements, setting patient-eligibility boundaries, lab thresholds, and refusal conditions. | **Pending** (WP3–WP7) | Clinician / specialist input |
| **7. Clinician approval** | Formal clinical sign-off on included sources, guideline hierarchy, rules, and refusal triggers. | **Pending** (WP7) | Designated clinical reviewer(s) |

---

## 3. Source Identification

Sources entered the inventory through three traceable streams:
1. **Assigned ASH Topic 6 Chapter & WP1 Extraction (`53` records):**
   - `SRC-CH-001`: Desai & Jaglal (*Hematology Am Soc Hematol Educ Program* 2025; `PMID: 41347967`, `PMCID: PMC12891429`).
   - `SRC-WP1-001`–`SRC-WP1-052`: All `52` numbered chapter references extracted in [`ash_topic6_references.md`](ash_topic6_references.md), preserving original WP1 numbering without deletion or renumbering.
2. **Targeted Guideline, Consensus, Trial, and API-CAT Additions (`12` records, `SRC-ADD-001`–`SRC-ADD-012`):**
   - Authoritative international guidelines omitted from the chapter or issued as updates (`SRC-ADD-001` ASH 2021, `SRC-ADD-002` ASCO 2023, `SRC-ADD-003` ESMO 2023, `SRC-ADD-004` ITAC 2022, `SRC-ADD-005` CHEST 2021, `SRC-ADD-007` CHEST 2024 Compendium).
   - Full peer-reviewed ADAM-VTE RCT publication (`SRC-ADD-006`, *JTH* 2020, `PMID: 31630479`) corresponding to WP1 Ref 23 conference abstract.
   - 2026 India-specific CAT Delphi expert consensus (`SRC-ADD-008`, Bhave et al., 19 Nov 2026, `DOI: 10.1007/s12288-026-02635-w`).
   - API-CAT trial family (`SRC-ADD-009` 2026 *Lancet Haematol* post-hoc bleeding predictors, `SRC-ADD-010` 2026 *EHJ CVP* investigator post-trial decisions, `SRC-ADD-011` 2026 *Circulation* recurrent-VTE prognosis letter, `SRC-ADD-012` 2022 *Thromb Haemost* trial rationale/protocol).
3. **Phase 0 Regulatory Documents (`2` records, `SRC-REG-001`–`SRC-REG-002`):**
   - CDSCO MDSW 2026 guidance and U.S. FDA Non-Device CDS 2026 guidance documented in [`docs/regulatory_notes.md`](../regulatory_notes.md).

---

## 4. Bibliographic Verification Protocol

- All PubMed-indexed sources (`63` records) were verified directly via **NCBI Entrez E-utilities (`efetch.fcgi?db=pubmed`)** XML for exact title, author list, journal abbreviation, publication date, `PublicationType`, `DOI`, `PMID`, `PMCID`, and presence/absence of `<AbstractText>`.
- `SRC-ADD-008` (not yet PubMed-indexed as of `2026-12-17`) was verified directly via **Crossref REST API** JATS metadata and the publisher's **SpringerLink CC BY 4.0** landing page (`DOI: 10.1007/s12288-026-02635-w`).
- `SRC-REG-001` and `SRC-REG-002` were verified against official CDSCO and FDA portals in Phase 0.
- `SRC-WP1-023` (*Blood* 2018 conference abstract, unindexed in PubMed) remains flagged `bibliographic_status = Partially verified`.

---

## 5. Evidence-Type Classification & Trial-Independence Rules

To prevent double-counting secondary analyses alongside pivotal randomized trials, every row records `source_type`, `parent_trial`, `publication_relationship`, `independent_trial`, and `analysis_type`:

| Category / `source_type` | `independent_trial` Rule | Explanation |
|---|---|---|
| `RCT` | `Yes` (`19` rows) | Independent primary trial reports (`19` independent clinical RCTs represented in the inventory across all `evidence_relevance` categories, including pragmatic `CANVAS` with embedded preference cohort). |
| `RCT secondary/post-hoc analysis` | `No` (`5` rows) | Comprises **`4` full-article secondary/post-hoc analyses** (`SRC-WP1-031` Caravaggio site-specific bleeding, `SRC-WP1-041` Hokusai 6–12 mo post-hoc, `SRC-ADD-009` API-CAT bleeding predictors, `SRC-ADD-010` API-CAT post-trial management) plus **`1` secondary research letter** (`SRC-ADD-011` *Circulation* 2026 API-CAT recurrent-VTE prognosis letter), each linked via `parent_trial`. |
| `RCT trial design` | `No` (`1` row) | Protocol/design publication without outcome results (`SRC-ADD-012`, API-CAT design). |
| `RCT (conference abstract)` | `No` (`1` row) | Conference abstract superseded by the peer-reviewed primary trial report (`SRC-WP1-023` linked to `SRC-ADD-006`). |
| `Guideline` | `No` (`10` rows) | Comprises **`9` formal clinical practice guidelines / CAT guidance documents** (`ASH 2021`, `ASCO 2020`, `ASCO 2023`, `ESMO 2023`, `ITAC 2022`, `ISTH SSC 2018`, `NCCN v2.2024`, `CHEST 2021`, `CHEST 2024 Compendium`) plus **`1` non-CAT-specific ISTH SSC obesity communication** (`SRC-WP1-048`, assigned `evidence_relevance = other`). |
| `Delphi consensus statement` | `No` (`1` row) | Expert Delphi panel consensus (`SRC-ADD-008`, Bhave et al. 2026) — explicitly **not** equated with a GRADE clinical practice guideline. |
| `Systematic review` | `No` (`7` rows) | Systematic reviews and meta-analyses (resolved via PubMed `PublicationType`). |
| `Observational study` | `No` (`13` rows) | Registries, retrospective/prospective cohorts, claims studies, PK studies. |
| `Narrative review` | `No` (`6` rows) | Educational chapters, GI/DDI pharmacology reviews, background reviews. |
| `Regulatory document` | `No` (`2` rows) | Statutory-agency guidance texts. |
| `Other` | `No` (`2` rows) | Cost-effectiveness decision models. |

---

## 6. Full-Text Lifecycle Classification (Strict HTTP-200 Anti-Inflation Rule)

An HTTP 200 response alone is **never** accepted as proof of full-text accessibility. For each candidate full-text URL, we inspected actual retrieved content:
- **PMC XML (`efetch.fcgi?db=pmc`):** Verified presence of `<body` with non-trivial body text (`10,275–59,011` characters across `14` records).
- **PMC Static/Viewer HTML & Publisher Pages:** Checked for actual article body section markers (`Methods`/`Results`/`Discussion`/`Recommendations`/`References`) and character length. Three PMC articles where the publisher restricts XML download (`PMC10265290` CANVAS, `PMC5889806` Vranckx 2018, `PMC7903232` ASH 2021) returned HTTP 200 containing only a `21 KB` CloudPMC JavaScript loader shell with **zero** article body markers to automated retrieval (`full_text_located = No`, `full_text_status = restricted`). By contrast, `PMC6486131` (Ref 14, `245 KB` static HTML with full sections) and SpringerLink `10.1007/s12288-026-02635-w` (`445 KB` CC BY 4.0 full text) verified complete body text.

Exact operational lifecycle definitions and permitted `full_text_status` vocabulary (`full_text_reviewed`, `full_text_retrieved`, `full_text_located`, `abstract_only`, `landing_page_only`, `metadata_only`, `restricted`, `unavailable`), paired with `Yes`/`No` columns `full_text_located`, `full_text_retrieved`, `full_text_reviewed`, `last_checked_date`, and `full_text_access_date`:
- **`full_text_located` (`Yes`/`No` flag & `full_text_located` status):** A legitimate full-text document or endpoint has been identified and verified as hosting complete body text (open PMC XML `<body`, verified non-stub static HTML sections, or verified public PDF endpoint), but complete retrieval and review have not occurred (rejecting `21 KB` CloudPMC JS shells and paywall blocks).
- **`full_text_retrieved` (`Yes`/`No` flag & `full_text_retrieved` status):** The actual readable complete source text/article body has been successfully obtained and retained/extracted in readable form for active project work (not merely probed transiently in memory or excerpted via snippets).
- **`full_text_reviewed` (`Yes`/`No` flag & `full_text_reviewed` status):** A human or documented project reviewer has actually reviewed the complete main-article text. *Important guardrail:* Neither `full_text_retrieved` nor `full_text_reviewed` equals formal **evidence appraisal** (risk-of-bias/power/GRADE critique), which remains pending for WP3–WP6.
- **`abstract_only` (`full_text_status`):** Only a structured bibliographic abstract (e.g., PubMed `<AbstractText>`) was inspected, without complete full-text location/retrieval (`located=No`, `retrieved=No`, `reviewed=No`). Distinct from `landing_page_only` and from `full_text_located`/`retrieved`/`reviewed`.
- **`landing_page_only` (`full_text_status`):** A source landing page or bibliographic/product information webpage (plus search snippets, if any) was inspected, **without** retrieving, fetching, or reviewing the complete source document itself (`located=No`, `retrieved=No`, `reviewed=No`, `full_text_access_date=""`). Explicitly does **not** constitute complete-document retrieval or review, and is strictly separated from `abstract_only`, `full_text_located`, `full_text_retrieved`, and `full_text_reviewed`.
- **`last_checked_date` vs. `full_text_access_date` (strict semantic separation):**
  - `last_checked_date` records the registry, publisher-URL, and endpoint verification date (`2026-12-17`) across all **`67` records**, regardless of whether complete full text could be retrieved.
  - `full_text_access_date` is populated **ONLY when readable complete primary/main document full text was actually retrieved** (`full_text_retrieved = Yes`, currently **`2/67` records**: `SRC-CH-001`, `SRC-ADD-008` [main article HTML only]). It remains **blank (`""`) on all `65/67` unretrieved records** — transient HTTP/XML endpoint probes (`15` PMC `full_text_located` records), targeted PDF section excerpts (`1` `full_text_located`: `SRC-REG-001` `~6.4 KB` excerpts without downloading/reading the 62-page PDF end-to-end), PubMed abstract reads (`41` `abstract_only`), landing-page inspection (`1` `landing_page_only`: `SRC-REG-002` FDA landing-page extract/search snippets), metadata lookups (`2`), restricted URLs (`4`), and unavailable abstracts (`1`) do **not** qualify as complete-document retrieval.

Application to current inventory (`67` records total):
- `full_text_reviewed` (**2** records; `located=Yes, retrieved=Yes, reviewed=Yes`): Complete main-article text obtained and reviewed (`SRC-CH-001` via rendered `PMC12891429` HTML in WP1; `SRC-ADD-008` via CC BY 4.0 SpringerLink main-article HTML — explicitly noting `Supplementary Material 1` `.docx` was **not** downloaded or reviewed).
- `full_text_retrieved` only (**0** records): None held in extracted complete readable form without main-article review.
- `full_text_located` (**16** records; `located=Yes, retrieved=No, reviewed=No`): `14` open PMC XML articles (`10,275–59,011` body chars) and `1` static PMC HTML article (`SRC-WP1-014`, `PMC6486131`, `245,183` chars) checked transiently without saving full text, plus **`1` regulatory PDF endpoint (`SRC-REG-001`, CDSCO 62-page PDF)** for which only targeted `~6.4 KB` Tavily excerpts were inspected (complete PDF not retrieved or read end-to-end).
- `abstract_only` (**41** records): Publisher full text gated; PubMed `<AbstractText>` inspected (`located=No`).
- `landing_page_only` (**1** record): `SRC-REG-002` (*U.S. FDA Clinical Decision Support Software Guidance*, Jan 2026) — only the FDA guidance landing page (`~1.2 KB` extract) and Town Hall search snippets were inspected; the actual final guidance PDF was never fetched, retrieved, or read (`located=No, retrieved=No, reviewed=No, full_text_access_date=""`).
- `metadata_only` (**2** records): Publisher full text gated and PubMed XML has `ABS:False` (`SRC-WP1-035`, `SRC-ADD-011`).
- `restricted` (**4** records): Full-text retrieval blocked by publisher XML restriction + `21 KB` CloudPMC JS loader shell only (`SRC-WP1-027`, `SRC-WP1-038`, `SRC-ADD-001`) or `HTTP 403` (`SRC-ADD-003`).
- `unavailable` (**1** record): Neither full text nor abstract verified in open registries (`SRC-WP1-023`).

Paywalls, logins (e.g., `nccn.org`), and anti-bot controls are never bypassed.

---

## 7. Separating Publication Status, Guidance Currency, Methodology Traceability, and Pathway Relevance

To prevent older primary trials, reviews, or regulatory texts from being mistaken for "current guidelines" — and to prevent expert consensus or non-CAT SSC guidance communications from being mislabeled as formal CAT guidelines — the legacy ambiguous `current_status` column has been **renamed to `source_successor_status`**, `guideline_currency_status` has been **renamed to `guidance_currency_status`**, and three explicit methodology traceability fields (`methodology_status`, `methodology_notes`, `methodology_source_section`) have been added alongside `publication_status` and `evidence_relevance`:

- **`publication_status`:** Records bibliographic form (`Published peer-reviewed article` [53], `Published guideline / SSC guidance` [10], `Published agency guidance document` [2], `Published Delphi expert consensus (CC BY 4.0)` [1], `Conference abstract (superseded by full report)` [1]).
- **`guidance_currency_status` (renamed from `guideline_currency_status`; applies ONLY to the `9` formal clinical practice guidelines + `1` non-CAT ISTH SSC obesity communication [`SRC-WP1-048`] + `1` India Delphi consensus [`SRC-ADD-008`]; `not_applicable` on all `56` non-guidance rows):**
  - `Latest verified in inventory (as of 2026-12-17)` (**7**): Latest formal society version, non-CAT SSC communication, or Delphi consensus identified within our `2026-12-17` registry checks (`ASH 2021`, `ASCO 2023`, `ESMO 2023`, `ITAC 2022`, `CHEST 2024 Compendium`, `ISTH SSC 2021 Obesity` [non-CAT], `Bhave 2026` [Delphi consensus only]). Explicitly does **not** guarantee global currency across unindexed/login-gated society updates.
  - `Potentially superseded` (**2**): `SRC-WP1-036` (`NCCN v2.2024` vs. login-gated `2025`/`v1.2026` updates); `SRC-ADD-005` (`CHEST 2021` consolidated into `CHEST 2024 Compendium`).
  - `Superseded` (**1**): `SRC-WP1-034` (`ASCO 2020` formally superseded by `SRC-ADD-002` `ASCO 2023`).
  - `Unverified` (**1**): `SRC-WP1-035` (`ISTH SSC 2018` CAT DOAC guidance; formal replacement unconfirmed).
- **`source_successor_status` (renamed from legacy `current_status`; zero literal `"Current"` values anywhere):** Holds `Tracked via guidance_currency_status` on the **`11`** guideline/SSC/consensus rows (eliminating duplication), and tracks non-guidance successor status across the **`56`** non-guidance rows: `No formal successor identified (non-guideline)` (**42**), `Potentially dated (non-guideline)` (**11** pre-DOAC/older reviews/cohorts), and `Superseded (non-guideline)` (**3**: `SRC-WP1-011`, `015`, `023`). No successor is ever invented without direct bibliographic proof.
- **Methodology traceability fields (`methodology_status`, `methodology_notes`, `methodology_source_section`):** Controlled vocabulary `verified`, `abstract_only`, `unknown`, `not_stated`, `not_applicable`.
  - **`verified` (`1`):** Assigned **only** when the relevant Methods section has been directly read (`SRC-ADD-008`, Bhave 2026 *Materials and Methods* via SpringerLink CC BY 4.0 main-article HTML: ACCORD/CREDES-aligned 3-phase Delphi consensus, non-GRADE). `methodology_status = verified` confirms only that the methodology description was verified from the identified source section; it does **not** establish evidence appraisal or clinical approval of recommendations.
  - **`abstract_only` (`8`):** Assigned when methodology clues appear in an accessible PubMed `<AbstractText>` while full Methods remain unread/paywalled (`SRC-ADD-001` `ASH 2021`, `SRC-ADD-002` `ASCO 2023`, `SRC-ADD-004` `ITAC 2022`, `SRC-ADD-005` `CHEST 2021`, `SRC-ADD-007` `CHEST 2024`, `SRC-WP1-034` `ASCO 2020`, `SRC-WP1-036` `NCCN v2.2024`, `SRC-WP1-048` `ISTH SSC 2021`). Methodology is **never inferred** from journal/society names or titles.
  - **`unknown` (`2`):** Assigned when neither abstract nor full text is accessible (`SRC-ADD-003` `ESMO 2023`, `SRC-WP1-035` `ISTH SSC 2018`, both `ABS:False`).
  - **`not_applicable` (`56`):** Assigned to all non-guideline/non-consensus records.
- **Non-supersession rule for consensus statements & SSC communications:** Expert Delphi statements (`SRC-ADD-008`) and non-CAT SSC communications (`SRC-WP1-048`) must never be mislabeled as formal CAT guidelines or assumed to supersede GRADE clinical practice guidelines.

---

## 8. Pathway-Specific `evidence_relevance`, Reproducible Clinician-Review Criteria, & Phase Isolation

### Clinician-Review Flagging Criterion (`clinician_review_required = Yes`, `37` of `67` records)
The `clinician_review_required = Yes` flag does **not** require a clinician to sign off on every bibliographic record as an individual clinical recommendation. Rather, it flags the **`37`** records requiring clinician input across **more than one downstream governance question**: (1) **source relevance & scope boundaries** (e.g., whether `extended_CAT_treatment`, `CHEST`, or GI/obesity/bariatric `other` sources enter Version 1), (2) **interpretation of clinical statements, divergences, & post-hoc limitations** (`Caravaggio` vs. `Hokusai`/`SELECT-D`, `EVE` vs. `API-CAT`, `Hokusai` 6–12 mo post-hoc `SRC-WP1-041`, CNS cohort `037`, Delphi `Bhave 2026`), and (3) **approval of proposed clinical policy** in WP4–WP7. Selection criterion: ALL `CAT_guideline_or_consensus` (`8`), ALL `extended_CAT_treatment` (`9`), ALL non-superseded DOAC/safety `acute_CAT_treatment` (`10` — excluding superseded `011`/`023`, VKA-era `010`/`012`, and historical claims `013`/`029`), both `CHEST` guidelines in `general_VTE_treatment` (`2`), and `8` clinical pharmacology/GI-surgery/obesity/overview `other` sources (`SRC-CH-001`, `005`, `038`, `048`–`052`); `0` `CAT_primary_prophylaxis` and `0` `regulatory_or_methodological` records are flagged.

Every record carries a controlled `evidence_relevance` tag assigned strictly from the publication's studied **population, intervention, and clinical question** (never assigning `acute_CAT_treatment` merely because a paper discusses cancer or anticoagulation):

| Controlled Category | Scope Definition | Inventory Count (`67` total) |
|---|---|---|
| `acute_CAT_treatment` | Studies directly evaluating treatment of newly diagnosed / ongoing acute cancer-associated VTE (DOACs or LMWH/VKA comparators, meta-analyses, cohorts, site/CNS bleeding in CAT VTE). | **16** |
| `extended_CAT_treatment` | Studies evaluating extended anticoagulation or discontinuation risk **after** an initial >=3–6 month treatment period (`EVE`, `API-CAT` primary & secondary/protocol papers, `USCAT`, post-hoc >6m `Hokusai`, cessation meta-analysis). **Must not be conflated with initial acute CAT treatment.** | **9** |
| `CAT_primary_prophylaxis` | Ambulatory or systemic-therapy primary thromboprophylaxis RCTs, prophylaxis risk-score cohorts, and prophylaxis economic models (`Outside scope` for Topic 6 acute VTE treatment). | **5** |
| `general_VTE_treatment` | Non-cancer-specific general VTE Phase III RCTs, general VTE syntheses, and broad general-VTE clinical practice guidelines (`CHEST 2021`, `CHEST 2024 Compendium`). | **9** |
| `general_VTE_prophylaxis` | Studies exclusively evaluating non-cancer general VTE prophylaxis. | **0** |
| `CAT_guideline_or_consensus` | Cancer-associated thrombosis guidelines and Delphi expert consensus documents (`ASH 2021`, `ASCO 2020/2023`, `ESMO 2023`, `ITAC 2022`, `ISTH 2018`, `NCCN v2.2024`, `Bhave 2026`). | **8** |
| `regulatory_or_methodological` | Statutory/regulatory medical device and CDS software guidance (`CDSCO`, `U.S. FDA`). | **2** |
| `other` | Multi-phase educational chapters (`SRC-CH-001`), cancer VTE epidemiology/cost/oncogenic drug risk, mixed-indication registries (`TacDOAC` VTE+AF), injection-speed reviews, general DOAC GI/bariatric/obesity/DDI/food pharmacology, and health-economic models. | **18** |

- **Prophylaxis vs. Treatment:** Primary prophylaxis trials (`PROTECHT`, `AVERT`, `CASSINI`), ambulatory Khorana prophylaxis cohort (`SRC-WP1-006`), prophylaxis modeling (`SRC-WP1-047`), and Bhave 2026 Section B are strictly isolated from acute VTE treatment.
- **Secondary QC Requirements:** Every update must pass automated Python validation verifying `45` CSV columns, unique `source_id`s, `1`–`52` WP1 preservation, `evidence_relevance` controlled vocabulary compliance, `independent_trial` consistency with `source_type`/`parent_trial`, zero unqualified `Current` labels, `guidance_currency_status = not_applicable` and `methodology_status = not_applicable` on all `56` non-guidance rows, `full_text_access_date` populated **only** when `full_text_retrieved = Yes` (`2/67`), full-text status consistency against PubMed XML `<AbstractText>`, and exact reconciliation with report statistics.
