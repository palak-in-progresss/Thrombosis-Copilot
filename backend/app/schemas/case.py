"""Pydantic v2 schemas for synthetic case intake and walking-skeleton evaluation.

Strictly non-clinical foundation: preserves explicit known / unknown / not_applicable
data states, provenance metadata, and research-only boundaries without encoding
clinical eligibility thresholds, dosing rules, or treatment recommendations.
"""

from datetime import datetime
from enum import Enum
import re
from typing import Annotated, ClassVar, Generic, Literal, TypeVar

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    StrictFloat,
    StrictInt,
    StrictStr,
    StringConstraints,
    field_validator,
    model_validator,
)

from app.schemas.evaluation import EvidenceReference, FieldState, NonEmptyStr

T = TypeVar("T")

SYNTHETIC_CASE_ID_PATTERN = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
SUSPECTED_PHI_MARKERS = re.compile(
    r"(?:\b\d{3}-\d{2}-\d{4}\b|\bmrn\b|\bpatient_name\b|\baadhaar\b|@)",
    re.IGNORECASE,
)

SyntheticCaseIdStr = Annotated[
    StrictStr,
    StringConstraints(strip_whitespace=True, min_length=1, max_length=64),
]


class ClinicalQuestionType(str, Enum):
    """High-level clinical pathway question requested for the synthetic case."""

    ACUTE_VTE_TREATMENT = "acute_vte_treatment"
    EXTENDED_VTE_TREATMENT = "extended_vte_treatment"
    PRIMARY_PROPHYLAXIS = "primary_prophylaxis"
    NON_VTE_INDICATION = "non_vte_indication"
    OTHER_DEFERRED_TOPIC = "other_deferred_topic"


class AdultScopeStatus(str, Enum):
    """Categorical provisional adult vs. paediatric scope indicator."""

    ADULT_CANDIDATE = "adult_candidate"
    PAEDIATRIC_CANDIDATE = "paediatric_candidate"


class CancerDiagnosisStatus(str, Enum):
    """Confirmation state for malignancy diagnosis."""

    CONFIRMED = "confirmed"
    SUSPECTED_PENDING_WORKUP = "suspected_pending_workup"
    ABSENT = "absent"


class CancerActivityStatus(str, Enum):
    """Activity state for confirmed malignancy."""

    ACTIVE = "active"
    RECURRENT_OR_METASTATIC = "recurrent_or_metastatic"
    REMISSION_HISTORY = "remission_history"
    UNCERTAIN_WORKUP = "uncertain_workup"


class MalignancyCategory(str, Enum):
    """Solid tumour vs. haematologic malignancy (Topic 4 overlap boundary)."""

    SOLID_TUMOUR = "solid_tumour"
    HAEMATOLOGIC_MALIGNANCY = "haematologic_malignancy"
    BOTH_SOLID_AND_HAEMATOLOGIC = "both_solid_and_haematologic"


class CancerPrimarySite(str, Enum):
    """Primary anatomical malignancy site."""

    COLORECTAL = "colorectal"
    UPPER_GI = "upper_gi"
    HEPATOBILIARY_PANCREATIC = "hepatobiliary_pancreatic"
    GENITOURINARY = "genitourinary"
    LUNG_RESPIRATORY = "lung_respiratory"
    CNS_PRIMARY = "cns_primary"
    BREAST = "breast"
    GYNAECOLOGIC = "gynaecologic"
    HAEMATOLOGIC = "haematologic"
    OTHER_SOLID = "other_solid"


class GiGuInvolvement(str, Enum):
    """Luminal mucosal and resection context for GI/GU involvement."""

    NONE_KNOWN = "none_known"
    INTACT_LUMINAL_UPPER_GI = "intact_luminal_upper_gi"
    INTACT_LUMINAL_COLORECTAL = "intact_luminal_colorectal"
    RESECTED_GI_TUMOUR = "resected_gi_tumour"
    INTACT_UROTHELIAL_GU = "intact_urothelial_gu"
    RESECTED_GU_TUMOUR = "resected_gu_tumour"
    OTHER_GI_GU = "other_gi_gu"


class IntracranialMalignancyStatus(str, Enum):
    """Intracranial tumour involvement separate from acute haemorrhage."""

    NONE_KNOWN = "none_known"
    PRIMARY_CNS_TUMOUR = "primary_cns_tumour"
    BRAIN_METASTASES = "brain_metastases"
    BOTH_OR_OTHER_CNS = "both_or_other_cns"


class VteDiagnosisStatus(str, Enum):
    """Diagnostic confirmation status for VTE."""

    OBJECTIVELY_CONFIRMED = "objectively_confirmed"
    SUSPECTED_PENDING_IMAGING = "suspected_pending_imaging"
    ABSENT = "absent"


class VteEventContext(str, Enum):
    """Clinical event presentation relative to timing and prior therapy."""

    ACUTE_INITIAL = "acute_initial"
    EXTENDED_FOLLOWUP = "extended_followup"
    RECURRENT_OFF_THERAPY = "recurrent_off_therapy"
    BREAKTHROUGH_ON_THERAPY = "breakthrough_on_therapy"
    PRIMARY_PROPHYLAXIS_ONLY = "primary_prophylaxis_only"


class VteAnatomicalCategory(str, Enum):
    """Anatomical thrombosis site categories mapped in WP3/WP4."""

    PROXIMAL_DVT = "proximal_dvt"
    DISTAL_DVT = "distal_dvt"
    PE_LOBAR_OR_SEGMENTAL = "pe_lobar_or_segmental"
    PE_ISOLATED_SUBSEGMENTAL = "pe_isolated_subsegmental"
    UPPER_EXTREMITY_DVT = "upper_extremity_dvt"
    SPLANCHNIC_OR_UNUSUAL_SITE = "splanchnic_or_unusual_site"
    MULTIPLE_SITES = "multiple_sites"
    OTHER = "other"


class VtePresentationMode(str, Enum):
    """Symptomatic vs. incidental VTE detection."""

    SYMPTOMATIC = "symptomatic"
    INCIDENTAL = "incidental"


class AnticoagulationExposureStatus(str, Enum):
    """Whether anticoagulation is currently ongoing at presentation."""

    YES_THERAPEUTIC = "yes_therapeutic"
    YES_PROPHYLACTIC = "yes_prophylactic"
    YES_UNCERTAIN_INTENSITY = "yes_uncertain_intensity"
    NO = "no"


class TreatmentPhase(str, Enum):
    """Target VTE treatment phase (excludes primary prophylaxis)."""

    ACUTE = "acute"
    EXTENDED = "extended"


class ConcurrentArterialOrAfOverlap(str, Enum):
    """Topic 2 arterial + VTE or atrial fibrillation overlap flag."""

    NONE_KNOWN = "none_known"
    ATRIAL_FIBRILLATION = "atrial_fibrillation"
    ARTERIAL_DISEASE_TOPIC2 = "arterial_disease_topic2"
    BOTH_AF_AND_ARTERIAL = "both_af_and_arterial"


class ExternalRiskScoreName(str, Enum):
    """External non-acute-CAT risk scores flagged by applicability guard."""

    KHORANA = "khorana"
    CAPRINI = "caprini"
    ROGERS = "rogers"
    HAS_BLED = "has_bled"
    CHA2DS2_VASC = "cha2ds2_vasc"
    NONE_SUPPLIED = "none_supplied"


class ActiveBleedingStatus(str, Enum):
    """Explicit active bleeding status (unknown must never be treated as absent)."""

    ACTIVE_OR_SUSPECTED = "active_or_suspected"
    ABSENT = "absent"


class SuspectedIchStatus(str, Enum):
    """Active/suspected vs. recent/absent intracranial haemorrhage."""

    ACTIVE_OR_SUSPECTED = "active_or_suspected"
    RECENT_HISTORY = "recent_history"
    ABSENT = "absent"


class HepaticFunctionStatus(str, Enum):
    """Baseline hepatic impairment documentation state."""

    NO_KNOWN_HEPATIC_IMPAIRMENT = "no_known_hepatic_impairment"
    KNOWN_HEPATIC_IMPAIRMENT = "known_hepatic_impairment"


class PregnancyValue(str, Enum):
    """Explicit clinical pregnancy value when state='known'."""

    PREGNANT = "pregnant"
    NOT_PREGNANT = "not_pregnant"


class MechanicalValveStatus(str, Enum):
    """Explicit prosthetic valve status."""

    MECHANICAL_VALVE_PRESENT = "mechanical_valve_present"
    BIOPROSTHETIC_ONLY = "bioprosthetic_only"
    NO_PROSTHETIC_VALVE = "no_prosthetic_valve"


class CandidateAgentQuery(str, Enum):
    """Optional contextual query agent (does not authorize prescribing)."""

    APIXABAN = "apixaban"
    EDOXABAN = "edoxaban"
    RIVAROXABAN = "rivaroxaban"
    DABIGATRAN = "dabigatran"
    LMWH = "lmwh"
    UNSPECIFIED = "unspecified"


class MedicationListCompleteness(str, Enum):
    """Medication reconciliation completeness status."""

    CONFIRMED_COMPLETE = "confirmed_complete"
    PARTIAL_OR_UNVERIFIED = "partial_or_unverified"
    UNDOCUMENTED = "undocumented"


class InputSourceType(str, Enum):
    """Provenance category for synthetic research data."""

    SYNTHETIC_REVIEWER_ENTRY = "synthetic_reviewer_entry"
    SYNTHETIC_VIGNETTE_IMPORT = "synthetic_vignette_import"
    SYNTHETIC_RED_TEAM_SUITE = "synthetic_red_team_suite"
    DERIVED_INTERNAL = "derived_internal"


class DerivationMode(str, Enum):
    """Distinguishes explicitly supplied inputs from derived fields."""

    EXPLICITLY_SUPPLIED = "explicitly_supplied"
    DERIVED = "derived"


class InputProvenance(BaseModel):
    """Structural provenance attached at case level or optionally per field."""

    model_config = ConfigDict(extra="forbid")

    input_source: InputSourceType = InputSourceType.SYNTHETIC_REVIEWER_ENTRY
    recorded_at: datetime | None = None
    derivation_mode: DerivationMode = DerivationMode.EXPLICITLY_SUPPLIED


class _TriStateField(BaseModel, Generic[T]):
    """Base three-state clinical wrapper enforcing known/unknown/not_applicable invariants."""

    model_config = ConfigDict(extra="forbid")
    allow_not_applicable: ClassVar[bool] = True
    expected_unit: ClassVar[str | None] = None

    state: FieldState
    value: T | None = None
    unit: StrictStr | None = None
    provenance: InputProvenance | None = None

    @model_validator(mode="after")
    def _validate_state_value_unit(self) -> "_TriStateField[T]":
        if not self.allow_not_applicable and self.state == FieldState.NOT_APPLICABLE:
            raise ValueError(
                f"{self.__class__.__name__} does not permit state='not_applicable'; use 'unknown' when undocumented."
            )
        if self.state == FieldState.KNOWN and self.value is None:
            raise ValueError(
                f"{self.__class__.__name__} with state='known' must include a non-null value."
            )
        if self.state in {FieldState.UNKNOWN, FieldState.NOT_APPLICABLE} and self.value is not None:
            raise ValueError(
                f"{self.__class__.__name__} with state='{self.state.value}' must have value=None."
            )
        if self.expected_unit is not None and self.state == FieldState.KNOWN:
            if self.unit is not None and self.unit != self.expected_unit:
                raise ValueError(
                    f"{self.__class__.__name__} requires unit='{self.expected_unit}', got '{self.unit}'."
                )
        return self


class _UniversalEnumField(_TriStateField[T], Generic[T]):
    allow_not_applicable: ClassVar[bool] = False


class _ApplicableEnumField(_TriStateField[T], Generic[T]):
    allow_not_applicable: ClassVar[bool] = True


StrictFiniteFloat = StrictFloat | StrictInt


class AgeYearsField(_TriStateField[StrictFiniteFloat]):
    """Age in years (0-120 physical sanity only; adult boundary remains provisional)."""

    allow_not_applicable: ClassVar[bool] = False
    expected_unit: ClassVar[str | None] = "years"

    @field_validator("value")
    @classmethod
    def _check_age_bounds(cls, v: StrictFiniteFloat | None) -> StrictFiniteFloat | None:
        if v is not None and (v < 0.0 or v > 120.0):
            raise ValueError("age_years must be between 0.0 and 120.0 years.")
        return v


class DaysSinceIndexVteField(_TriStateField[StrictInt]):
    """Elapsed days since index VTE diagnosis (>= 0)."""

    allow_not_applicable: ClassVar[bool] = True
    expected_unit: ClassVar[str | None] = "days"

    @field_validator("value")
    @classmethod
    def _check_days_bounds(cls, v: StrictInt | None) -> StrictInt | None:
        if v is not None and v < 0:
            raise ValueError("days_since_index_vte must be >= 0.")
        return v


class PlateletCountField(_TriStateField[StrictFiniteFloat]):
    """Platelet count in canonical unit 10^9/L (sanity bounds only)."""

    allow_not_applicable: ClassVar[bool] = False
    expected_unit: ClassVar[str | None] = "10^9/L"

    @field_validator("value")
    @classmethod
    def _check_platelet_bounds(cls, v: StrictFiniteFloat | None) -> StrictFiniteFloat | None:
        if v is not None and (v < 0.0 or v > 2000.0):
            raise ValueError("platelet_count_10e9_per_l must be between 0.0 and 2000.0 10^9/L.")
        return v


class SerumCreatinineField(_TriStateField[StrictFiniteFloat]):
    """Serum creatinine in mg/dL (sanity bounds only)."""

    allow_not_applicable: ClassVar[bool] = False
    expected_unit: ClassVar[str | None] = "mg/dL"

    @field_validator("value")
    @classmethod
    def _check_scr_bounds(cls, v: StrictFiniteFloat | None) -> StrictFiniteFloat | None:
        if v is not None and (v <= 0.0 or v > 30.0):
            raise ValueError("serum_creatinine_mg_dl must be > 0.0 and <= 30.0 mg/dL.")
        return v


class CreatinineClearanceField(_TriStateField[StrictFiniteFloat]):
    """Creatinine clearance in mL/min (sanity bounds only)."""

    allow_not_applicable: ClassVar[bool] = False
    expected_unit: ClassVar[str | None] = "mL/min"

    @field_validator("value")
    @classmethod
    def _check_crcl_bounds(cls, v: StrictFiniteFloat | None) -> StrictFiniteFloat | None:
        if v is not None and (v <= 0.0 or v > 300.0):
            raise ValueError("creatinine_clearance_ml_min must be > 0.0 and <= 300.0 mL/min.")
        return v


class MedicationListField(_TriStateField[list[NonEmptyStr]]):
    """Concurrent medication list (empty array permitted only with confirmed_complete)."""

    allow_not_applicable: ClassVar[bool] = False


class SyntheticCaseRequest(BaseModel):
    """Provisional WP5 synthetic patient-case request schema."""

    model_config = ConfigDict(extra="forbid")

    # Structural envelope (required; no implicit normal clinical defaults)
    synthetic_case_id: SyntheticCaseIdStr
    synthetic_data_attestation: Literal[True]
    schema_version: NonEmptyStr = "0.1.0-wp5"
    case_provenance: InputProvenance = Field(default_factory=InputProvenance)

    # Required provisional intake fields (must be supplied explicitly; pass state='unknown' if uncollected)
    clinical_question_type: _UniversalEnumField[ClinicalQuestionType]
    age_years: AgeYearsField
    adult_scope_status: _UniversalEnumField[AdultScopeStatus]
    cancer_diagnosis_status: _UniversalEnumField[CancerDiagnosisStatus]
    vte_diagnosis_status: _UniversalEnumField[VteDiagnosisStatus]
    currently_receiving_anticoagulation: _UniversalEnumField[AnticoagulationExposureStatus]
    active_bleeding_status: _UniversalEnumField[ActiveBleedingStatus]
    platelet_count_10e9_per_l: PlateletCountField
    pregnancy_status: _ApplicableEnumField[PregnancyValue]

    # Conditional, agent-specific, and optional contextual fields (omit cleanly OR pass explicit state)
    vte_event_context: _ApplicableEnumField[VteEventContext] | None = None
    days_since_index_vte: DaysSinceIndexVteField | None = None
    cancer_activity_status: _ApplicableEnumField[CancerActivityStatus] | None = None
    malignancy_category: _ApplicableEnumField[MalignancyCategory] | None = None
    cancer_primary_site: _ApplicableEnumField[CancerPrimarySite] | None = None
    gi_gu_involvement: _ApplicableEnumField[GiGuInvolvement] | None = None
    intracranial_malignancy_status: _ApplicableEnumField[IntracranialMalignancyStatus] | None = None
    vte_anatomical_category: _ApplicableEnumField[VteAnatomicalCategory] | None = None
    vte_presentation_mode: _ApplicableEnumField[VtePresentationMode] | None = None
    treatment_phase: _ApplicableEnumField[TreatmentPhase] | None = None
    concurrent_arterial_or_af_overlap: _UniversalEnumField[ConcurrentArterialOrAfOverlap] | None = (
        None
    )
    external_risk_score_supplied: _ApplicableEnumField[ExternalRiskScoreName] | None = None
    suspected_intracranial_haemorrhage: _UniversalEnumField[SuspectedIchStatus] | None = None
    serum_creatinine_mg_dl: SerumCreatinineField | None = None
    creatinine_clearance_ml_min: CreatinineClearanceField | None = None
    hepatic_function_status: _UniversalEnumField[HepaticFunctionStatus] | None = None
    mechanical_heart_valve_status: _UniversalEnumField[MechanicalValveStatus] | None = None
    queried_or_candidate_agent: _ApplicableEnumField[CandidateAgentQuery] | None = None
    concurrent_medications: MedicationListField | None = None
    medication_list_completeness: _UniversalEnumField[MedicationListCompleteness] | None = None

    @field_validator("synthetic_case_id")
    @classmethod
    def _validate_synthetic_case_id(cls, value: str) -> str:
        if not SYNTHETIC_CASE_ID_PATTERN.match(value):
            raise ValueError(
                "synthetic_case_id must be 1-64 chars containing only A-Z, a-z, 0-9, '_' or '-'."
            )
        if SUSPECTED_PHI_MARKERS.search(value):
            raise ValueError(
                "synthetic_case_id contains a forbidden PHI-like marker; provide a synthetic identifier."
            )
        return value

    @model_validator(mode="after")
    def _validate_conditional_rules(self) -> "SyntheticCaseRequest":
        # Empty concurrent_medications list requires explicit confirmed_complete
        if (
            self.concurrent_medications is not None
            and self.concurrent_medications.state == FieldState.KNOWN
            and len(self.concurrent_medications.value or []) == 0
        ):
            if (
                self.medication_list_completeness is None
                or self.medication_list_completeness.state != FieldState.KNOWN
                or self.medication_list_completeness.value
                != MedicationListCompleteness.CONFIRMED_COMPLETE
            ):
                raise ValueError(
                    "Empty concurrent_medications=[] requires medication_list_completeness='confirmed_complete'."
                )

        # VTE confirmed vs not_applicable on VTE-specific fields
        if (
            self.vte_diagnosis_status.state == FieldState.KNOWN
            and self.vte_diagnosis_status.value == VteDiagnosisStatus.OBJECTIVELY_CONFIRMED
        ):
            for fname in (
                "vte_event_context",
                "vte_anatomical_category",
                "vte_presentation_mode",
            ):
                field_obj = getattr(self, fname)
                if field_obj is not None and field_obj.state == FieldState.NOT_APPLICABLE:
                    raise ValueError(
                        f"{fname} cannot use state='not_applicable' when vte_diagnosis_status='objectively_confirmed'."
                    )

        # Cancer confirmed vs not_applicable on malignancy fields
        if (
            self.cancer_diagnosis_status.state == FieldState.KNOWN
            and self.cancer_diagnosis_status.value == CancerDiagnosisStatus.CONFIRMED
        ):
            for fname in ("cancer_activity_status", "malignancy_category", "intracranial_malignancy_status"):
                field_obj = getattr(self, fname)
                if field_obj is not None and field_obj.state == FieldState.NOT_APPLICABLE:
                    raise ValueError(
                        f"{fname} cannot use state='not_applicable' when cancer_diagnosis_status='confirmed'."
                    )

        return self


class ScopeStatus(str, Enum):
    """Scope status derived structurally without clinical rule interpretation."""

    PROVISIONAL_IN_SCOPE_PENDING_RULES = "provisional_in_scope_pending_rules"
    PROVISIONAL_OUT_OF_SCOPE_SIGNAL = "provisional_out_of_scope_signal"
    PROVISIONAL_UNRESOLVED_CLINICIAN_REVIEW = "provisional_scope_unresolved_clinician_review"
    INSUFFICIENT_DATA = "insufficient_data"


class ProcessingStatus(str, Enum):
    """Execution status of the walking-skeleton pipeline."""

    COMPLETED_MOCK_EVALUATION = "completed_mock_evaluation"
    COMPLETED_MOCK_EVALUATION_WITH_MISSING_DATA = "completed_mock_evaluation_with_missing_data"
    COMPLETED_MOCK_EVALUATION_WITH_CONTRADICTIONS = (
        "completed_mock_evaluation_with_contradictions"
    )
    OUT_OF_SCOPE_PROVISIONAL = "out_of_scope_provisional"


class MissingUnknownSummary(BaseModel):
    """Explicit state summary distinguishing known, unknown, not_applicable, and omitted fields."""

    model_config = ConfigDict(extra="forbid")

    known_fields: list[str]
    unknown_fields: list[str]
    not_applicable_fields: list[str]
    omitted_optional_fields: list[str]
    contradictions_detected: list[str]
    non_applicable_scores_flagged: list[str]
    lab_staleness_status: Literal["not_evaluated_policy_pending_wp7", "not_applicable"]


class MockRulesResult(BaseModel):
    """Non-clinical placeholder rules interface output (never emits 'safe')."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["not_configured"] = "not_configured"
    rules_loaded: Literal[False] = False
    clinical_rules_executed: Literal[False] = False
    rules_version: NonEmptyStr = "0.0.0-placeholder"
    clinical_safety_status: Literal["not_evaluated"] = "not_evaluated"
    message: NonEmptyStr


class MockRetrievalResult(BaseModel):
    """Non-clinical placeholder RAG output (returns empty citations without fabrication)."""

    model_config = ConfigDict(extra="forbid")

    status: Literal["not_configured"] = "not_configured"
    retrieval_executed: Literal[False] = False
    retrieval_version: NonEmptyStr = "0.0.0-placeholder"
    evidence_references: list[EvidenceReference] = Field(default_factory=list)
    message: NonEmptyStr


class CaseAuditMetadata(BaseModel):
    """Reproducible metadata generated without logging raw patient-like payloads."""

    model_config = ConfigDict(extra="forbid")

    synthetic_case_id: NonEmptyStr
    request_timestamp: datetime
    input_snapshot_hash: NonEmptyStr
    schema_version: NonEmptyStr
    app_version: NonEmptyStr
    rules_version_placeholder: NonEmptyStr
    retrieval_version_placeholder: NonEmptyStr
    response_hash: NonEmptyStr
    processing_status: ProcessingStatus
    raw_payload_logged: Literal[False] = False


class SyntheticCaseEvaluationResponse(BaseModel):
    """Research-only walking-skeleton response containing zero treatment recommendations."""

    model_config = ConfigDict(extra="forbid")

    case_id: NonEmptyStr
    processing_status: ProcessingStatus
    scope_status: ScopeStatus
    scope_reasons: list[str]
    missing_unknown_summary: MissingUnknownSummary
    mock_rules: MockRulesResult
    mock_retrieval: MockRetrievalResult
    human_review_status: Literal["pending_clinician_review"] = "pending_clinician_review"
    treatment_recommendation_emitted: Literal[False] = False
    research_notice: NonEmptyStr
    audit_metadata: CaseAuditMetadata
