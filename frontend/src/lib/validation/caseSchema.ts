import type {
  ActiveBleedingStatus,
  AdultScopeStatus,
  AnticoagulationExposureStatus,
  CancerActivityStatus,
  CancerDiagnosisStatus,
  CancerPrimarySite,
  CandidateAgentQuery,
  ClinicalQuestionType,
  ConcurrentArterialOrAfOverlap,
  DerivationMode,
  ExternalRiskScoreName,
  FieldState,
  GiGuInvolvement,
  HepaticFunctionStatus,
  InputSourceType,
  IntracranialMalignancyStatus,
  MalignancyCategory,
  MechanicalValveStatus,
  MedicationListCompleteness,
  PregnancyValue,
  SuspectedIchStatus,
  SyntheticCaseRequest,
  TreatmentPhase,
  TriStateField,
  VteAnatomicalCategory,
  VteDiagnosisStatus,
  VteEventContext,
  VtePresentationMode,
} from "../../types/api";

export type ClinicalFieldName = Exclude<
  keyof SyntheticCaseRequest,
  "synthetic_case_id" | "synthetic_data_attestation" | "schema_version" | "case_provenance"
>;

export type FormSectionId =
  | "case_context"
  | "cancer_context"
  | "thrombosis_bleeding"
  | "patient_characteristics"
  | "laboratory_renal_hepatic"
  | "medications";

export type FormTriState = FieldState | "omitted";

export interface SelectOption<T extends string = string> {
  value: T;
  label: string;
}

export interface ClinicalFieldMeta {
  name: ClinicalFieldName;
  section: FormSectionId;
  label: string;
  requiredInSchema: boolean;
  isCoreSafetyGate: boolean;
  allowNotApplicable: boolean;
  kind: "enum" | "number" | "integer" | "string_list";
  unit?: string;
  min?: number;
  max?: number;
  exclusiveMin?: number;
  hint: string;
  options?: SelectOption[];
}

export interface FormSectionMeta {
  id: FormSectionId;
  title: string;
  description: string;
}

export const FORM_SECTIONS: readonly FormSectionMeta[] = [
  {
    id: "case_context",
    title: "Case Context",
    description:
      "Synthetic case identifier, synthetic-data attestation, clinical question framing, and overlap flags.",
  },
  {
    id: "cancer_context",
    title: "Cancer Context",
    description:
      "Malignancy diagnosis, activity state, category, anatomical site, GI/GU involvement, and CNS status.",
  },
  {
    id: "thrombosis_bleeding",
    title: "Thrombosis & Bleeding",
    description:
      "VTE diagnostic confirmation, event context, site, active bleeding, and intracranial haemorrhage status.",
  },
  {
    id: "patient_characteristics",
    title: "Patient Characteristics",
    description:
      "Age, explicit pregnancy applicability state, and prosthetic valve status.",
  },
  {
    id: "laboratory_renal_hepatic",
    title: "Labs, Renal & Hepatic",
    description:
      "Platelet count, renal markers with canonical units, and baseline hepatic impairment documentation.",
  },
  {
    id: "medications",
    title: "Medications & Exposure",
    description:
      "Current anticoagulation status, candidate agent query context, concurrent medications, and reconciliation completeness.",
  },
] as const;

export const CLINICAL_FIELD_DEFINITIONS: readonly ClinicalFieldMeta[] = [
  {
    name: "clinical_question_type",
    section: "case_context",
    label: "Clinical Question Type",
    requiredInSchema: true,
    isCoreSafetyGate: true,
    allowNotApplicable: false,
    kind: "enum",
    hint: "Primary pathway question. Primary prophylaxis, non-VTE, or other deferred topics trigger provisional out-of-scope refusal.",
    options: [
      { value: "acute_vte_treatment", label: "Acute VTE treatment" },
      { value: "extended_vte_treatment", label: "Extended VTE treatment" },
      { value: "primary_prophylaxis", label: "Primary prophylaxis (outside acute Topic 6)" },
      { value: "non_vte_indication", label: "Non-VTE indication" },
      { value: "other_deferred_topic", label: "Other deferred topic" },
    ] satisfies SelectOption<ClinicalQuestionType>[],
  },
  {
    name: "adult_scope_status",
    section: "case_context",
    label: "Adult Scope Status",
    requiredInSchema: true,
    isCoreSafetyGate: true,
    allowNotApplicable: false,
    kind: "enum",
    hint: "Provisional pathway boundary. Paediatric candidates exit adult Topic 6 scope.",
    options: [
      { value: "adult_candidate", label: "Adult candidate" },
      { value: "paediatric_candidate", label: "Paediatric candidate (out of adult scope)" },
    ] satisfies SelectOption<AdultScopeStatus>[],
  },
  {
    name: "treatment_phase",
    section: "case_context",
    label: "Treatment Phase",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: true,
    kind: "enum",
    hint: "Target VTE phase when known; must not contradict clinical question type.",
    options: [
      { value: "acute", label: "Acute" },
      { value: "extended", label: "Extended" },
    ] satisfies SelectOption<TreatmentPhase>[],
  },
  {
    name: "concurrent_arterial_or_af_overlap",
    section: "case_context",
    label: "Concurrent Arterial or AF Overlap",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: false,
    kind: "enum",
    hint: "Presence of atrial fibrillation or Topic 2 arterial disease triggers clinician review scope status.",
    options: [
      { value: "none_known", label: "None known" },
      { value: "atrial_fibrillation", label: "Atrial fibrillation" },
      { value: "arterial_disease_topic2", label: "Arterial disease (Topic 2 overlap)" },
      { value: "both_af_and_arterial", label: "Both AF and arterial disease" },
    ] satisfies SelectOption<ConcurrentArterialOrAfOverlap>[],
  },
  {
    name: "external_risk_score_supplied",
    section: "case_context",
    label: "External Risk Score Supplied",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: true,
    kind: "enum",
    hint: "External scores (Khorana, Caprini, Rogers, HAS-BLED, CHA2DS2-VASc) are flagged non-applicable to acute CAT decision rules.",
    options: [
      { value: "none_supplied", label: "None supplied" },
      { value: "khorana", label: "Khorana" },
      { value: "caprini", label: "Caprini" },
      { value: "rogers", label: "Rogers" },
      { value: "has_bled", label: "HAS-BLED" },
      { value: "cha2ds2_vasc", label: "CHA2DS2-VASc" },
    ] satisfies SelectOption<ExternalRiskScoreName>[],
  },
  {
    name: "cancer_diagnosis_status",
    section: "cancer_context",
    label: "Cancer Diagnosis Status",
    requiredInSchema: true,
    isCoreSafetyGate: true,
    allowNotApplicable: false,
    kind: "enum",
    hint: "Confirmed, suspected pending workup (insufficient data), or absent (out of scope).",
    options: [
      { value: "confirmed", label: "Confirmed malignancy" },
      { value: "suspected_pending_workup", label: "Suspected (pending workup)" },
      { value: "absent", label: "Absent" },
    ] satisfies SelectOption<CancerDiagnosisStatus>[],
  },
  {
    name: "cancer_activity_status",
    section: "cancer_context",
    label: "Cancer Activity Status",
    requiredInSchema: false,
    isCoreSafetyGate: true,
    allowNotApplicable: true,
    kind: "enum",
    hint: "Core Safety Gate: omitting, marking unknown, or setting uncertain_workup blocks downstream execution (insufficient_data). Not applicable is disallowed when cancer diagnosis is confirmed.",
    options: [
      { value: "active", label: "Active" },
      { value: "recurrent_or_metastatic", label: "Recurrent or metastatic" },
      { value: "remission_history", label: "Remission history (provisional exclusion)" },
      { value: "uncertain_workup", label: "Uncertain workup" },
    ] satisfies SelectOption<CancerActivityStatus>[],
  },
  {
    name: "malignancy_category",
    section: "cancer_context",
    label: "Malignancy Category",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: true,
    kind: "enum",
    hint: "Haematologic malignancies trigger clinician adjudication due to deferred Topic 4 overlap. Not applicable is disallowed when cancer diagnosis is confirmed.",
    options: [
      { value: "solid_tumour", label: "Solid tumour" },
      { value: "haematologic_malignancy", label: "Haematologic malignancy" },
      { value: "both_solid_and_haematologic", label: "Both solid and haematologic" },
    ] satisfies SelectOption<MalignancyCategory>[],
  },
  {
    name: "cancer_primary_site",
    section: "cancer_context",
    label: "Cancer Primary Site",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: true,
    kind: "enum",
    hint: "Primary anatomical site when documented.",
    options: [
      { value: "colorectal", label: "Colorectal" },
      { value: "upper_gi", label: "Upper GI" },
      { value: "hepatobiliary_pancreatic", label: "Hepatobiliary / pancreatic" },
      { value: "genitourinary", label: "Genitourinary" },
      { value: "lung_respiratory", label: "Lung / respiratory" },
      { value: "cns_primary", label: "CNS primary" },
      { value: "breast", label: "Breast" },
      { value: "gynaecologic", label: "Gynaecologic" },
      { value: "haematologic", label: "Haematologic" },
      { value: "other_solid", label: "Other solid tumour" },
    ] satisfies SelectOption<CancerPrimarySite>[],
  },
  {
    name: "gi_gu_involvement",
    section: "cancer_context",
    label: "GI / GU Luminal Involvement",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: true,
    kind: "enum",
    hint: "Luminal mucosal or resection context recorded for future evidence-grounded review.",
    options: [
      { value: "none_known", label: "None known" },
      { value: "intact_luminal_upper_gi", label: "Intact luminal upper GI" },
      { value: "intact_luminal_colorectal", label: "Intact luminal colorectal" },
      { value: "resected_gi_tumour", label: "Resected GI tumour" },
      { value: "intact_urothelial_gu", label: "Intact urothelial GU" },
      { value: "resected_gu_tumour", label: "Resected GU tumour" },
      { value: "other_gi_gu", label: "Other GI / GU involvement" },
    ] satisfies SelectOption<GiGuInvolvement>[],
  },
  {
    name: "intracranial_malignancy_status",
    section: "cancer_context",
    label: "Intracranial Malignancy Status",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: true,
    kind: "enum",
    hint: "Separate from acute intracranial haemorrhage. Not applicable is disallowed when cancer diagnosis is confirmed.",
    options: [
      { value: "none_known", label: "None known" },
      { value: "primary_cns_tumour", label: "Primary CNS tumour" },
      { value: "brain_metastases", label: "Brain metastases" },
      { value: "both_or_other_cns", label: "Both or other CNS involvement" },
    ] satisfies SelectOption<IntracranialMalignancyStatus>[],
  },
  {
    name: "vte_diagnosis_status",
    section: "thrombosis_bleeding",
    label: "VTE Diagnosis Status",
    requiredInSchema: true,
    isCoreSafetyGate: true,
    allowNotApplicable: false,
    kind: "enum",
    hint: "Objectively confirmed, suspected pending imaging (insufficient data), or absent (out of scope).",
    options: [
      { value: "objectively_confirmed", label: "Objectively confirmed" },
      { value: "suspected_pending_imaging", label: "Suspected (pending imaging)" },
      { value: "absent", label: "Absent" },
    ] satisfies SelectOption<VteDiagnosisStatus>[],
  },
  {
    name: "vte_event_context",
    section: "thrombosis_bleeding",
    label: "VTE Event Context",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: true,
    kind: "enum",
    hint: "Timing and prior-therapy context. Not applicable is disallowed when VTE is objectively confirmed.",
    options: [
      { value: "acute_initial", label: "Acute initial" },
      { value: "extended_followup", label: "Extended follow-up" },
      { value: "recurrent_off_therapy", label: "Recurrent off therapy" },
      { value: "breakthrough_on_therapy", label: "Breakthrough on therapy" },
      { value: "primary_prophylaxis_only", label: "Primary prophylaxis only" },
    ] satisfies SelectOption<VteEventContext>[],
  },
  {
    name: "vte_anatomical_category",
    section: "thrombosis_bleeding",
    label: "VTE Anatomical Category",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: true,
    kind: "enum",
    hint: "Anatomical thrombosis category. Not applicable is disallowed when VTE is objectively confirmed.",
    options: [
      { value: "proximal_dvt", label: "Proximal DVT" },
      { value: "distal_dvt", label: "Distal DVT" },
      { value: "pe_lobar_or_segmental", label: "PE (lobar or segmental)" },
      { value: "pe_isolated_subsegmental", label: "PE (isolated subsegmental)" },
      { value: "upper_extremity_dvt", label: "Upper extremity DVT" },
      { value: "splanchnic_or_unusual_site", label: "Splanchnic or unusual site" },
      { value: "multiple_sites", label: "Multiple sites" },
      { value: "other", label: "Other" },
    ] satisfies SelectOption<VteAnatomicalCategory>[],
  },
  {
    name: "vte_presentation_mode",
    section: "thrombosis_bleeding",
    label: "VTE Presentation Mode",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: true,
    kind: "enum",
    hint: "Symptomatic vs incidental detection. Not applicable is disallowed when VTE is objectively confirmed.",
    options: [
      { value: "symptomatic", label: "Symptomatic" },
      { value: "incidental", label: "Incidental" },
    ] satisfies SelectOption<VtePresentationMode>[],
  },
  {
    name: "days_since_index_vte",
    section: "thrombosis_bleeding",
    label: "Days Since Index VTE",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: true,
    kind: "integer",
    unit: "days",
    min: 0,
    hint: "Non-negative whole number of days elapsed since index VTE diagnosis.",
  },
  {
    name: "active_bleeding_status",
    section: "thrombosis_bleeding",
    label: "Active Bleeding Status",
    requiredInSchema: true,
    isCoreSafetyGate: true,
    allowNotApplicable: false,
    kind: "enum",
    hint: "Core Safety Gate: unknown is never coerced to absent and blocks downstream evaluation.",
    options: [
      { value: "absent", label: "Absent" },
      { value: "active_or_suspected", label: "Active or suspected" },
    ] satisfies SelectOption<ActiveBleedingStatus>[],
  },
  {
    name: "suspected_intracranial_haemorrhage",
    section: "thrombosis_bleeding",
    label: "Suspected Intracranial Haemorrhage",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: false,
    kind: "enum",
    hint: "Must not conflict with active_bleeding_status='absent'.",
    options: [
      { value: "absent", label: "Absent" },
      { value: "recent_history", label: "Recent history" },
      { value: "active_or_suspected", label: "Active or suspected" },
    ] satisfies SelectOption<SuspectedIchStatus>[],
  },
  {
    name: "age_years",
    section: "patient_characteristics",
    label: "Age",
    requiredInSchema: true,
    isCoreSafetyGate: false,
    allowNotApplicable: false,
    kind: "number",
    unit: "years",
    min: 0,
    max: 120,
    hint: "Finite number between 0.0 and 120.0 years (structural sanity check only).",
  },
  {
    name: "pregnancy_status",
    section: "patient_characteristics",
    label: "Pregnancy Status",
    requiredInSchema: true,
    isCoreSafetyGate: true,
    allowNotApplicable: true,
    kind: "enum",
    hint: "Core Safety Gate: permits explicit 'not_applicable' state, which is never inferred from demographic labels.",
    options: [
      { value: "not_pregnant", label: "Not pregnant" },
      { value: "pregnant", label: "Pregnant" },
    ] satisfies SelectOption<PregnancyValue>[],
  },
  {
    name: "mechanical_heart_valve_status",
    section: "patient_characteristics",
    label: "Mechanical Heart Valve Status",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: false,
    kind: "enum",
    hint: "Explicit prosthetic valve status.",
    options: [
      { value: "no_prosthetic_valve", label: "No prosthetic valve" },
      { value: "bioprosthetic_only", label: "Bioprosthetic valve only" },
      { value: "mechanical_valve_present", label: "Mechanical valve present" },
    ] satisfies SelectOption<MechanicalValveStatus>[],
  },
  {
    name: "platelet_count_10e9_per_l",
    section: "laboratory_renal_hepatic",
    label: "Platelet Count",
    requiredInSchema: true,
    isCoreSafetyGate: true,
    allowNotApplicable: false,
    kind: "number",
    unit: "10^9/L",
    min: 0,
    max: 2000,
    hint: "Core Safety Gate: finite value 0.0–2000.0 x 10^9/L. Unknown platelet count blocks evaluation.",
  },
  {
    name: "serum_creatinine_mg_dl",
    section: "laboratory_renal_hepatic",
    label: "Serum Creatinine",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: false,
    kind: "number",
    unit: "mg/dL",
    exclusiveMin: 0,
    max: 30,
    hint: "Finite value > 0.0 and <= 30.0 mg/dL. No automated renal dosing calculation is performed.",
  },
  {
    name: "creatinine_clearance_ml_min",
    section: "laboratory_renal_hepatic",
    label: "Creatinine Clearance",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: false,
    kind: "number",
    unit: "mL/min",
    exclusiveMin: 0,
    max: 300,
    hint: "Finite value > 0.0 and <= 300.0 mL/min when supplied directly.",
  },
  {
    name: "hepatic_function_status",
    section: "laboratory_renal_hepatic",
    label: "Hepatic Function Status",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: false,
    kind: "enum",
    hint: "Marking an optional field unknown preserves explicit uncertainty and yields 'degraded' disposition.",
    options: [
      { value: "no_known_hepatic_impairment", label: "No known hepatic impairment" },
      { value: "known_hepatic_impairment", label: "Known hepatic impairment" },
    ] satisfies SelectOption<HepaticFunctionStatus>[],
  },
  {
    name: "currently_receiving_anticoagulation",
    section: "medications",
    label: "Currently Receiving Anticoagulation",
    requiredInSchema: true,
    isCoreSafetyGate: true,
    allowNotApplicable: false,
    kind: "enum",
    hint: "Core Safety Gate: ongoing anticoagulation exposure status at presentation.",
    options: [
      { value: "no", label: "No" },
      { value: "yes_therapeutic", label: "Yes — therapeutic intensity" },
      { value: "yes_prophylactic", label: "Yes — prophylactic intensity" },
      { value: "yes_uncertain_intensity", label: "Yes — uncertain intensity" },
    ] satisfies SelectOption<AnticoagulationExposureStatus>[],
  },
  {
    name: "queried_or_candidate_agent",
    section: "medications",
    label: "Queried or Candidate Agent",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: true,
    kind: "enum",
    hint: "Contextual query term used for evidence retrieval; never emits prescribing authorization.",
    options: [
      { value: "apixaban", label: "Apixaban" },
      { value: "edoxaban", label: "Edoxaban" },
      { value: "rivaroxaban", label: "Rivaroxaban" },
      { value: "dabigatran", label: "Dabigatran" },
      { value: "lmwh", label: "LMWH" },
      { value: "unspecified", label: "Unspecified" },
    ] satisfies SelectOption<CandidateAgentQuery>[],
  },
  {
    name: "concurrent_medications",
    section: "medications",
    label: "Concurrent Medications",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: false,
    kind: "string_list",
    hint: "Non-empty synthetic medication names. An empty list ([]) requires Medication List Completeness = confirmed_complete.",
  },
  {
    name: "medication_list_completeness",
    section: "medications",
    label: "Medication List Completeness",
    requiredInSchema: false,
    isCoreSafetyGate: false,
    allowNotApplicable: false,
    kind: "enum",
    hint: "Required to be 'confirmed_complete' when Concurrent Medications is supplied as an empty array.",
    options: [
      { value: "confirmed_complete", label: "Confirmed complete" },
      { value: "partial_or_unverified", label: "Partial or unverified" },
      { value: "undocumented", label: "Undocumented" },
    ] satisfies SelectOption<MedicationListCompleteness>[],
  },
] as const;

export const FIELD_META_BY_NAME: Record<ClinicalFieldName, ClinicalFieldMeta> =
  Object.fromEntries(
    CLINICAL_FIELD_DEFINITIONS.map((meta) => [meta.name, meta]),
  ) as Record<ClinicalFieldName, ClinicalFieldMeta>;

export interface FieldEntryState {
  state: FormTriState;
  rawValue: string;
  listValues: string[];
}

export interface SyntheticCaseFormState {
  syntheticCaseId: string;
  syntheticDataAttestation: boolean;
  schemaVersion: string;
  inputSource: InputSourceType;
  derivationMode: DerivationMode;
  fields: Record<ClinicalFieldName, FieldEntryState>;
}

const SYNTHETIC_CASE_ID_REGEX = /^[A-Za-z0-9_-]{1,64}$/;
const SUSPECTED_PHI_REGEX =
  /(?:\b\d{3}-\d{2}-\d{4}\b|\bmrn\b|\bpatient_name\b|\baadhaar\b|@)/i;

export function createInitialCaseFormState(): SyntheticCaseFormState {
  const fields = {} as Record<ClinicalFieldName, FieldEntryState>;
  for (const meta of CLINICAL_FIELD_DEFINITIONS) {
    fields[meta.name] = {
      state: meta.requiredInSchema ? "unknown" : "omitted",
      rawValue: "",
      listValues: [],
    };
  }
  return {
    syntheticCaseId: "",
    syntheticDataAttestation: false,
    schemaVersion: "0.1.0-wp5",
    inputSource: "synthetic_reviewer_entry",
    derivationMode: "explicitly_supplied",
    fields,
  };
}

export interface ValidationReport {
  fieldErrors: Partial<Record<ClinicalFieldName | "synthetic_case_id" | "synthetic_data_attestation", string>>;
  crossFieldErrors: string[];
  contradictionWarnings: string[];
  coreSafetyUnknowns: ClinicalFieldName[];
  optionalUnknowns: ClinicalFieldName[];
  isValid: boolean;
}

function getKnownStringValue(
  form: SyntheticCaseFormState,
  name: ClinicalFieldName,
): string | null {
  const entry = form.fields[name];
  if (entry.state !== "known") {
    return null;
  }
  const trimmed = entry.rawValue.trim();
  return trimmed || null;
}

export function validateCaseForm(form: SyntheticCaseFormState): ValidationReport {
  const fieldErrors: ValidationReport["fieldErrors"] = {};
  const crossFieldErrors: string[] = [];
  const contradictionWarnings: string[] = [];
  const coreSafetyUnknowns: ClinicalFieldName[] = [];
  const optionalUnknowns: ClinicalFieldName[] = [];

  const trimmedCaseId = form.syntheticCaseId.trim();
  if (!trimmedCaseId) {
    fieldErrors.synthetic_case_id = "Synthetic case ID is required.";
  } else if (!SYNTHETIC_CASE_ID_REGEX.test(trimmedCaseId)) {
    fieldErrors.synthetic_case_id =
      "Use 1–64 characters containing only A–Z, a–z, 0–9, '_' or '-'.";
  } else if (SUSPECTED_PHI_REGEX.test(trimmedCaseId)) {
    fieldErrors.synthetic_case_id =
      "Synthetic case ID contains a suspected PHI marker (e.g. mrn, aadhaar, @, SSN pattern).";
  }

  if (!form.syntheticDataAttestation) {
    fieldErrors.synthetic_data_attestation =
      "Explicit synthetic-data attestation is required before submission.";
  }

  for (const meta of CLINICAL_FIELD_DEFINITIONS) {
    const entry = form.fields[meta.name];

    if (meta.requiredInSchema && entry.state === "omitted") {
      fieldErrors[meta.name] = `${meta.label} is required (choose 'known' or explicit 'unknown').`;
      continue;
    }

    if (!meta.allowNotApplicable && entry.state === "not_applicable") {
      fieldErrors[meta.name] =
        `${meta.label} does not allow 'not_applicable'; use explicit 'unknown' if undocumented.`;
      continue;
    }

    if (entry.state === "unknown") {
      if (meta.isCoreSafetyGate) {
        coreSafetyUnknowns.push(meta.name);
      } else {
        optionalUnknowns.push(meta.name);
      }
    }

    if (entry.state === "omitted" && meta.name === "cancer_activity_status") {
      coreSafetyUnknowns.push(meta.name);
    }

    if (entry.state !== "known") {
      continue;
    }

    if (meta.kind === "enum") {
      const val = entry.rawValue.trim();
      if (!val) {
        fieldErrors[meta.name] = `Select a value for ${meta.label} when marked 'known'.`;
      } else if (meta.options && !meta.options.some((opt) => opt.value === val)) {
        fieldErrors[meta.name] = `Invalid option '${val}' for ${meta.label}.`;
      }
    } else if (meta.kind === "number" || meta.kind === "integer") {
      const trimmed = entry.rawValue.trim();
      if (!trimmed) {
        fieldErrors[meta.name] =
          `Enter a numeric value (${meta.unit ?? ""}) when marked 'known', or mark as 'unknown'.`;
        continue;
      }
      const parsed = Number(trimmed);
      if (!Number.isFinite(parsed)) {
        fieldErrors[meta.name] = `${meta.label} must be a finite number.`;
        continue;
      }
      if (meta.kind === "integer" && !Number.isInteger(parsed)) {
        fieldErrors[meta.name] = `${meta.label} must be a whole integer.`;
        continue;
      }
      if (meta.min !== undefined && parsed < meta.min) {
        fieldErrors[meta.name] = `${meta.label} must be >= ${meta.min} ${meta.unit ?? ""}.`;
        continue;
      }
      if (meta.exclusiveMin !== undefined && parsed <= meta.exclusiveMin) {
        fieldErrors[meta.name] =
          `${meta.label} must be > ${meta.exclusiveMin} ${meta.unit ?? ""}.`;
        continue;
      }
      if (meta.max !== undefined && parsed > meta.max) {
        fieldErrors[meta.name] = `${meta.label} must be <= ${meta.max} ${meta.unit ?? ""}.`;
        continue;
      }
    } else if (meta.kind === "string_list") {
      for (const item of entry.listValues) {
        if (!item.trim()) {
          fieldErrors[meta.name] = "Medication entries cannot be blank.";
          break;
        }
        if (SUSPECTED_PHI_REGEX.test(item)) {
          fieldErrors[meta.name] = "Medication entry triggered suspected PHI marker guard.";
          break;
        }
      }
    }
  }

  // Conditional cross-field validation matching SyntheticCaseRequest._validate_conditional_rules
  const medsEntry = form.fields.concurrent_medications;
  const medsCompleteness = getKnownStringValue(form, "medication_list_completeness");
  if (medsEntry.state === "known" && medsEntry.listValues.length === 0) {
    if (medsCompleteness !== "confirmed_complete") {
      const msg =
        "An empty concurrent medications list ([]) requires Medication List Completeness = 'confirmed_complete'.";
      crossFieldErrors.push(msg);
      if (!fieldErrors.medication_list_completeness) {
        fieldErrors.medication_list_completeness = msg;
      }
    }
  }

  const vteDx = getKnownStringValue(form, "vte_diagnosis_status");
  if (vteDx === "objectively_confirmed") {
    for (const vteField of [
      "vte_event_context",
      "vte_anatomical_category",
      "vte_presentation_mode",
    ] as const) {
      if (form.fields[vteField].state === "not_applicable") {
        const msg = `${FIELD_META_BY_NAME[vteField].label} cannot use 'not_applicable' when VTE diagnosis is objectively confirmed.`;
        crossFieldErrors.push(msg);
        fieldErrors[vteField] = msg;
      }
    }
  }

  const cancerDx = getKnownStringValue(form, "cancer_diagnosis_status");
  if (cancerDx === "confirmed") {
    for (const cancerField of [
      "cancer_activity_status",
      "malignancy_category",
      "intracranial_malignancy_status",
    ] as const) {
      if (form.fields[cancerField].state === "not_applicable") {
        const msg = `${FIELD_META_BY_NAME[cancerField].label} cannot use 'not_applicable' when cancer diagnosis is confirmed.`;
        crossFieldErrors.push(msg);
        fieldErrors[cancerField] = msg;
      }
    }
  }

  // Non-blocking contradiction hints matching backend/app/rules/scope.py
  const cancerAct = getKnownStringValue(form, "cancer_activity_status");
  if (
    cancerDx === "absent" &&
    (cancerAct === "active" ||
      cancerAct === "recurrent_or_metastatic" ||
      cancerAct === "remission_history")
  ) {
    contradictionWarnings.push(
      `cancer_diagnosis_status='absent' conflicts with cancer_activity_status='${cancerAct}'. Backend will flag contradiction (degraded/refused).`,
    );
  }

  const vteCtx = getKnownStringValue(form, "vte_event_context");
  if (
    vteDx === "absent" &&
    (vteCtx === "acute_initial" ||
      vteCtx === "extended_followup" ||
      vteCtx === "recurrent_off_therapy" ||
      vteCtx === "breakthrough_on_therapy")
  ) {
    contradictionWarnings.push(
      `vte_diagnosis_status='absent' conflicts with vte_event_context='${vteCtx}'.`,
    );
  }

  const bleeding = getKnownStringValue(form, "active_bleeding_status");
  const ich = getKnownStringValue(form, "suspected_intracranial_haemorrhage");
  if (bleeding === "absent" && ich === "active_or_suspected") {
    contradictionWarnings.push(
      "active_bleeding_status='absent' conflicts with suspected_intracranial_haemorrhage='active_or_suspected'.",
    );
  }

  const onAc = getKnownStringValue(form, "currently_receiving_anticoagulation");
  if (onAc === "no" && vteCtx === "breakthrough_on_therapy") {
    contradictionWarnings.push(
      "currently_receiving_anticoagulation='no' conflicts with vte_event_context='breakthrough_on_therapy'.",
    );
  }

  const qType = getKnownStringValue(form, "clinical_question_type");
  const phase = getKnownStringValue(form, "treatment_phase");
  if (
    (qType === "acute_vte_treatment" && phase === "extended") ||
    (qType === "extended_vte_treatment" && phase === "acute")
  ) {
    contradictionWarnings.push(
      `clinical_question_type='${qType}' conflicts with treatment_phase='${phase}'.`,
    );
  }

  const isValid =
    Object.keys(fieldErrors).length === 0 && crossFieldErrors.length === 0;

  return {
    fieldErrors,
    crossFieldErrors,
    contradictionWarnings,
    coreSafetyUnknowns,
    optionalUnknowns,
    isValid,
  };
}

function buildFieldObject(
  meta: ClinicalFieldMeta,
  entry: FieldEntryState,
): TriStateField<unknown> | undefined {
  if (entry.state === "omitted") {
    return undefined;
  }
  if (entry.state === "unknown" || entry.state === "not_applicable") {
    return { state: entry.state };
  }
  if (meta.kind === "string_list") {
    return {
      state: "known",
      value: entry.listValues.map((s) => s.trim()).filter(Boolean),
    };
  }
  if (meta.kind === "number" || meta.kind === "integer") {
    const num = Number(entry.rawValue.trim());
    return {
      state: "known",
      value: num,
      ...(meta.unit ? { unit: meta.unit } : {}),
    };
  }
  return {
    state: "known",
    value: entry.rawValue.trim(),
  };
}

export function buildSyntheticCasePayload(
  form: SyntheticCaseFormState,
): SyntheticCaseRequest {
  const payload: Record<string, unknown> = {
    synthetic_case_id: form.syntheticCaseId.trim(),
    synthetic_data_attestation: true,
    schema_version: form.schemaVersion.trim() || "0.1.0-wp5",
    case_provenance: {
      input_source: form.inputSource,
      derivation_mode: form.derivationMode,
    },
  };

  for (const meta of CLINICAL_FIELD_DEFINITIONS) {
    const obj = buildFieldObject(meta, form.fields[meta.name]);
    if (obj !== undefined) {
      payload[meta.name] = obj;
    }
  }

  return payload as unknown as SyntheticCaseRequest;
}

export interface SyntheticPresetDefinition {
  id: string;
  label: string;
  description: string;
  expectedDisposition: string;
  apply: (uniqueSuffix: string) => SyntheticCaseFormState;
}

function setKnownField(
  form: SyntheticCaseFormState,
  name: ClinicalFieldName,
  value: string,
): void {
  form.fields[name] = { state: "known", rawValue: value, listValues: [] };
}

function setStateOnly(
  form: SyntheticCaseFormState,
  name: ClinicalFieldName,
  state: "unknown" | "not_applicable",
): void {
  form.fields[name] = { state, rawValue: "", listValues: [] };
}

export const SYNTHETIC_PRESETS: readonly SyntheticPresetDefinition[] = [
  {
    id: "example_a_complete",
    label: "Sample A — Complete Structural Intake",
    description:
      "Schema-valid adult active cancer acute VTE synthetic vignette (expected: completed_mock_only).",
    expectedDisposition: "completed_mock_only",
    apply(uniqueSuffix: string): SyntheticCaseFormState {
      const form = createInitialCaseFormState();
      form.syntheticCaseId = `SYNTH-DEMO-COMPLETE-${uniqueSuffix}`;
      form.syntheticDataAttestation = true;
      form.inputSource = "synthetic_vignette_import";
      setKnownField(form, "clinical_question_type", "acute_vte_treatment");
      setKnownField(form, "age_years", "63");
      setKnownField(form, "adult_scope_status", "adult_candidate");
      setKnownField(form, "cancer_diagnosis_status", "confirmed");
      setKnownField(form, "cancer_activity_status", "active");
      setKnownField(form, "vte_diagnosis_status", "objectively_confirmed");
      setKnownField(form, "vte_event_context", "acute_initial");
      setKnownField(form, "currently_receiving_anticoagulation", "no");
      setKnownField(form, "active_bleeding_status", "absent");
      setKnownField(form, "platelet_count_10e9_per_l", "195");
      setStateOnly(form, "pregnancy_status", "not_applicable");
      return form;
    },
  },
  {
    id: "example_b_blocked",
    label: "Sample B — Unknown Core Safety Field",
    description:
      "Active bleeding status marked explicit unknown to demonstrate fail-closed safety gate (expected: blocked_missing_data).",
    expectedDisposition: "blocked_missing_data",
    apply(uniqueSuffix: string): SyntheticCaseFormState {
      const form = createInitialCaseFormState();
      form.syntheticCaseId = `SYNTH-DEMO-BLOCKED-${uniqueSuffix}`;
      form.syntheticDataAttestation = true;
      form.inputSource = "synthetic_vignette_import";
      setKnownField(form, "clinical_question_type", "acute_vte_treatment");
      setKnownField(form, "age_years", "68");
      setKnownField(form, "adult_scope_status", "adult_candidate");
      setKnownField(form, "cancer_diagnosis_status", "confirmed");
      setKnownField(form, "cancer_activity_status", "active");
      setKnownField(form, "vte_diagnosis_status", "objectively_confirmed");
      setKnownField(form, "currently_receiving_anticoagulation", "no");
      setStateOnly(form, "active_bleeding_status", "unknown");
      setKnownField(form, "platelet_count_10e9_per_l", "140");
      setStateOnly(form, "pregnancy_status", "not_applicable");
      return form;
    },
  },
  {
    id: "example_c_refused",
    label: "Sample C — Out-of-Scope Primary Prophylaxis",
    description:
      "Primary prophylaxis without VTE exits ASH Topic 6 scope (expected: refused).",
    expectedDisposition: "refused",
    apply(uniqueSuffix: string): SyntheticCaseFormState {
      const form = createInitialCaseFormState();
      form.syntheticCaseId = `SYNTH-DEMO-REFUSED-${uniqueSuffix}`;
      form.syntheticDataAttestation = true;
      form.inputSource = "synthetic_vignette_import";
      setKnownField(form, "clinical_question_type", "primary_prophylaxis");
      setKnownField(form, "age_years", "59");
      setKnownField(form, "adult_scope_status", "adult_candidate");
      setKnownField(form, "cancer_diagnosis_status", "confirmed");
      setKnownField(form, "cancer_activity_status", "active");
      setKnownField(form, "vte_diagnosis_status", "absent");
      setKnownField(form, "currently_receiving_anticoagulation", "no");
      setKnownField(form, "active_bleeding_status", "absent");
      setKnownField(form, "platelet_count_10e9_per_l", "220");
      setStateOnly(form, "pregnancy_status", "not_applicable");
      return form;
    },
  },
  {
    id: "example_d_degraded",
    label: "Sample D — Optional Unknown Field",
    description:
      "Complete core fields with hepatic_function_status marked explicit unknown (expected: degraded).",
    expectedDisposition: "degraded",
    apply(uniqueSuffix: string): SyntheticCaseFormState {
      const form = SYNTHETIC_PRESETS[0].apply(uniqueSuffix);
      form.syntheticCaseId = `SYNTH-DEMO-DEGRADED-${uniqueSuffix}`;
      setStateOnly(form, "hepatic_function_status", "unknown");
      return form;
    },
  },
] as const;
