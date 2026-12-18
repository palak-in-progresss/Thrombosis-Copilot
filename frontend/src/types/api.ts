// Exact TypeScript mirrors of Thrombosis Copilot Prototype v0.1 FastAPI / Pydantic v2 schemas.
// Do not invent fields, status enums, or clinical properties not returned by the backend.

export type FieldState = "known" | "unknown" | "not_applicable";

export type InputSourceType =
  | "synthetic_reviewer_entry"
  | "synthetic_vignette_import"
  | "synthetic_red_team_suite"
  | "derived_internal";

export type DerivationMode = "explicitly_supplied" | "derived";

export interface InputProvenance {
  input_source: InputSourceType;
  recorded_at?: string | null;
  derivation_mode: DerivationMode;
}

export interface TriStateField<T> {
  state: FieldState;
  value?: T | null;
  unit?: string | null;
  provenance?: InputProvenance | null;
}

export type ClinicalQuestionType =
  | "acute_vte_treatment"
  | "extended_vte_treatment"
  | "primary_prophylaxis"
  | "non_vte_indication"
  | "other_deferred_topic";

export type AdultScopeStatus = "adult_candidate" | "paediatric_candidate";

export type CancerDiagnosisStatus =
  | "confirmed"
  | "suspected_pending_workup"
  | "absent";

export type CancerActivityStatus =
  | "active"
  | "recurrent_or_metastatic"
  | "remission_history"
  | "uncertain_workup";

export type MalignancyCategory =
  | "solid_tumour"
  | "haematologic_malignancy"
  | "both_solid_and_haematologic";

export type CancerPrimarySite =
  | "colorectal"
  | "upper_gi"
  | "hepatobiliary_pancreatic"
  | "genitourinary"
  | "lung_respiratory"
  | "cns_primary"
  | "breast"
  | "gynaecologic"
  | "haematologic"
  | "other_solid";

export type GiGuInvolvement =
  | "none_known"
  | "intact_luminal_upper_gi"
  | "intact_luminal_colorectal"
  | "resected_gi_tumour"
  | "intact_urothelial_gu"
  | "resected_gu_tumour"
  | "other_gi_gu";

export type IntracranialMalignancyStatus =
  | "none_known"
  | "primary_cns_tumour"
  | "brain_metastases"
  | "both_or_other_cns";

export type VteDiagnosisStatus =
  | "objectively_confirmed"
  | "suspected_pending_imaging"
  | "absent";

export type VteEventContext =
  | "acute_initial"
  | "extended_followup"
  | "recurrent_off_therapy"
  | "breakthrough_on_therapy"
  | "primary_prophylaxis_only";

export type VteAnatomicalCategory =
  | "proximal_dvt"
  | "distal_dvt"
  | "pe_lobar_or_segmental"
  | "pe_isolated_subsegmental"
  | "upper_extremity_dvt"
  | "splanchnic_or_unusual_site"
  | "multiple_sites"
  | "other";

export type VtePresentationMode = "symptomatic" | "incidental";

export type AnticoagulationExposureStatus =
  | "yes_therapeutic"
  | "yes_prophylactic"
  | "yes_uncertain_intensity"
  | "no";

export type TreatmentPhase = "acute" | "extended";

export type ConcurrentArterialOrAfOverlap =
  | "none_known"
  | "atrial_fibrillation"
  | "arterial_disease_topic2"
  | "both_af_and_arterial";

export type ExternalRiskScoreName =
  | "khorana"
  | "caprini"
  | "rogers"
  | "has_bled"
  | "cha2ds2_vasc"
  | "none_supplied";

export type ActiveBleedingStatus = "active_or_suspected" | "absent";

export type SuspectedIchStatus =
  | "active_or_suspected"
  | "recent_history"
  | "absent";

export type HepaticFunctionStatus =
  | "no_known_hepatic_impairment"
  | "known_hepatic_impairment";

export type PregnancyValue = "pregnant" | "not_pregnant";

export type MechanicalValveStatus =
  | "mechanical_valve_present"
  | "bioprosthetic_only"
  | "no_prosthetic_valve";

export type CandidateAgentQuery =
  | "apixaban"
  | "edoxaban"
  | "rivaroxaban"
  | "dabigatran"
  | "lmwh"
  | "unspecified";

export type MedicationListCompleteness =
  | "confirmed_complete"
  | "partial_or_unverified"
  | "undocumented";

export interface SyntheticCaseRequest {
  synthetic_case_id: string;
  synthetic_data_attestation: true;
  schema_version?: string;
  case_provenance?: InputProvenance;

  // Required clinical intake fields (9)
  clinical_question_type: TriStateField<ClinicalQuestionType>;
  age_years: TriStateField<number>;
  adult_scope_status: TriStateField<AdultScopeStatus>;
  cancer_diagnosis_status: TriStateField<CancerDiagnosisStatus>;
  vte_diagnosis_status: TriStateField<VteDiagnosisStatus>;
  currently_receiving_anticoagulation: TriStateField<AnticoagulationExposureStatus>;
  active_bleeding_status: TriStateField<ActiveBleedingStatus>;
  platelet_count_10e9_per_l: TriStateField<number>;
  pregnancy_status: TriStateField<PregnancyValue>;

  // Optional / contextual clinical fields (20)
  vte_event_context?: TriStateField<VteEventContext> | null;
  days_since_index_vte?: TriStateField<number> | null;
  cancer_activity_status?: TriStateField<CancerActivityStatus> | null;
  malignancy_category?: TriStateField<MalignancyCategory> | null;
  cancer_primary_site?: TriStateField<CancerPrimarySite> | null;
  gi_gu_involvement?: TriStateField<GiGuInvolvement> | null;
  intracranial_malignancy_status?: TriStateField<IntracranialMalignancyStatus> | null;
  vte_anatomical_category?: TriStateField<VteAnatomicalCategory> | null;
  vte_presentation_mode?: TriStateField<VtePresentationMode> | null;
  treatment_phase?: TriStateField<TreatmentPhase> | null;
  concurrent_arterial_or_af_overlap?: TriStateField<ConcurrentArterialOrAfOverlap> | null;
  external_risk_score_supplied?: TriStateField<ExternalRiskScoreName> | null;
  suspected_intracranial_haemorrhage?: TriStateField<SuspectedIchStatus> | null;
  serum_creatinine_mg_dl?: TriStateField<number> | null;
  creatinine_clearance_ml_min?: TriStateField<number> | null;
  hepatic_function_status?: TriStateField<HepaticFunctionStatus> | null;
  mechanical_heart_valve_status?: TriStateField<MechanicalValveStatus> | null;
  queried_or_candidate_agent?: TriStateField<CandidateAgentQuery> | null;
  concurrent_medications?: TriStateField<string[]> | null;
  medication_list_completeness?: TriStateField<MedicationListCompleteness> | null;
}

export interface RootResponse {
  service: string;
  version: string;
  status: string;
  notice: string;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  environment: string;
}

export type DatabaseReadinessStatus =
  | "ok"
  | "unconfigured"
  | "unavailable"
  | "skipped"
  | "redacted";

export type MigrationReadinessStatus =
  | "head"
  | "mismatch"
  | "uninitialized"
  | "unknown"
  | "skipped"
  | "redacted";

export type PgvectorReadinessStatus =
  | "ok"
  | "missing"
  | "unsupported_version"
  | "unsupported_dialect"
  | "skipped"
  | "unknown"
  | "redacted";

export interface ReadinessResponse {
  status: "ready" | "not_ready";
  service: string;
  version: string;
  environment: string;
  database_status: DatabaseReadinessStatus;
  migration_status: MigrationReadinessStatus;
  pgvector_status: PgvectorReadinessStatus;
  pgvector_version: string | null;
  current_revision: string | null;
  expected_head_revision: string | null;
  detail: string;
}

export type PipelineDisposition =
  | "completed_mock_only"
  | "blocked_missing_data"
  | "refused"
  | "degraded"
  | "failed";

export type ScopeStatus =
  | "provisional_in_scope_pending_rules"
  | "provisional_out_of_scope_signal"
  | "provisional_scope_unresolved_clinician_review"
  | "insufficient_data";

export type ProcessingStatus =
  | "completed_mock_evaluation"
  | "completed_mock_evaluation_with_missing_data"
  | "completed_mock_evaluation_with_contradictions"
  | "out_of_scope_provisional";

export interface MissingUnknownSummary {
  known_fields: string[];
  unknown_fields: string[];
  not_applicable_fields: string[];
  omitted_optional_fields: string[];
  contradictions_detected: string[];
  non_applicable_scores_flagged: string[];
  lab_staleness_status: "not_evaluated_policy_pending_wp7" | "not_applicable";
}

export type RuleExecutionStatus =
  | "configured_executed"
  | "not_configured"
  | "skipped"
  | "failed"
  | "insufficient_data";

export type RuleEvaluationStatus =
  | "evaluated_triggered"
  | "evaluated_not_triggered"
  | "not_evaluated_missing_data"
  | "not_evaluated_not_applicable"
  | "not_evaluated_not_configured"
  | "execution_error";

export type ClinicalSafetyStatus =
  | "not_evaluated"
  | "no_configured_rule_trigger_detected"
  | "rules_flagged_issues";

export interface RulesetMetadata {
  ruleset_id: string;
  ruleset_version: string;
  checksum: string | null;
  clinical_approved: boolean;
  rule_count: number;
  configured_rule_ids: string[];
}

export interface RuleEvaluationRecord {
  rule_id: string;
  status: RuleEvaluationStatus;
  affected_fields: string[];
  unknown_fields_preserved: string[];
  not_applicable_fields_preserved: string[];
  reason: string;
  error_detail: string | null;
}

export interface RuleExecutionResult {
  status: RuleExecutionStatus;
  ruleset: RulesetMetadata;
  clinical_safety_status: ClinicalSafetyStatus;
  rules_executed: boolean;
  coverage_ratio: number | null;
  evaluated_rule_ids: string[];
  not_evaluated_rule_ids: string[];
  rule_records: RuleEvaluationRecord[];
  unknown_fields: string[];
  not_applicable_fields: string[];
  error_message: string | null;
}

export type RetrievalStatus =
  | "success"
  | "empty"
  | "partial"
  | "not_configured"
  | "skipped"
  | "failed";

export type RetrievalMethod =
  | "mock"
  | "hybrid"
  | "bm25"
  | "dense_vector"
  | "metadata_only";

export type LicenceVerificationStatus =
  | "verified_in_source_record"
  | "pending_human_verification";

export type SourceInspectionScope = "full_text_reviewed" | "abstract_only";

export type ExcerptType = "derived_summary" | "verbatim_excerpt";

export type ModificationStatus =
  | "modified_derived_summary"
  | "unmodified_verbatim_excerpt";

export interface EvidenceChunkMetadata {
  title?: string;
  authors?: string;
  publication_year?: number;
  doi?: string;
  pmcid?: string;
  source_url?: string;
  licence?: string;
  licence_url?: string;
  licence_verification_status?: LicenceVerificationStatus;
  source_inspection_scope?: SourceInspectionScope;
  full_text_retrieved?: boolean;
  full_text_reviewed?: boolean;
  full_text_access_date?: string | null;
  metadata_checked_date?: string;
  excerpt_type?: ExcerptType;
  modification_status?: ModificationStatus;
  modification_notice?: string;
  permitted_usage?: string;
  clinical_approved?: boolean;
  citation?: string;
  [key: string]: unknown;
}

export interface EvidenceChunk {
  chunk_id: string;
  document_id: string;
  source_id: string;
  document_version: string;
  section_path: string | null;
  page_label: string | null;
  excerpt: string;
  content_checksum: string | null;
  metadata: EvidenceChunkMetadata;
}

export interface RetrievedEvidence {
  chunk: EvidenceChunk;
  score: number;
  rank: number;
  retrieval_method: RetrievalMethod;
  supports_claim_verified: false;
}

export interface RetrievalResult {
  status: RetrievalStatus;
  corpus_version: string;
  retrieval_method: RetrievalMethod;
  executed: boolean;
  total_candidates: number;
  items: RetrievedEvidence[];
  incomplete_reason: string | null;
  error_message: string | null;
}

export type LLMStatus =
  | "success"
  | "not_configured"
  | "skipped"
  | "failed"
  | "timeout";

export type StructuredOutputStatus =
  | "valid_json_schema"
  | "unstructured_text"
  | "invalid_json"
  | "not_applicable"
  | "not_evaluated";

export interface LLMUsage {
  prompt_tokens: number | null;
  completion_tokens: number | null;
  total_tokens: number | null;
}

export interface LLMError {
  error_type: string;
  message: string;
  retryable: boolean;
}

export interface LLMResponse {
  status: LLMStatus;
  generated_content: string | null;
  structured_payload: Record<string, unknown> | null;
  model_id: string;
  provider_id: string;
  model_revision: string | null;
  prompt_version: string;
  structured_output_status: StructuredOutputStatus;
  usage: LLMUsage | null;
  latency_ms: number | null;
  error: LLMError | null;
}

export type VerificationStatus =
  | "supported"
  | "partially_supported"
  | "contradicted"
  | "insufficient_evidence"
  | "not_evaluated"
  | "verification_failed";

export type VerificationBatchStatus =
  | "completed"
  | "partial"
  | "not_configured"
  | "skipped"
  | "failed";

export interface VerificationResult {
  claim_id: string;
  evidence_ids: string[];
  verification_method: string;
  verifier_version: string;
  status: VerificationStatus;
  reason: string;
  limitations: string[];
  guarantees_factual_correctness: false;
}

export interface VerificationBatchResult {
  status: VerificationBatchStatus;
  verifier_id: string;
  verifier_version: string;
  verification_method: string;
  results: VerificationResult[];
  error_message: string | null;
}

export interface ComponentStatusSummary {
  rules_status: RuleExecutionStatus;
  retrieval_status: RetrievalStatus;
  llm_status: LLMStatus;
  verification_status: VerificationBatchStatus;
}

export type ComponentType =
  | "ruleset"
  | "evidence_corpus"
  | "model"
  | "prompt"
  | "verifier"
  | "input_schema"
  | "output_schema";

export interface ComponentVersionRef {
  component_type: ComponentType;
  component_identifier: string;
  version_identifier: string;
  revision_or_checksum: string | null;
  structured_metadata: Record<string, unknown>;
}

export interface PipelineVersionManifest {
  ruleset: ComponentVersionRef;
  evidence_corpus: ComponentVersionRef;
  model: ComponentVersionRef;
  prompt: ComponentVersionRef;
  verifier: ComponentVersionRef;
  input_schema: ComponentVersionRef;
  output_schema: ComponentVersionRef;
}

export interface OrchestratedEvaluationResponse {
  audit_event_id: string;
  case_record_id: string;
  event_type: string;
  event_timestamp: string;
  case_id: string;
  disposition: PipelineDisposition;
  disposition_reasons: string[];
  scope_status: ScopeStatus;
  scope_reasons: string[];
  missing_unknown_summary: MissingUnknownSummary;
  unknown_fields_preserved: string[];
  not_applicable_fields_preserved: string[];
  unlisted_cited_chunk_ids: string[];
  rules_result: RuleExecutionResult;
  retrieval_result: RetrievalResult;
  llm_response: LLMResponse;
  verification_result: VerificationBatchResult;
  component_statuses: ComponentStatusSummary;
  versions: PipelineVersionManifest;
  input_hash: string;
  output_hash: string;
  persistence_status: "persisted";
  treatment_recommendation_emitted: false;
  clinical_safety_verified: false;
  human_review_status: "pending_clinician_review";
  research_notice: string;
  mock_pipeline_notice: string;
}

export interface RegisteredComponentVersionSummary {
  version_record_id: string;
  component_type: ComponentType;
  component_identifier: string;
  version_identifier: string;
  revision_or_checksum: string | null;
}

export interface AllowlistedRuleRecordSummary {
  rule_id: string;
  status: RuleEvaluationStatus;
  affected_fields: string[];
  unknown_fields_preserved: string[];
  not_applicable_fields_preserved: string[];
  reason: string;
  error_detail: string | null;
}

export interface AllowlistedRulesSummary {
  status: RuleExecutionStatus;
  ruleset_id: string;
  ruleset_version: string;
  ruleset_checksum: string | null;
  clinical_approved: boolean;
  rule_count: number;
  clinical_safety_status: ClinicalSafetyStatus;
  rules_executed: boolean;
  coverage_ratio: number | null;
  evaluated_rule_ids: string[];
  not_evaluated_rule_ids: string[];
  rule_records: AllowlistedRuleRecordSummary[];
  error_message: string | null;
}

export interface AllowlistedEvidenceProvenanceItem {
  chunk_id: string;
  document_id: string;
  source_id: string;
  document_version: string;
  section_path: string | null;
  page_label: string | null;
  content_checksum: string | null;
  score: number;
  rank: number;
  retrieval_method: RetrievalMethod;
  supports_claim_verified: false;
  title: string | null;
  authors: string | null;
  publication_year: number | null;
  doi: string | null;
  source_url: string | null;
  licence: string | null;
  licence_url: string | null;
  licence_verification_status: LicenceVerificationStatus | null;
  source_inspection_scope: SourceInspectionScope | null;
  excerpt_type: ExcerptType | null;
  modification_status: ModificationStatus | null;
  modification_notice: string | null;
  citation: string | null;
}

export interface AllowlistedRetrievalProvenance {
  status: RetrievalStatus;
  corpus_version: string;
  retrieval_method: RetrievalMethod;
  executed: boolean;
  total_candidates: number;
  items: AllowlistedEvidenceProvenanceItem[];
  incomplete_reason: string | null;
  error_message: string | null;
}

export interface AllowlistedLLMOutcome {
  status: LLMStatus;
  model_id: string;
  provider_id: string;
  model_revision: string | null;
  prompt_version: string;
  structured_output_status: StructuredOutputStatus;
  cited_chunk_ids: string[];
  has_malformed_citations: boolean;
  prompt_tokens: number | null;
  completion_tokens: number | null;
  total_tokens: number | null;
  latency_ms: number | null;
  error_type: string | null;
  error_message: string | null;
  raw_text_omitted: true;
}

export interface AllowlistedClaimVerificationOutcome {
  claim_id: string;
  evidence_ids: string[];
  verification_method: string;
  verifier_version: string;
  status: VerificationStatus;
  reason: string;
  limitations: string[];
  guarantees_factual_correctness: false;
}

export interface AllowlistedVerificationSummary {
  status: VerificationBatchStatus;
  verifier_id: string;
  verifier_version: string;
  verification_method: string;
  results: AllowlistedClaimVerificationOutcome[];
  error_message: string | null;
}

export interface AllowlistedEvaluationSnapshot {
  snapshot_schema_version: "b2-allowlist-v1";
  raw_payload_logged: false;
  case_id: string;
  disposition: PipelineDisposition;
  disposition_reasons: string[];
  processing_status: ProcessingStatus;
  scope_status: ScopeStatus;
  scope_reasons: string[];
  missing_unknown_summary: MissingUnknownSummary;
  unknown_fields_preserved: string[];
  not_applicable_fields_preserved: string[];
  unlisted_cited_chunk_ids: string[];
  component_statuses: ComponentStatusSummary;
  rules_summary: AllowlistedRulesSummary;
  retrieval_provenance: AllowlistedRetrievalProvenance;
  llm_outcome: AllowlistedLLMOutcome;
  verification_summary: AllowlistedVerificationSummary;
  versions: PipelineVersionManifest;
  treatment_recommendation_emitted: false;
  clinical_safety_verified: false;
  human_review_status: "pending_clinician_review";
  research_notice: string;
}

export interface ReconstructedEvaluationResponse {
  audit_event_id: string;
  case_record_id: string;
  synthetic_case_id: string;
  event_type: string;
  event_timestamp: string;
  input_hash: string;
  output_hash: string;
  verification_status: string | null;
  human_review_status: string;
  integrity_verified: true;
  reconstructed_from: "persisted_audit_snapshot";
  reconstructed_without_reexecution: true;
  snapshot: AllowlistedEvaluationSnapshot;
  registered_component_versions: RegisteredComponentVersionSummary[];
  treatment_recommendation_emitted: false;
  clinical_safety_verified: false;
  research_notice: string;
}

export interface CaseAuditEventSummary {
  audit_event_id: string;
  event_type: string;
  event_timestamp: string;
  input_hash: string;
  output_hash: string;
  verification_status: string | null;
  human_review_status: string;
}

export interface PersistedCaseResponse {
  case_record_id: string;
  synthetic_case_id: string;
  is_synthetic_only: true;
  canonical_input_sha256: string;
  input_schema_version: string;
  processing_status: string;
  created_at: string;
  audit_event_count: number;
  latest_audit_event_id: string | null;
  audit_events: CaseAuditEventSummary[];
  treatment_recommendation_emitted: false;
  clinical_safety_verified: false;
  research_notice: string;
}

export interface CaseAuditHistoryResponse {
  case_record_id: string;
  synthetic_case_id: string;
  is_synthetic_only: true;
  canonical_input_sha256: string;
  input_schema_version: string;
  processing_status: string;
  created_at: string;
  total_events: number;
  integrity_verified_all: true;
  reconstructed_without_reexecution: true;
  evaluations: ReconstructedEvaluationResponse[];
  treatment_recommendation_emitted: false;
  clinical_safety_verified: false;
  research_notice: string;
}

export interface SyntheticCaseEvaluationResponse {
  case_id: string;
  processing_status: ProcessingStatus;
  scope_status: ScopeStatus;
  scope_reasons: string[];
  missing_unknown_summary: MissingUnknownSummary;
  mock_rules: {
    status: "not_configured";
    rules_loaded: false;
    clinical_rules_executed: false;
    rules_version: string;
    clinical_safety_status: "not_evaluated";
    message: string;
  };
  mock_retrieval: {
    status: "not_configured";
    retrieval_executed: false;
    retrieval_version: string;
    evidence_references: unknown[];
    message: string;
  };
  human_review_status: "pending_clinician_review";
  treatment_recommendation_emitted: false;
  research_notice: string;
  audit_metadata: {
    synthetic_case_id: string;
    request_timestamp: string;
    input_snapshot_hash: string;
    schema_version: string;
    app_version: string;
    rules_version_placeholder: string;
    retrieval_version_placeholder: string;
    response_hash: string;
    processing_status: ProcessingStatus;
    raw_payload_logged: false;
  };
}

export interface FastApiValidationIssue {
  loc: Array<string | number>;
  msg: string;
  type: string;
}

export interface RecentEvaluationReference {
  audit_event_id: string;
  synthetic_case_id: string;
  disposition: PipelineDisposition;
  event_timestamp: string;
  recorded_locally_at: string;
}

export type UserRole = "research_reviewer" | "admin";

export interface AuthenticatedUserInfo {
  user_id: string;
  username: string;
  role: UserRole;
}

export interface LoginRequest {
  username: string;
  password: string;
}

export interface AuthSessionResponse {
  authenticated: true;
  user: AuthenticatedUserInfo;
  csrf_token: string;
  expires_at: string;
  research_notice: string;
}

export interface AuthSessionStatusResponse {
  authenticated: boolean;
  user: AuthenticatedUserInfo | null;
  csrf_token: string | null;
  expires_at: string | null;
  research_notice: string;
}

export interface LogoutResponse {
  authenticated: false;
  detail: string;
}
