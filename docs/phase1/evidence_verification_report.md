# Evidence Verification Report (Phase 1 — Work Package 2, Evidence-Status Correction v0.6)

**Project:** Thrombosis Copilot  
**Pathway:** ASH Topic 6 — DOACs in cancer-associated thrombosis  
**Date Verified:** 2026-12-17  
**Inventory File:** [`data/evidence_inventory.csv`](../../data/evidence_inventory.csv) (`67` records, `45` columns)  
**Methodology:** [`docs/phase1/evidence_inventory_methodology.md`](evidence_inventory_methodology.md)  
**Clinical Approval Status:** **NOT clinically approved** (`2/67` complete main-article full texts reviewed; supplementary materials uninspected; awaiting full-text retrieval, formal evidence appraisal, clinical interpretation, and clinician sign-off).

---

## A. WP1 Reconciliation & Inventory Totals

| Reconciliation Metric | Count | Details |
|---|---|---|
| WP1 assigned primary chapter | **1** | `SRC-CH-001` — Desai & Jaglal (*Hematology Am Soc Hematol Educ Program* 2025; `PMID: 41347967`, `PMCID: PMC12891429`) |
| Original WP1 numbered references (`1`–`52`) | **52** | All 52 preserved verbatim under `SRC-WP1-001`–`SRC-WP1-052` |
| WP1 references matched to PubMed XML | **51** | Refs `1`–`22`, `24`–`52` (`bibliographic_status = Verified`) |
| WP1 partially verified (non-PubMed-indexed) | **1** | `SRC-WP1-023` (*Blood* 2018 conference abstract `10.1182/blood-2018-99-118808`) |
| Duplicated references inside WP1 `1`–`52` | **0** | Zero internal duplicates among WP1 refs `1`–`52` |
| Unresolved WP1 citations | **0** | All 52 accounted for (`Ref 23` linked to full RCT `SRC-ADD-006`) |
| Additional WP2 guidelines, consensus, & trial papers | **12** | `SRC-ADD-001`–`007` (guidelines + `ADAM-VTE 2020`), `SRC-ADD-008` (Bhave 2026 India Delphi consensus), `SRC-ADD-009`–`012` (`API-CAT` 2022–2026 publications) |
| Phase 0 regulatory documents | **2** | `SRC-REG-001` (CDSCO MDSW 2026), `SRC-REG-002` (US FDA CDS 2026) |
| **Total unique source records in CSV** | **67** | `1 + 52 + 12 + 2 = 67` (**QC mismatches: 0**) |

---

## B. Pathway-Specific `evidence_relevance` & Independent RCT Breakdown

### 1. All `67` Records by `evidence_relevance`

| `evidence_relevance` | Total Records | Independent RCTs (`independent_trial = Yes`) | Scope / Exact Source Breakdown |
|---|---:|---:|---|
| `acute_CAT_treatment` | **16** | **8** | `6` DOAC vs. LMWH acute/ongoing CAT RCTs (`SRC-WP1-022` `Caravaggio`, `SRC-ADD-006` `ADAM-VTE 2020`, `SRC-WP1-024` `CASTA-DIVA`, `SRC-WP1-025` `Hokusai VTE Cancer`, `SRC-WP1-026` `SELECT-D`, `SRC-WP1-027` `CANVAS`), `2` LMWH vs. VKA CAT RCTs (`SRC-WP1-010` `CATCH`, `SRC-WP1-012` `CLOT`), `1` Caravaggio post-hoc bleeding analysis (`SRC-WP1-031`), `1` ADAM-VTE abstract (`SRC-WP1-023`), `2` CAT meta-analyses (`SRC-WP1-011`, `028`), `4` CAT VTE treatment cohorts (`SRC-WP1-013`, `029`, `032`, `037`). |
| `extended_CAT_treatment` | **9** | **2** | `2` independent RCTs (`SRC-WP1-042` `EVE`, `SRC-WP1-043` `API-CAT`), `3` `API-CAT` 2026 secondary/post-hoc papers (`SRC-ADD-009`, `SRC-ADD-010`, `SRC-ADD-011`), `1` `API-CAT` protocol (`SRC-ADD-012`), `1` Hokusai 6–12 mo post-hoc analysis (`SRC-WP1-041` — *see Section C.2 uncertainty caveat*), `1` post-cessation recurrence meta-analysis (`SRC-WP1-039`), `1` `USCAT` >6 mo cohort (`SRC-WP1-040`). |
| `CAT_primary_prophylaxis` | **5** | **3** | `3` independent prophylaxis RCTs (`SRC-WP1-044` `PROTECHT`, `SRC-WP1-045` `AVERT`, `SRC-WP1-046` `CASSINI`), `1` ambulatory Khorana risk cohort (`SRC-WP1-006`), `1` prophylaxis cost-effectiveness model (`SRC-WP1-047`). (`Outside scope` for acute VTE treatment.) |
| `general_VTE_treatment` | **9** | **6** | `6` non-cancer-specific Phase III DOAC RCTs (`SRC-WP1-016`–`021`), `1` general-VTE DOAC vs. VKA pooled analysis (`SRC-WP1-015`), `2` general-VTE CHEST guidelines (`SRC-ADD-005`, `SRC-ADD-007`). |
| `general_VTE_prophylaxis` | **0** | **0** | Controlled category retained; `0` inventory records exclusively address non-cancer general VTE prophylaxis. |
| `CAT_guideline_or_consensus` | **8** | **0** | `7` CAT clinical guidelines (`SRC-WP1-034`, `035`, `036`, `SRC-ADD-001`–`004`) + `1` India Delphi expert consensus (`SRC-ADD-008`, Bhave et al. 2026). |
| `regulatory_or_methodological` | **2** | **0** | `SRC-REG-001` (CDSCO MDSW 2026), `SRC-REG-002` (U.S. FDA CDS 2026). |
| `other` | **18** | **0** | `SRC-CH-001` broad review, `7` cancer VTE epidemiology/cost/oncogenic drug studies (`SRC-WP1-001`–`004`, `007`–`009`), `TacDOAC` VTE+AF registry (`SRC-WP1-005`), injection technique (`SRC-WP1-014`), CAT cost-effectiveness (`SRC-WP1-030`), general DOAC GI/DDI/food/bariatric/obesity papers (`SRC-WP1-033`, `038`, `048`–`052`). |
| **Total** | **67** | **19** | `16 + 9 + 5 + 9 + 0 + 8 + 2 + 18 = 67` |

### 2. Clarified Independent RCT Breakdown & Trial-Publication Distinction
- **19 independent RCTs represented in the inventory across all `evidence_relevance` categories** — NOT the count directly applicable to acute CAT treatment:
  - `acute_CAT_treatment`: **`8`** independent RCTs (`6` DOAC vs. LMWH + `2` LMWH vs. VKA).
  - `extended_CAT_treatment`: **`2`** independent RCTs (`EVE`, `API-CAT`), strictly evaluating extended therapy after initial `>=6` months of anticoagulation.
  - `CAT_primary_prophylaxis`: **`3`** independent RCTs (`PROTECHT`, `AVERT`, `CASSINI` — outside scope for acute VTE treatment).
  - `general_VTE_treatment`: **`6`** independent RCTs (`AMPLIFY`, `EINSTEIN-DVT`, `Hokusai-VTE`, `EINSTEIN-PE`, `RE-COVER II`, `RE-COVER`).
- **Explicit separation across all `26` trial-related records (`19` independent + `7` secondary/related linked via `parent_trial`, preserving all source IDs):**
  - **Independent clinical trials (`independent_trial = Yes`):** **19**
  - **Primary trial reports:** **19** peer-reviewed primary reports corresponding 1-to-1 to the `19` independent trials (`SRC-WP1-010`, `012`, `016`–`022`, `024`–`027`, `042`–`046`, `SRC-ADD-006`).
  - **Secondary / post-hoc full-article analyses (`independent_trial = No`):** **4** (`SRC-WP1-031` Caravaggio site-specific bleeding, `SRC-WP1-041` Hokusai 6–12 mo post-hoc, `SRC-ADD-009` API-CAT 2026 bleeding predictors, `SRC-ADD-010` API-CAT 2026 post-trial investigator management).
  - **Protocol / design publications (`independent_trial = No`):** **1** (`SRC-ADD-012`, API-CAT rationale & protocol).
  - **Conference abstracts (`independent_trial = No`):** **1** (`SRC-WP1-023`, ADAM-VTE 2018 *Blood* abstract, superseded by `SRC-ADD-006`).
  - **Research letters & other secondary publications (`independent_trial = No`):** **1** (`SRC-ADD-011`, API-CAT *Circulation* 2026 recurrent-VTE prognosis letter, `metadata_only`). *(Note: `SRC-ADD-009`, `010`, `011`, `SRC-WP1-031`, and `041` share `source_type = RCT secondary/post-hoc analysis` [`5` rows] and are differentiated by `analysis_type`.)*

---

## C. Extended CAT Reconciliation (`9` Records) & `SRC-WP1-041` Verification

### 1. Reconciled Breakdown of All `9` `extended_CAT_treatment` Records

| Subcategory | Count | Exact `source_id`(s) | Notes |
|---|---:|---|---|
| **Independent Extended CAT RCTs** | **2** | `SRC-WP1-042` (`EVE`), `SRC-WP1-043` (`API-CAT`) | Re-randomized apixaban 2.5 vs. 5 mg BID after initial `>=6` months therapy; **not** direct evidence for initial acute VTE treatment. |
| **`API-CAT` Secondary / Post-Hoc Publications** | **3** | `SRC-ADD-009` (*Lancet Haematol* 2026), `SRC-ADD-010` (*EHJ CVP* 2026), `SRC-ADD-011` (*Circulation* 2026 Letter) | Linked to `API-CAT (SRC-WP1-043)`; `independent_trial = No`. |
| **`API-CAT` Protocol Publication** | **1** | `SRC-ADD-012` (*Thromb Haemost* 2022) | Prespecified NCT03692065 trial rationale & design; `independent_trial = No`. |
| **Hokusai VTE Cancer Post-Hoc Analysis** | **1** | `SRC-WP1-041` (*JTH* 2019) | 6-to-12-month follow-up analysis of `Hokusai VTE Cancer (SRC-WP1-025)`; `independent_trial = No` *(see C.2 below)*. |
| **Post-Cessation Recurrence Meta-Analysis** | **1** | `SRC-WP1-039` (*EClinicalMedicine* 2023) | VTE recurrence rates after discontinuing CAT anticoagulation (`PMC10507196`). |
| **`USCAT` Extended Observational Cohort** | **1** | `SRC-WP1-040` (*Cancers* 2020) | 432 CAT patients treated beyond 6 months in routine practice (`PMC7463918`). |
| **Total `extended_CAT_treatment`** | **9** | **`2 + 3 + 1 + 1 + 1 + 1 = 9`** | Matches `data/evidence_inventory.csv` identically (`0` discrepancies). |

### 2. Methodological Audit of `SRC-WP1-041` (*Hokusai VTE Cancer* 6–12 Month Post-Hoc Analysis)
- **Primary abstract inspected (`PMID: 31271705`, Di Nisio et al., *JTH* 2019):** Derived from `Hokusai VTE Cancer` (`SRC-WP1-025`), an acute-initiation 12-month RCT (`n=522` edoxaban vs. `n=524` dalteparin). `SRC-WP1-041` analyzed patients who remained on their initially assigned therapy **beyond 6 months (6–12 month window: `294/522` [`56%`] edoxaban vs. `273/524` [`52%`] dalteparin; median duration `318` vs. `211` days; primary composite `2.4%` vs. `2.2%`, unadjusted HR `1.05`)**.
- **Why `extended_CAT_treatment` currently holds it (`9` total):** Its explicit stated clinical question targets continuation outcomes **between 6 and 12 months (`beyond 6 months`)**, aligning topically with the `>6`-month duration boundary of `SRC-WP1-039`, `040`, `042`, and `043`.
- **Documented Methodological Uncertainty & Proposed Alternative Classification:** Unlike `EVE` and `API-CAT` (which re-randomized eligible patients *after* 6 months to reduced vs. full dose), `SRC-WP1-041` did **not** re-randomize at month 6, did not test an extended dose-reduction strategy, and selected a post-baseline survivor/adherent subset (breaking baseline randomization, hence `unadjusted HR 1.05`). Examining later follow-up (`6–12` months) in an acute-initiation RCT does not equate to a dedicated extended-phase trial. **Proposed alternative for WP7 clinician decision:** If strict extended-phase trial criteria govern retrieval filtering in WP4/RAG, reclassify `SRC-WP1-041` to **`acute_CAT_treatment`** as a late follow-up post-hoc sensitivity analysis co-located with parent trial `SRC-WP1-025` (analogous to `SRC-WP1-031` under `Caravaggio`), or retain it in `extended_CAT_treatment` solely as non-randomized continuation context below `EVE`/`API-CAT`.

---

## D. Clinician-Review Flagged Records (`37` of `67`): Reproducible Selection Criterion & Full List

### 1. Reproducible Selection Criterion & Scope of Review
- **Clarification:** Flagging a record as `clinician_review_required = Yes` does **not** imply that a clinician must approve every bibliographic citation as a standalone clinical recommendation. Clinician review is requested across **more than one governance function**:
  1. **Source relevance & scope gating** (determining whether `extended_CAT_treatment`, general-VTE `CHEST` guidelines, and pharmacology/GI/obesity `other` papers belong in Version 1).
  2. **Clinical interpretation of divergences & study limits** (resolving `Caravaggio` vs. `Hokusai`/`SELECT-D` GI bleeding, `EVE` vs. `API-CAT`, `Hokusai` 6–12 mo post-hoc `SRC-WP1-041`, `Bhave 2026` non-GRADE Delphi statements, `Carney` CNS ICH `037`).
  3. **Approval of downstream clinical policy** in WP4–WP7 when encoding rules, exclusions, and DDI boundaries.
- **Exact Rule Applied:** `Yes` (**37**) = ALL `CAT_guideline_or_consensus` (`8`), ALL `extended_CAT_treatment` (`9`), ALL active DOAC/safety `acute_CAT_treatment` (`10` — excluding superseded `011`/`023`, historical VKA-comparator RCTs `010`/`012`, and historical claims cohorts `013`/`029`), general-VTE guidelines with CAT sections in `general_VTE_treatment` (`2`: `CHEST 2021`, `CHEST 2024`), and selected clinical pharmacology/GI-surgery/obesity/overview `other` sources (`8`). Zero `CAT_primary_prophylaxis` (`0/5`) and zero `regulatory_or_methodological` (`0/2`) sources are flagged.

### 2. Exact Source ID Breakdown of All `37` Records

| `evidence_relevance` | Flagged Count / Category Total | Exact `clinician_review_required = Yes` `source_id`s | Excluded (`No`) & Why |
|---|---:|---|---|
| `acute_CAT_treatment` | **10 / 16** | `SRC-WP1-022`, `024`, `025`, `026`, `027`, `028`, `031`, `032`, `037`, `SRC-ADD-006` | `6` `No`: `010`, `012` (LMWH vs. VKA historical comparators); `011`, `023` (`Superseded`); `013`, `029` (2017/2018 claims persistence context). |
| `extended_CAT_treatment` | **9 / 9** | `SRC-WP1-039`, `040`, `041`, `042`, `043`, `SRC-ADD-009`, `SRC-ADD-010`, `SRC-ADD-011`, `SRC-ADD-012` | None (`0`). Needed for Version 1 extended-phase scoping & `EVE`/`API-CAT` interpretation. |
| `CAT_guideline_or_consensus` | **8 / 8** | `SRC-WP1-034`, `035`, `036`, `SRC-ADD-001`, `SRC-ADD-002`, `SRC-ADD-003`, `SRC-ADD-004`, `SRC-ADD-008` | None (`0`). Includes `SRC-WP1-034` (`Superseded` ASCO 2020) because `SRC-CH-001` cites it, requiring clinician confirmation of `SRC-ADD-002` replacement. |
| `general_VTE_treatment` | **2 / 9** | `SRC-ADD-005` (`CHEST 2021`), `SRC-ADD-007` (`CHEST 2024 Compendium`) | `7` `No`: `016`–`021` (non-cancer VTE RCTs) and `015` (general-VTE VKA pooled review). |
| `CAT_primary_prophylaxis` | **0 / 5** | *(none)* | `5` `No`: `006`, `044`–`047` (`Outside scope` / deferred Topic 5). |
| `regulatory_or_methodological` | **0 / 2** | *(none)* | `2` `No`: `SRC-REG-001`, `002` (regulatory/legal counsel review rather than clinician review). |
| `other` | **8 / 18** | `SRC-CH-001`, `SRC-WP1-005` (`TacDOAC`), `038` (DDI), `048` (ISTH obesity), `049`, `050`, `051` (bariatric/GI surgery), `052` (food PK) | `10` `No`: epidemiology/cost/anti-EGFR/ICI risk (`001`–`004`, `007`–`009`), injection speed (`014`), cost-effectiveness (`030`), general GI mechanism (`033`). |
| **Total** | **37 / 67** | **`10 + 9 + 8 + 2 + 0 + 0 + 8 = 37`** | `30` `No` (`37 + 30 = 67`). |

---

## E. Full-Text Lifecycle Verification & Before/After Audit (`67` total)

### Lifecycle Definitions Preserved
- **`full_text_located`:** A legitimate full-text endpoint with verifiable complete body (`<body` XML or non-stub static HTML, rejecting `21 KB` CloudPMC JS shells and paywalls) has been identified.
- **`full_text_retrieved`:** The actual readable full text/article body has been obtained and stored/extracted into readable project review form (distinct from transient HTTP/XML presence probes and distinct from formal appraisal).
- **`full_text_reviewed`:** A human or documented team reviewer has read the full text (still separate from formal risk-of-bias/GRADE appraisal).
- **`full_text_access_date` vs. `last_checked_date`:** `last_checked_date` (`2026-12-17` on all `67` rows) records when registry/URL availability was checked, whereas `full_text_access_date` is populated (`2026-12-17`) **only on the `2` complete primary/main articles actually retrieved (`full_text_retrieved = Yes`: `SRC-CH-001`, `SRC-ADD-008`)** and remains blank (`""`) on the `65` unretrieved records (correcting prior audits where `SRC-REG-001` targeted excerpts and `SRC-REG-002` landing-page extracts were counted under `full_text_retrieved = Yes` / `full_text_reviewed = Yes`).

### Granular Eight-Layer Evidence-Inspection Distinction (`67` total)
To eliminate conflation between targeted excerpt reading, main-article review, supplementary files, and clinical approval, the inventory strictly distinguishes:
1. **Full-text located (`18` `Yes` flag / `16` `full_text_located` status):** `18` records have `full_text_located = Yes` (`2` complete main articles reviewed + `16` located-only endpoints: `15` PMC probes and `SRC-REG-001` CDSCO PDF URL); `49` have `full_text_located = No`. *(Do not confuse the `16` `full_text_located` status count with the `18` `full_text_located=Yes` flag count.)*
2. **Complete full text retrieved (`2` `Yes` / `65` `No`):** Complete primary/main article obtained in readable form (`SRC-CH-001`, `SRC-ADD-008`). Does **not** include targeted PDF excerpts or landing pages.
3. **Complete main-article text reviewed (`2` `Yes` / `65` `No`):** `SRC-CH-001` (rendered `PMC12891429` HTML read twice in WP1) and `SRC-ADD-008` (CC BY 4.0 SpringerLink main-article HTML sections read in full).
4. **Targeted excerpts inspected (`1` record inside `full_text_located`):** `SRC-REG-001` (`CDSCO/MD/GD/MDSW/01/2026`: `~6.4 KB` targeted Tavily PDF query excerpts inspected in Phase 0; complete `62`-page PDF not downloaded or read end-to-end). Reclassified from `full_text_reviewed` (`4 → 2`) to `full_text_located`, with targeted excerpt notes preserved in `verification_notes`.
5. **Abstract (`41`) vs. landing-page (`1`) inspected (`41` `abstract_only` + `1` `landing_page_only`):** `41` records are paywalled PubMed `<AbstractText>` records (`abstract_only`), cleanly separated from **`1` `landing_page_only` record (`SRC-REG-002`)** (*U.S. FDA CDS Guidance Jan 2026*: `~1.2 KB` landing-page extract + Town Hall search snippets inspected; actual final guidance PDF never fetched, retrieved, or read; `located=No`, `retrieved=No`, `reviewed=No`, `full_text_access_date=""`).
6. **Supplementary material not reviewed (`SRC-ADD-008` & all unretrieved articles):** On `SRC-ADD-008` (Bhave 2026), main-article HTML was reviewed (`full_text_reviewed = Yes`), whereas `Supplementary Material 1` (`.docx`) was **not** downloaded or inspected.
7. **Evidence appraisal (`0/67` complete — Pending):** Formal risk-of-bias, power, and certainty appraisal remains pending (`WP3–WP6`).
8. **Clinician approval (`0/67` complete — Pending):** Clinician sign-off on included sources, rules, and hierarchy remains pending (`WP7`).

### Treatment of the `14` PMC XML Records + `1` Static PMC HTML Record (`SRC-WP1-014`)
During WP2 verification, Python scripts (`check_pmc_bodies.py`, `verify_corrections.py`) queried `efetch.fcgi?db=pmc` and `pmc.ncbi.nlm.nih.gov/articles/PMC6486131/` transiently in memory **solely to verify non-stub XML `<body` (`10,275–59,011` chars across `14` records) and static HTML section presence (`245,183` chars for `PMC6486131`)**. Because no readable full texts were saved, extracted, or read into WP2 notes, classifying them as `full_text_located` (`located=Yes, retrieved=No, reviewed=No`) remains strictly accurate before and after this consistency audit (`verification_notes` clarified accordingly).

| `full_text_status` | Prior Count (`v0.5`) | Corrected Count (`v0.6`) | `located` | `retrieved` | `reviewed` | Basis / Exact Records |
|---|---:|---:|---|---|---|---|
| `full_text_reviewed` | **2** | **2** | `Yes` (`2`) | `Yes` (`2`) | `Yes` (`2`) | `SRC-CH-001` (`PMC12891429` rendered HTML), `SRC-ADD-008` (Bhave 2026 CC BY 4.0 main-article HTML only; `Supplementary Material 1` `.docx` not reviewed). |
| `full_text_retrieved` *(only)* | **0** | **0** | — | — | — | None extracted without review. |
| `full_text_located` | **16** | **16** | `Yes` (`16`) | `No` (`16`) | `No` (`16`) | `14` open PMC XML + `1` static PMC HTML (`SRC-WP1-014`) transient probes + **`1` `SRC-REG-001`** (`CDSCO` 62-page PDF URL verified with `~6.4 KB` targeted Tavily excerpts only; full PDF unretrieved). *(Distinct from the `18` `full_text_located=Yes` flag count, which also includes the `2` `full_text_reviewed` rows.)* |
| `abstract_only` | **42** | **41** | `No` (`41`) | `No` (`41`) | `No` (`41`) | `41` paywalled PubMed `<AbstractText>` records. |
| `landing_page_only` | **0** | **1** | `No` (`1`) | `No` (`1`) | `No` (`1`) | **`SRC-REG-002`** (`FDA CDS Jan 2026` landing-page `~1.2 KB` extract & Town Hall search snippets inspected; actual final guidance PDF never fetched/retrieved or read). |
| `restricted` | **4** | **4** | `No` (`4`) | `No` (`4`) | `No` (`4`) | `3` CloudPMC JS shell / XML restricted (`SRC-WP1-027`, `038`, `SRC-ADD-001`) + `1` `HTTP 403` (`SRC-ADD-003`). |
| `metadata_only` | **2** | **2** | `No` (`2`) | `No` (`2`) | `No` (`2`) | PubMed `ABS:False`, paywalled (`SRC-WP1-035`, `SRC-ADD-011`). |
| `unavailable` | **1** | **1** | `No` (`1`) | `No` (`1`) | `No` (`1`) | `SRC-WP1-023` (ADAM-VTE 2018 conference abstract). |
| **Total** | **67** | **67** | **`18` Yes / `49` No** | **`2` Yes / `65` No** | **`2` Yes / `65` No** | Mutually exclusive distribution sums to `67`; `SRC-REG-002` cleanly separated from `abstract_only` as `landing_page_only`; `full_text_access_date` populated strictly on the `2` `retrieved=Yes` rows (`65` blank). |

---

## F. Guidance Currency Separation, Taxonomy, & Methodology Traceability (`guidance_currency_status`, `source_successor_status`, `methodology_status`)

Legacy `current_status` has been **renamed to `source_successor_status`** and `guideline_currency_status` has been **renamed to `guidance_currency_status`** to reflect the true heterogeneity of the `11` tracked guidance/consensus documents (`9` formal CAT/general-VTE clinical practice guidelines + `1` non-CAT-specific ISTH SSC obesity communication `SRC-WP1-048` + `1` India-specific Delphi consensus `SRC-ADD-008`), without falsely equating Delphi consensus or SSC guidance communications with formal national/international guidelines. Three explicit methodology traceability columns (`methodology_status`, `methodology_notes`, `methodology_source_section`) have also been added directly to `data/evidence_inventory.csv`.

### 1. Exact Values & Counts Across Both Currency-Related Fields (`67` total each)

| Field | Field Value | Count | Applies To |
|---|---|---:|---|
| **`guidance_currency_status`** | `Latest verified in inventory (as of 2026-12-17)` | **7** | Formal CAT/VTE guidelines (`ASH 2021`, `ASCO 2023`, `ESMO 2023`, `ITAC 2022`, `CHEST 2024 Compendium`), non-CAT SSC guidance (`ISTH SSC 2021 Obesity`, `SRC-WP1-048`), and India Delphi expert consensus (`Bhave 2026`, `SRC-ADD-008`). *Does not claim guaranteed global currency.* |
| **`guidance_currency_status`** | `Potentially superseded` | **2** | `SRC-WP1-036` (`NCCN v2.2024` vs. login-gated `2025`/`v1.2026`), `SRC-ADD-005` (`CHEST 2021` consolidated into `CHEST 2024`). |
| **`guidance_currency_status`** | `Superseded` | **1** | `SRC-WP1-034` (`ASCO 2020`, formally superseded by `SRC-ADD-002`). |
| **`guidance_currency_status`** | `Unverified` | **1** | `SRC-WP1-035` (`ISTH SSC 2018` CAT DOAC guidance). |
| **`guidance_currency_status`** | `not_applicable` | **56** | All `56` non-guidance/non-consensus records (`RCT`s, secondary analyses, protocols, observational studies, systematic/narrative reviews, economics, regulatory docs). |
| **`source_successor_status`** | `No formal successor identified (non-guideline)` | **42** | Non-guideline primary trials, secondary trial analyses, protocols, recent reviews/cohorts, and 2026 CDSCO/FDA documents. |
| **`source_successor_status`** | `Potentially dated (non-guideline)` | **11** | Older pre-DOAC/pre-2019 epidemiology, claims persistence cohorts, and reviews (`SRC-WP1-001`–`003`, `006`, `007`, `009`, `013`, `029`, `033`, `038`, `051`). |
| **`source_successor_status`** | `Superseded (non-guideline)` | **3** | `SRC-WP1-023` (conference abstract → `SRC-ADD-006`), `SRC-WP1-011`, `015` (older meta-analyses → `SRC-WP1-028`). |
| **`source_successor_status`** | `Tracked via guidance_currency_status` | **11** | All `9` formal guidelines + `1` non-CAT SSC communication + `1` Delphi consensus (`eliminates legacy current_status duplication`). |

*(Literal `"Current"` count across BOTH currency-related fields: **`0`**.)*

### 2. Methodology Traceability Across All `11` Guidance/Consensus Documents (`methodology_status` Counts: `verified = 1`, `abstract_only = 8`, `unknown = 2`, `not_applicable = 56`)
*(Note: `methodology_status = verified` confirms only that the study's reported methodology description was verified from the identified source section; it does **not** constitute evidence appraisal or clinician approval of recommendations.)*

| `source_id` | Taxonomy Class | `methodology_status` | `methodology_source_section` | Verified Observations (Without Title Inference) |
|---|---|---|---|---|
| `SRC-ADD-008` | India Delphi consensus | `verified` | `Materials and Methods (SpringerLink CC BY 4.0 full text)` | 3-phase ACCORD/CREDES-aligned Delphi consensus (`24/50` HCPs; non-GRADE; unregistered; `Supplementary Material 1` `.docx` not reviewed; not appraised/approved). |
| `SRC-ADD-001` | Formal CAT guideline (`ASH 2021`) | `abstract_only` | `PubMed Abstract (PMID 33570602)` | Abstract reports GRADE approach + systematic reviews across 34 questions; full Methods paywalled (`restricted`). |
| `SRC-ADD-002` | Formal CAT guideline (`ASCO 2023`) | `abstract_only` | `PubMed Abstract (PMID 37075273)` | Abstract reports signals approach + RCT systematic review (Nov 2018–Jun 2022) + evidence quality/strength ratings; full Methods unread. |
| `SRC-ADD-004` | Formal CAT guideline (`ITAC 2022`) | `abstract_only` | `PubMed Abstract (PMID 35772465)` | Abstract reports literature search to Jan 2022 + `grade 1A/1B` notations; formal underlying system awaits `PMC9236567` full-text review. |
| `SRC-ADD-005` | Formal VTE guideline (`CHEST 2021`) | `abstract_only` | `PubMed Abstract (PMID 34352278)` | Abstract explicitly states **GRADE** methodology across 17 PICO questions / 29 statements; full Methods paywalled. |
| `SRC-ADD-007` | Formal VTE compendium (`CHEST 2024`) | `abstract_only` | `PubMed Abstract (PMID 38458430)` | Abstract reports modified Delphi + modified GRADE format; full Methods paywalled. |
| `SRC-WP1-034` | Formal CAT guideline (`ASCO 2020`) | `abstract_only` | `PubMed Abstract (PMID 31381464)` | Abstract reports ASCO Expert Panel systematic review (`2014–2018`); grading labels not stated in abstract (`full Methods unread`). |
| `SRC-WP1-036` | Formal CAT guideline (`NCCN v2.2024`) | `abstract_only` | `PubMed Abstract (PMID 39236759)` | Abstract describes NCCN panel overview; exact Category of Evidence/Consensus rules not detailed in abstract (`login-gated`). |
| `SRC-WP1-048` | Non-CAT SSC guidance (`ISTH 2021`) | `abstract_only` | `PubMed Abstract (PMID 34259389)` | Abstract reports subcommittee review of trials/meta-analyses/PK; formal grading framework not stated in abstract (`other` obesity scope). |
| `SRC-ADD-003` | Formal CAT guideline (`ESMO 2023`) | `unknown` | `PubMed metadata record only (PMID 36638869)` | PubMed `ABS:False`; full text `restricted` (`HTTP 403`). |
| `SRC-WP1-035` | Formal CAT guidance (`ISTH 2018`) | `unknown` | `PubMed metadata record only (PMID 30027649)` | PubMed `ABS:False`; full text behind publisher paywall. |

---

## G. India-Specific Delphi Consensus Discrepancy Preserved (`SRC-ADD-008`)

- **Citation:** Bhave A, John MJ, Joseph L, Nair V, Seth T, Apte S, et al. *"Consensus Statement on the Management of Cancer-Associated Thrombosis (CAT) in India: A Delphi-Based Study."* *Indian J Hematol Blood Transfus*, **19 November 2026**, DOI [`10.1007/s12288-026-02635-w`](https://link.springer.com/article/10.1007/s12288-026-02635-w) (`CC BY 4.0`; `full_text_reviewed = Yes` for main-article HTML; `Supplementary Material 1` `.docx` not downloaded or inspected).
- **Classification & Guardrails:** Classified strictly as **`Delphi consensus statement`** — **not** a formal national clinical practice guideline, non-GRADE, protocol unregistered, literature search `2012–2025`, `24` responding experts of `50` invited (`10` hematologists), CAHO funding, and `11`-panelist Pfizer India FMV honoraria disclosures. Prophylaxis (Section B) remains separated from acute/extended CAT treatment (Sections C–G).
- **Un-reconciled Numerical Discrepancy Preserved Verbatim:**
  - **Abstract:** States consensus was defined as `>=80%` agreement and reports **`29 of 32 statements (90.6%)`** achieved consensus.
  - **Results (with Methods 4-tier thresholds: `>=80%` strong, `70–79%` moderate requiring refinement, `50–69%` unresolved, `<50%` none):** Reports **`28/32` (`87.5%`)** reached **strong consensus** (`>=80%`), **`1/32`** reached **moderate agreement** (`79%` for post-surgical prophylaxis duration in Section B, falling below the `>=80%` threshold), and **`3/32`** (`C3` `47.5%`, `D3` `47%`, `E4` `47.5%`) did not achieve consensus. Both reported figures (`29/32` in Abstract vs. `28 + 1 + 3` in Results) and the Round 1 (`12`) / Round 2 (`12`) vs. `n=24` participant wording ambiguity are retained un-reconciled.

---

## H. Stage-by-Stage Completion Status

| Work Stage | Status | Basis |
|---|---|---|
| **Inventory structure** | **Complete** | `45`-column UTF-8 CSV (`67` records), all `52` WP1 references & IDs preserved, `0` QC mismatches. |
| **Bibliographic reconciliation** | **Complete** | `66` Verified against primary registries + `1` Partially verified unindexed conference abstract (`Ref 23`). |
| **Full-text retrieval** | **Incomplete** | `2` complete main-article texts retrieved & reviewed (`SRC-CH-001`, `SRC-ADD-008` excl. `Supplementary Material 1`); `16` located-only (`15` PMC probes + `SRC-REG-001` targeted ~6.4 KB PDF excerpts); `41` `abstract_only` (PubMed abstracts); `1` `landing_page_only` (`SRC-REG-002` FDA landing-page extract/search snippets, final PDF unretrieved); `7` restricted/metadata-only/unavailable (`4+2+1`). |
| **Full-text appraisal** | **Pending** | Methodological & clinical appraisal deferred to WP3–WP6 after readable full-text extraction. |
| **Clinical interpretation** | **Pending** | Adjudication of trial/guideline/Delphi divergences & `SRC-WP1-041` classification deferred to WP3–WP7. |
| **Clinician approval** | **Pending** | `37` clinician-review-flagged records await downstream WP4–WP7 scope/interpretation/policy review. |

---

## I. Change-Control & External Helper-Script Provenance

- **External helper-script history (prior `v0.4` pass):** During the earlier `v0.4` pass, two external helper scripts stored **outside the repository** in the local conversation artifact scratch directory (`build_inventory.py` and `qc_check.py`) were modified to regenerate and validate `data/evidence_inventory.csv`. They were not part of the four-file repository deliverable set and were **not** modified during either the `v0.5` or `v0.6` correction pass.
- **Git baseline caveat:** Because the repository's `master` branch has **zero commits (`fatal: your current branch 'master' does not have any commits yet`)**, `git status --short -uall` marks all repository files as untracked (`??`) and `git diff` returns empty output with no baseline commit to compare against. Change control in this pass is verified via direct file inspection, CSV validation, and workspace timestamps rather than `git diff`.
