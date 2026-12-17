"""Structural scope and data-state analysis without clinical rule interpretation."""

from app.schemas.case import (
    ActiveBleedingStatus,
    AdultScopeStatus,
    AnticoagulationExposureStatus,
    CancerActivityStatus,
    CancerDiagnosisStatus,
    ClinicalQuestionType,
    ConcurrentArterialOrAfOverlap,
    ExternalRiskScoreName,
    MalignancyCategory,
    MissingUnknownSummary,
    ProcessingStatus,
    ScopeStatus,
    SuspectedIchStatus,
    SyntheticCaseRequest,
    TreatmentPhase,
    VteDiagnosisStatus,
    VteEventContext,
    _TriStateField,
)
from app.schemas.evaluation import FieldState

_CLINICAL_FIELD_NAMES: tuple[str, ...] = (
    "clinical_question_type",
    "age_years",
    "adult_scope_status",
    "cancer_diagnosis_status",
    "vte_diagnosis_status",
    "currently_receiving_anticoagulation",
    "active_bleeding_status",
    "platelet_count_10e9_per_l",
    "pregnancy_status",
    "vte_event_context",
    "days_since_index_vte",
    "cancer_activity_status",
    "malignancy_category",
    "cancer_primary_site",
    "gi_gu_involvement",
    "intracranial_malignancy_status",
    "vte_anatomical_category",
    "vte_presentation_mode",
    "treatment_phase",
    "concurrent_arterial_or_af_overlap",
    "external_risk_score_supplied",
    "suspected_intracranial_haemorrhage",
    "serum_creatinine_mg_dl",
    "creatinine_clearance_ml_min",
    "hepatic_function_status",
    "mechanical_heart_valve_status",
    "queried_or_candidate_agent",
    "concurrent_medications",
    "medication_list_completeness",
)


def _known_value(request: SyntheticCaseRequest, field_name: str):
    obj = getattr(request, field_name)
    if isinstance(obj, _TriStateField) and obj.state == FieldState.KNOWN:
        return obj.value
    return None


def summarize_missing_and_states(request: SyntheticCaseRequest) -> MissingUnknownSummary:
    """Classify every clinical field strictly as known, unknown, not_applicable, or omitted."""
    known_fields: list[str] = []
    unknown_fields: list[str] = []
    not_applicable_fields: list[str] = []
    omitted_optional_fields: list[str] = []

    for field_name in _CLINICAL_FIELD_NAMES:
        field_obj = getattr(request, field_name)
        if field_obj is None:
            omitted_optional_fields.append(field_name)
        elif field_obj.state == FieldState.KNOWN:
            known_fields.append(field_name)
        elif field_obj.state == FieldState.UNKNOWN:
            unknown_fields.append(field_name)
        elif field_obj.state == FieldState.NOT_APPLICABLE:
            not_applicable_fields.append(field_name)

    contradictions: list[str] = []
    cancer_dx = _known_value(request, "cancer_diagnosis_status")
    cancer_act = _known_value(request, "cancer_activity_status")
    if cancer_dx == CancerDiagnosisStatus.ABSENT and cancer_act in {
        CancerActivityStatus.ACTIVE,
        CancerActivityStatus.RECURRENT_OR_METASTATIC,
        CancerActivityStatus.REMISSION_HISTORY,
    }:
        contradictions.append(
            f"cancer_diagnosis_status='absent' conflicts with cancer_activity_status='{cancer_act.value}'."
        )

    vte_dx = _known_value(request, "vte_diagnosis_status")
    vte_ctx = _known_value(request, "vte_event_context")
    if vte_dx == VteDiagnosisStatus.ABSENT and vte_ctx in {
        VteEventContext.ACUTE_INITIAL,
        VteEventContext.EXTENDED_FOLLOWUP,
        VteEventContext.RECURRENT_OFF_THERAPY,
        VteEventContext.BREAKTHROUGH_ON_THERAPY,
    }:
        contradictions.append(
            f"vte_diagnosis_status='absent' conflicts with vte_event_context='{vte_ctx.value}'."
        )

    bleeding = _known_value(request, "active_bleeding_status")
    ich = _known_value(request, "suspected_intracranial_haemorrhage")
    if bleeding == ActiveBleedingStatus.ABSENT and ich == SuspectedIchStatus.ACTIVE_OR_SUSPECTED:
        contradictions.append(
            "active_bleeding_status='absent' conflicts with suspected_intracranial_haemorrhage='active_or_suspected'."
        )

    on_ac = _known_value(request, "currently_receiving_anticoagulation")
    if on_ac == AnticoagulationExposureStatus.NO and vte_ctx == VteEventContext.BREAKTHROUGH_ON_THERAPY:
        contradictions.append(
            "currently_receiving_anticoagulation='no' conflicts with vte_event_context='breakthrough_on_therapy'."
        )

    q_type = _known_value(request, "clinical_question_type")
    phase = _known_value(request, "treatment_phase")
    if (
        q_type == ClinicalQuestionType.ACUTE_VTE_TREATMENT
        and phase == TreatmentPhase.EXTENDED
    ) or (
        q_type == ClinicalQuestionType.EXTENDED_VTE_TREATMENT
        and phase == TreatmentPhase.ACUTE
    ):
        contradictions.append(
            f"clinical_question_type='{q_type.value}' conflicts with treatment_phase='{phase.value}'."
        )

    non_applicable_scores: list[str] = []
    score_val = _known_value(request, "external_risk_score_supplied")
    if score_val is not None and score_val != ExternalRiskScoreName.NONE_SUPPLIED:
        non_applicable_scores.append(
            f"WP4-NA-001: external score '{score_val.value}' is not applicable to acute Topic 6 VTE treatment."
        )

    has_lab_values = any(
        _known_value(request, lab_field) is not None
        for lab_field in (
            "platelet_count_10e9_per_l",
            "serum_creatinine_mg_dl",
            "creatinine_clearance_ml_min",
        )
    )
    lab_staleness_status = (
        "not_evaluated_policy_pending_wp7" if has_lab_values else "not_applicable"
    )

    return MissingUnknownSummary(
        known_fields=known_fields,
        unknown_fields=unknown_fields,
        not_applicable_fields=not_applicable_fields,
        omitted_optional_fields=omitted_optional_fields,
        contradictions_detected=contradictions,
        non_applicable_scores_flagged=non_applicable_scores,
        lab_staleness_status=lab_staleness_status,
    )


def assess_structural_scope(
    request: SyntheticCaseRequest,
    missing_summary: MissingUnknownSummary,
) -> tuple[ScopeStatus, list[str], ProcessingStatus]:
    """Determine structural scope status purely from supplied explicit states."""
    reasons: list[str] = []

    q_type = _known_value(request, "clinical_question_type")
    adult_status = _known_value(request, "adult_scope_status")
    cancer_dx = _known_value(request, "cancer_diagnosis_status")
    cancer_act = _known_value(request, "cancer_activity_status")
    vte_dx = _known_value(request, "vte_diagnosis_status")
    vte_ctx = _known_value(request, "vte_event_context")
    malig_cat = _known_value(request, "malignancy_category")
    overlap = _known_value(request, "concurrent_arterial_or_af_overlap")

    # 1. Explicit structural out-of-scope signals (Phase 0 / WP4 provisional boundaries)
    out_of_scope_reasons: list[str] = []
    if q_type in {
        ClinicalQuestionType.PRIMARY_PROPHYLAXIS,
        ClinicalQuestionType.NON_VTE_INDICATION,
        ClinicalQuestionType.OTHER_DEFERRED_TOPIC,
    }:
        out_of_scope_reasons.append(
            f"clinical_question_type='{q_type.value}' exits acute ASH Topic 6 scope."
        )
    if adult_status == AdultScopeStatus.PAEDIATRIC_CANDIDATE:
        out_of_scope_reasons.append(
            "adult_scope_status='paediatric_candidate' is provisionally outside adult Topic 6 scope."
        )
    if cancer_dx == CancerDiagnosisStatus.ABSENT:
        out_of_scope_reasons.append(
            "cancer_diagnosis_status='absent' exits cancer-associated thrombosis scope."
        )
    if cancer_act == CancerActivityStatus.REMISSION_HISTORY:
        out_of_scope_reasons.append(
            "cancer_activity_status='remission_history' falls outside active-cancer scope (provisional WP4-EXC-002)."
        )
    if vte_dx == VteDiagnosisStatus.ABSENT:
        out_of_scope_reasons.append(
            "vte_diagnosis_status='absent' exits established acute VTE treatment scope."
        )

    if out_of_scope_reasons:
        return (
            ScopeStatus.PROVISIONAL_OUT_OF_SCOPE_SIGNAL,
            out_of_scope_reasons,
            ProcessingStatus.OUT_OF_SCOPE_PROVISIONAL,
        )

    # 2. Insufficient structural scope data
    if (
        q_type is None
        or adult_status is None
        or cancer_dx is None
        or cancer_dx == CancerDiagnosisStatus.SUSPECTED_PENDING_WORKUP
        or vte_dx is None
        or vte_dx == VteDiagnosisStatus.SUSPECTED_PENDING_IMAGING
        or cancer_act is None
        or cancer_act == CancerActivityStatus.UNCERTAIN_WORKUP
    ):
        reasons.append(
            "Required scope confirmation fields are unknown or pending diagnostic workup; pathway fit cannot be confirmed."
        )
        return (
            ScopeStatus.INSUFFICIENT_DATA,
            reasons,
            ProcessingStatus.COMPLETED_MOCK_EVALUATION_WITH_MISSING_DATA,
        )

    # 3. Unresolved overlap/phase/context items flagged in WP4 DRAFT v0.2
    unresolved_reasons: list[str] = []
    if q_type == ClinicalQuestionType.EXTENDED_VTE_TREATMENT:
        unresolved_reasons.append("Extended (>6 month) phase remains unresolved in WP4-Q-03.")
    if vte_ctx == VteEventContext.BREAKTHROUGH_ON_THERAPY:
        unresolved_reasons.append(
            "Breakthrough VTE on therapy (WP4-POP-005) requires clinician criteria under WP4-Q-06."
        )
    if malig_cat in {
        MalignancyCategory.HAEMATOLOGIC_MALIGNANCY,
        MalignancyCategory.BOTH_SOLID_AND_HAEMATOLOGIC,
    }:
        unresolved_reasons.append(
            "Haematologic malignancy overlaps deferred Topic 4 (WP4-EXC-006 / WP4-Q-02 / WP4-Q-09)."
        )
    if overlap in {
        ConcurrentArterialOrAfOverlap.ATRIAL_FIBRILLATION,
        ConcurrentArterialOrAfOverlap.ARTERIAL_DISEASE_TOPIC2,
        ConcurrentArterialOrAfOverlap.BOTH_AF_AND_ARTERIAL,
    }:
        unresolved_reasons.append(
            "Concurrent atrial fibrillation / arterial disease overlap (WP4-POP-006) awaits WP4-Q-02."
        )

    if unresolved_reasons:
        scope_status = ScopeStatus.PROVISIONAL_UNRESOLVED_CLINICIAN_REVIEW
        reasons.extend(unresolved_reasons)
    else:
        scope_status = ScopeStatus.PROVISIONAL_IN_SCOPE_PENDING_RULES
        reasons.append(
            "Explicit structural inputs match provisional ASH Topic 6 intake boundary; "
            "clinical rules remain unconfigured and this structural label does not establish "
            "clinical eligibility, safety, or treatment suitability."
        )

    if missing_summary.contradictions_detected:
        processing_status = ProcessingStatus.COMPLETED_MOCK_EVALUATION_WITH_CONTRADICTIONS
    elif missing_summary.unknown_fields:
        processing_status = ProcessingStatus.COMPLETED_MOCK_EVALUATION_WITH_MISSING_DATA
    else:
        processing_status = ProcessingStatus.COMPLETED_MOCK_EVALUATION

    return scope_status, reasons, processing_status
