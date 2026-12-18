import { useMemo, useRef, useState } from "react";
import {
  AlertTriangle,
  ArrowLeft,
  ArrowRight,
  Check,
  FileCheck2,
  FlaskConical,
  Send,
} from "lucide-react";
import { EvaluationResultView } from "../../components/evaluation/EvaluationResultView";
import { TriStateFieldControl } from "../../components/forms/TriStateFieldControl";
import {
  Button,
  ErrorState,
  LoadingState,
  Panel,
  SectionHeader,
  StatusBadge,
} from "../../components/ui/Primitives";
import { apiClient, ApiClientError } from "../../lib/api/client";
import { saveRecentEvaluation } from "../../lib/storage/recentEvaluations";
import {
  buildSyntheticCasePayload,
  CLINICAL_FIELD_DEFINITIONS,
  createInitialCaseFormState,
  FIELD_META_BY_NAME,
  FORM_SECTIONS,
  SYNTHETIC_PRESETS,
  validateCaseForm,
  type FormSectionId,
  type SyntheticCaseFormState,
} from "../../lib/validation/caseSchema";
import type {
  DerivationMode,
  InputSourceType,
  OrchestratedEvaluationResponse,
} from "../../types/api";

type WorkflowStage = "edit" | "review" | "submitting" | "result";

function makePresetSuffix(): string {
  return String(Date.now()).slice(-6);
}

export function EvaluateCasePage() {
  const [form, setForm] = useState<SyntheticCaseFormState>(() =>
    createInitialCaseFormState(),
  );
  const [activeSection, setActiveSection] = useState<FormSectionId>("case_context");
  const [stage, setStage] = useState<WorkflowStage>("edit");
  const [reviewConfirmed, setReviewConfirmed] = useState(false);
  const [submitError, setSubmitError] = useState<{
    message: string;
    details: string[];
    isConflict: boolean;
  } | null>(null);
  const [evaluationResult, setEvaluationResult] =
    useState<OrchestratedEvaluationResponse | null>(null);

  const inFlightRef = useRef(false);
  const abortControllerRef = useRef<AbortController | null>(null);

  const validation = useMemo(() => validateCaseForm(form), [form]);

  const sectionStats = useMemo(() => {
    const map: Record<
      FormSectionId,
      { total: number; known: number; unknown: number; errorCount: number }
    > = {
      case_context: { total: 0, known: 0, unknown: 0, errorCount: 0 },
      cancer_context: { total: 0, known: 0, unknown: 0, errorCount: 0 },
      thrombosis_bleeding: { total: 0, known: 0, unknown: 0, errorCount: 0 },
      patient_characteristics: { total: 0, known: 0, unknown: 0, errorCount: 0 },
      laboratory_renal_hepatic: { total: 0, known: 0, unknown: 0, errorCount: 0 },
      medications: { total: 0, known: 0, unknown: 0, errorCount: 0 },
    };

    for (const meta of CLINICAL_FIELD_DEFINITIONS) {
      const bucket = map[meta.section];
      bucket.total += 1;
      const entry = form.fields[meta.name];
      if (entry.state === "known") {
        bucket.known += 1;
      } else if (entry.state === "unknown") {
        bucket.unknown += 1;
      }
      if (validation.fieldErrors[meta.name]) {
        bucket.errorCount += 1;
      }
    }

    if (
      validation.fieldErrors.synthetic_case_id ||
      validation.fieldErrors.synthetic_data_attestation
    ) {
      map.case_context.errorCount += 1;
    }

    return map;
  }, [form.fields, validation.fieldErrors]);

  const vteConfirmed =
    form.fields.vte_diagnosis_status.state === "known" &&
    form.fields.vte_diagnosis_status.rawValue === "objectively_confirmed";
  const cancerConfirmed =
    form.fields.cancer_diagnosis_status.state === "known" &&
    form.fields.cancer_diagnosis_status.rawValue === "confirmed";

  const activeFields = useMemo(
    () => CLINICAL_FIELD_DEFINITIONS.filter((f) => f.section === activeSection),
    [activeSection],
  );

  const handleLoadPreset = (presetId: string) => {
    const preset = SYNTHETIC_PRESETS.find((p) => p.id === presetId);
    if (!preset) {
      return;
    }
    const loaded = preset.apply(makePresetSuffix());
    setForm(loaded);
    setReviewConfirmed(false);
    setSubmitError(null);
    setEvaluationResult(null);
    setStage("edit");
  };

  const handleResetBlank = () => {
    abortControllerRef.current?.abort();
    inFlightRef.current = false;
    setForm(createInitialCaseFormState());
    setActiveSection("case_context");
    setReviewConfirmed(false);
    setSubmitError(null);
    setEvaluationResult(null);
    setStage("edit");
  };

  const handleDuplicateForNewId = () => {
    setForm((prev) => ({
      ...prev,
      syntheticCaseId: `${prev.syntheticCaseId || "SYNTH-CASE"}-COPY-${makePresetSuffix()}`.slice(
        0,
        64,
      ),
    }));
    setReviewConfirmed(false);
    setSubmitError(null);
    setEvaluationResult(null);
    setActiveSection("case_context");
    setStage("edit");
  };

  const handleProceedToReview = () => {
    setSubmitError(null);
    setReviewConfirmed(false);
    setStage("review");
  };

  const handleSubmitEvaluation = async () => {
    if (!validation.isValid || !reviewConfirmed) {
      return;
    }
    if (inFlightRef.current) {
      return;
    }

    inFlightRef.current = true;
    const controller = new AbortController();
    abortControllerRef.current = controller;
    setSubmitError(null);
    setStage("submitting");

    try {
      const payload = buildSyntheticCasePayload(form);
      const result = await apiClient.evaluateCase(payload, controller.signal);
      saveRecentEvaluation({
        audit_event_id: result.audit_event_id,
        synthetic_case_id: result.case_id,
        disposition: result.disposition,
        event_timestamp: result.event_timestamp,
        recorded_locally_at: new Date().toISOString(),
      });
      setEvaluationResult(result);
      setStage("result");
    } catch (err) {
      if (err instanceof ApiClientError) {
        setSubmitError({
          message: err.userMessage,
          details: err.validationDetails,
          isConflict: err.code === "CONFLICT",
        });
      } else {
        setSubmitError({
          message: "Evaluation request could not be completed.",
          details: [],
          isConflict: false,
        });
      }
      setStage("review");
    } finally {
      inFlightRef.current = false;
      abortControllerRef.current = null;
    }
  };

  const handleCancelInFlight = () => {
    abortControllerRef.current?.abort();
  };

  if (stage === "submitting") {
    return (
      <div className="space-y-4">
        <LoadingState
          title={`Submitting synthetic case ${form.syntheticCaseId} to backend orchestrator...`}
          description="Waiting for synchronous response from POST /api/v1/evaluations. Duplicate submissions are locked until this request resolves."
        />
        <Button variant="secondary" onClick={handleCancelInFlight}>
          Cancel Request
        </Button>
      </div>
    );
  }

  if (stage === "result" && evaluationResult) {
    return (
      <EvaluationResultView
        result={evaluationResult}
        showSafetyBanner={false}
        onStartNew={handleResetBlank}
        onEditClone={handleDuplicateForNewId}
      />
    );
  }

  if (stage === "review") {
    const knownList = CLINICAL_FIELD_DEFINITIONS.filter(
      (f) => form.fields[f.name].state === "known",
    );
    const unknownList = CLINICAL_FIELD_DEFINITIONS.filter(
      (f) => form.fields[f.name].state === "unknown",
    );
    const naList = CLINICAL_FIELD_DEFINITIONS.filter(
      (f) => form.fields[f.name].state === "not_applicable",
    );
    const omittedList = CLINICAL_FIELD_DEFINITIONS.filter(
      (f) => form.fields[f.name].state === "omitted",
    );

    const allErrorEntries = [
      ...Object.entries(validation.fieldErrors).map(([k, msg]) => ({
        field: k,
        message: msg as string,
      })),
    ];

    return (
      <div className="space-y-5">
        <Panel>
          <SectionHeader
            title="Pre-Submission Case Review"
            subtitle="Verify entered values, explicit unknown states, and omitted optional fields before persisting to PostgreSQL."
            action={
              <Button variant="secondary" onClick={() => setStage("edit")}>
                <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                Return to Editor
              </Button>
            }
          />
          <div className="space-y-5 p-5">
            {submitError ? (
              <ErrorState
                title={
                  submitError.isConflict
                    ? "Synthetic Case ID Conflict (HTTP 409)"
                    : "Evaluation Submission Failed"
                }
                message={submitError.message}
                details={submitError.details}
                action={
                  submitError.isConflict ? (
                    <Button
                      variant="secondary"
                      onClick={() => {
                        setActiveSection("case_context");
                        setStage("edit");
                      }}
                    >
                      Edit Synthetic Case ID
                    </Button>
                  ) : undefined
                }
              />
            ) : null}

            {!validation.isValid ? (
              <ErrorState
                title="Local Schema Validation Errors Must Be Resolved"
                message="Correct the items below before sending the payload to POST /api/v1/evaluations."
                details={allErrorEntries.map((e) => `${e.field}: ${e.message}`)}
              />
            ) : null}

            {validation.contradictionWarnings.length > 0 ? (
              <div className="rounded-md border border-[#D49A42] bg-[#FBF5E8] p-4 text-sm text-[#7A510E]">
                <p className="flex items-center gap-2 font-semibold">
                  <AlertTriangle className="h-4 w-4" aria-hidden="true" />
                  Potential Cross-Field Contradictions (Backend Will Flag)
                </p>
                <ul className="mt-1.5 list-disc space-y-1 pl-5 text-xs">
                  {validation.contradictionWarnings.map((w, idx) => (
                    <li key={`${idx}-${w}`}>{w}</li>
                  ))}
                </ul>
              </div>
            ) : null}

            <div className="grid grid-cols-1 gap-4 rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/50 p-4 sm:grid-cols-3">
              <div>
                <p className="text-xs font-medium text-[#4F5F5D]">Synthetic Case ID</p>
                <p className="mt-0.5 font-mono text-sm font-semibold text-[#173F46]">
                  {form.syntheticCaseId || "(Missing)"}
                </p>
              </div>
              <div>
                <p className="text-xs font-medium text-[#4F5F5D]">Synthetic Attestation</p>
                <p className="mt-0.5 text-sm font-medium text-[#243638]">
                  {form.syntheticDataAttestation ? "Confirmed (true)" : "Not confirmed"}
                </p>
              </div>
              <div>
                <p className="text-xs font-medium text-[#4F5F5D]">Schema / Provenance</p>
                <p className="mt-0.5 font-mono text-xs text-[#4F5F5D]">
                  {form.schemaVersion} · {form.inputSource}
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              {/* Entered (Known) */}
              <div className="rounded-md border border-[#DCE2DC] p-4">
                <h3 className="text-sm font-semibold text-[#173F46]">
                  Entered Information ({knownList.length} known)
                </h3>
                {knownList.length === 0 ? (
                  <p className="mt-2 text-xs text-[#4F5F5D]">
                    No fields are marked known.
                  </p>
                ) : (
                  <dl className="mt-3 divide-y divide-[#DCE2DC]/70 text-xs">
                    {knownList.map((meta) => {
                      const entry = form.fields[meta.name];
                      const displayVal =
                        meta.kind === "string_list"
                          ? entry.listValues.length > 0
                            ? entry.listValues.join(", ")
                            : "[] (empty list)"
                          : meta.unit
                            ? `${entry.rawValue} ${meta.unit}`
                            : entry.rawValue;
                      return (
                        <div
                          key={meta.name}
                          className="flex items-center justify-between gap-2 py-2"
                        >
                          <dt className="text-[#4F5F5D]">{meta.label}</dt>
                          <dd className="flex items-center gap-2 font-mono text-[#243638]">
                            <span>{displayVal}</span>
                            <button
                              type="button"
                              onClick={() => {
                                setActiveSection(meta.section);
                                setStage("edit");
                              }}
                              className="font-sans text-[11px] font-medium text-[#173F46] underline cursor-pointer"
                            >
                              Edit
                            </button>
                          </dd>
                        </div>
                      );
                    })}
                  </dl>
                )}
              </div>

              {/* Unknown / Not Applicable / Omitted */}
              <div className="space-y-4">
                <div className="rounded-md border border-[#D49A42]/60 bg-[#FBF5E8]/40 p-4">
                  <h3 className="text-sm font-semibold text-[#7A510E]">
                    Explicitly Unknown ({unknownList.length})
                  </h3>
                  <p className="mt-1 text-xs text-[#4F5F5D]">
                    Sent with <code className="font-mono">{`{"state": "unknown"}`}</code>. Never coerced to normal.
                  </p>
                  {unknownList.length > 0 ? (
                    <ul className="mt-2 space-y-1 text-xs">
                      {unknownList.map((meta) => (
                        <li
                          key={meta.name}
                          className="flex items-center justify-between gap-2"
                        >
                          <span>
                            {meta.label}{" "}
                            {meta.isCoreSafetyGate ? (
                              <strong className="text-[#8B3F28]">
                                (blocks downstream)
                              </strong>
                            ) : null}
                          </span>
                          <button
                            type="button"
                            onClick={() => {
                              setActiveSection(meta.section);
                              setStage("edit");
                            }}
                            className="text-[11px] font-medium text-[#173F46] underline cursor-pointer"
                          >
                            Edit
                          </button>
                        </li>
                      ))}
                    </ul>
                  ) : (
                    <p className="mt-2 text-xs text-[#4F5F5D]">None</p>
                  )}
                </div>

                <div className="rounded-md border border-[#DCE2DC] p-4 text-xs space-y-2">
                  <p className="font-semibold text-[#173F46]">
                    Not Applicable ({naList.length}) &amp; Omitted Optional ({omittedList.length})
                  </p>
                  <p className="text-[#4F5F5D]">
                    <strong>Not applicable:</strong>{" "}
                    {naList.length > 0 ? naList.map((f) => f.label).join(", ") : "None"}
                  </p>
                  <p className="text-[#4F5F5D]">
                    <strong>Omitted optional:</strong>{" "}
                    {omittedList.length > 0
                      ? omittedList.map((f) => f.label).join(", ")
                      : "None"}
                  </p>
                </div>
              </div>
            </div>

            {/* Explicit research confirmation */}
            <div className="rounded-md border border-[#C77A60]/70 bg-[#FAF0EC] p-4 space-y-3">
              <label className="flex cursor-pointer items-start gap-2.5 text-sm text-[#243638]">
                <input
                  type="checkbox"
                  checked={reviewConfirmed}
                  onChange={(e) => setReviewConfirmed(e.target.checked)}
                  className="mt-1 h-4 w-4 rounded border-[#C2CBC2] accent-[#173F46]"
                />
                <span>
                  I confirm this submission contains strictly <strong>synthetic research data</strong>{" "}
                  (no real patient PHI/PII), preserves unknown/not-applicable states, and
                  triggers a non-clinical mock evaluation persisted to the audit store.
                </span>
              </label>

              <div className="flex flex-wrap items-center justify-end gap-3">
                <Button variant="secondary" onClick={() => setStage("edit")}>
                  Back to Edit
                </Button>
                <Button
                  variant="primary"
                  disabled={!validation.isValid || !reviewConfirmed}
                  onClick={() => void handleSubmitEvaluation()}
                >
                  <Send className="h-4 w-4" aria-hidden="true" />
                  Submit Synthetic Evaluation
                </Button>
              </div>
            </div>
          </div>
        </Panel>
      </div>
    );
  }

  // Stage === "edit" (Screen 2)
  const totalKnown = Object.values(form.fields).filter((f) => f.state === "known").length;
  const totalUnknown = Object.values(form.fields).filter(
    (f) => f.state === "unknown",
  ).length;
  const totalErrorCount =
    Object.keys(validation.fieldErrors).length + validation.crossFieldErrors.length;

  return (
    <div className="space-y-5">
      {/* Synthetic Case Envelope & Sample Loader */}
      <Panel>
        <SectionHeader
          title="Synthetic Case Envelope & Provenance"
          subtitle="Provide a unique synthetic identifier and confirm synthetic-only data attestation."
          action={
            <Button variant="ghost" onClick={handleResetBlank} className="text-xs">
              Reset Form
            </Button>
          }
        />
        <div className="space-y-4 p-5">
          <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
            <div className="md:col-span-2">
              <label
                htmlFor="synthetic-case-id"
                className="block text-xs font-semibold text-[#173F46]"
              >
                Synthetic Case ID <span className="text-[#8B3F28]">*</span>
              </label>
              <input
                id="synthetic-case-id"
                type="text"
                value={form.syntheticCaseId}
                onChange={(e) =>
                  setForm((prev) => ({ ...prev, syntheticCaseId: e.target.value }))
                }
                placeholder="e.g. SYNTH-REV-2026-001"
                className="mt-1 w-full rounded-md border border-[#C2CBC2] bg-[#FEFEFC] px-3 py-2 font-mono text-sm text-[#243638]"
              />
              <p className="mt-1 text-[11px] text-[#4F5F5D]">
                1–64 chars (A–Z, a–z, 0–9, underscore, hyphen). Re-submitting an existing ID with changed inputs returns HTTP 409.
              </p>
              {validation.fieldErrors.synthetic_case_id ? (
                <p role="alert" className="mt-1 text-xs font-medium text-[#8E2D2D]">
                  {validation.fieldErrors.synthetic_case_id}
                </p>
              ) : null}
            </div>

            <div>
              <label
                htmlFor="case-input-source"
                className="block text-xs font-semibold text-[#173F46]"
              >
                Input Source
              </label>
              <select
                id="case-input-source"
                value={form.inputSource}
                onChange={(e) =>
                  setForm((prev) => ({
                    ...prev,
                    inputSource: e.target.value as InputSourceType,
                  }))
                }
                className="mt-1 w-full rounded-md border border-[#C2CBC2] bg-[#FEFEFC] px-3 py-2 text-sm text-[#243638]"
              >
                <option value="synthetic_reviewer_entry">synthetic_reviewer_entry</option>
                <option value="synthetic_vignette_import">synthetic_vignette_import</option>
                <option value="synthetic_red_team_suite">synthetic_red_team_suite</option>
                <option value="derived_internal">derived_internal</option>
              </select>
            </div>

            <div>
              <label
                htmlFor="case-derivation-mode"
                className="block text-xs font-semibold text-[#173F46]"
              >
                Derivation Mode
              </label>
              <select
                id="case-derivation-mode"
                value={form.derivationMode}
                onChange={(e) =>
                  setForm((prev) => ({
                    ...prev,
                    derivationMode: e.target.value as DerivationMode,
                  }))
                }
                className="mt-1 w-full rounded-md border border-[#C2CBC2] bg-[#FEFEFC] px-3 py-2 text-sm text-[#243638]"
              >
                <option value="explicitly_supplied">explicitly_supplied</option>
                <option value="derived">derived</option>
              </select>
            </div>
          </div>

          <div className="rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/60 px-3.5 py-2.5">
            <label className="flex cursor-pointer items-start gap-2.5 text-sm text-[#243638]">
              <input
                type="checkbox"
                checked={form.syntheticDataAttestation}
                onChange={(e) =>
                  setForm((prev) => ({
                    ...prev,
                    syntheticDataAttestation: e.target.checked,
                  }))
                }
                className="mt-1 h-4 w-4 rounded border-[#C2CBC2] accent-[#173F46]"
              />
              <span>
                <strong>Synthetic Data Attestation (Required):</strong> I attest this case
                represents synthetic research inputs only and contains no real patient
                identifiers, MRNs, SSNs, Aadhaar numbers, or clinical PHI.
              </span>
            </label>
            {validation.fieldErrors.synthetic_data_attestation ? (
              <p role="alert" className="mt-1 text-xs font-medium text-[#8E2D2D]">
                {validation.fieldErrors.synthetic_data_attestation}
              </p>
            ) : null}
          </div>

          {/* Explicit, manual-only synthetic preset loader */}
          <div className="border-t border-[#DCE2DC] pt-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="flex items-center gap-1.5 text-xs font-semibold text-[#4F5F5D]">
                <FlaskConical className="h-3.5 w-3.5" aria-hidden="true" />
                Load Contract-Documented Synthetic Preset (fills form for review; never submits automatically)
              </p>
            </div>
            <div className="mt-2 flex flex-wrap gap-2">
              {SYNTHETIC_PRESETS.map((preset) => (
                <button
                  key={preset.id}
                  type="button"
                  title={preset.description}
                  onClick={() => handleLoadPreset(preset.id)}
                  className="rounded border border-[#C2CBC2] bg-[#FEFEFC] px-2.5 py-1.5 text-xs font-medium text-[#173F46] hover:bg-[#DDEAE4]/60 cursor-pointer"
                >
                  {preset.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      </Panel>

      {/* Main sectioned workspace: Left nav + missing summary, Right active section fields */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
        <div className="space-y-4 lg:col-span-4">
          <Panel>
            <SectionHeader
              title="Intake Sections"
              subtitle={`${totalKnown} known · ${totalUnknown} unknown · ${totalErrorCount} error(s)`}
            />
            <nav aria-label="Case intake sections" className="divide-y divide-[#DCE2DC]">
              {FORM_SECTIONS.map((section) => {
                const stats = sectionStats[section.id];
                const isActive = activeSection === section.id;
                return (
                  <button
                    key={section.id}
                    type="button"
                    onClick={() => setActiveSection(section.id)}
                    className={`flex w-full items-start justify-between gap-2 px-4 py-3 text-left transition-colors cursor-pointer ${
                      isActive
                        ? "bg-[#DDEAE4]/60 border-l-4 border-[#173F46]"
                        : "hover:bg-[#F4F3EC]/70"
                    }`}
                  >
                    <div>
                      <p className="text-sm font-semibold text-[#173F46]">
                        {section.title}
                      </p>
                      <p className="mt-0.5 text-xs text-[#4F5F5D]">
                        {stats.known}/{stats.total} known · {stats.unknown} unknown
                      </p>
                    </div>
                    {stats.errorCount > 0 ? (
                      <StatusBadge tone="danger">{stats.errorCount} err</StatusBadge>
                    ) : stats.known === stats.total ? (
                      <Check className="mt-0.5 h-4 w-4 text-[#173F46]" aria-hidden="true" />
                    ) : null}
                  </button>
                );
              })}
            </nav>
          </Panel>

          {/* Visible Missing & Core Safety Gate Summary */}
          <Panel>
            <SectionHeader
              title="Missing & Safety Gate Summary"
              subtitle="Live view of explicit unknown fields and cross-field rules."
            />
            <div className="space-y-3 p-4 text-xs">
              <div>
                <p className="font-semibold text-[#7A510E]">
                  Core Safety Gate Unknown/Unset ({validation.coreSafetyUnknowns.length})
                </p>
                {validation.coreSafetyUnknowns.length > 0 ? (
                  <p className="mt-1 text-[#4F5F5D]">
                    Will trigger{" "}
                    <code className="font-mono">blocked_missing_data</code>:{" "}
                    {validation.coreSafetyUnknowns
                      .map((n) => FIELD_META_BY_NAME[n].label)
                      .join(", ")}
                  </p>
                ) : (
                  <p className="mt-1 text-[#173F46]">
                    All Core Safety Gate fields have explicit non-unknown entries.
                  </p>
                )}
              </div>

              {validation.optionalUnknowns.length > 0 ? (
                <div>
                  <p className="font-semibold text-[#7A510E]">
                    Optional Unknown ({validation.optionalUnknowns.length})
                  </p>
                  <p className="mt-1 text-[#4F5F5D]">
                    Will yield <code className="font-mono">degraded</code>:{" "}
                    {validation.optionalUnknowns
                      .map((n) => FIELD_META_BY_NAME[n].label)
                      .join(", ")}
                  </p>
                </div>
              ) : null}

              {validation.crossFieldErrors.length > 0 ? (
                <div className="rounded border border-[#C96B6B] bg-[#FBF0F0] p-2.5 text-[#8E2D2D]">
                  <p className="font-semibold">Cross-Field Constraint</p>
                  <ul className="mt-1 list-disc space-y-1 pl-4">
                    {validation.crossFieldErrors.map((err, i) => (
                      <li key={`${i}-${err}`}>{err}</li>
                    ))}
                  </ul>
                </div>
              ) : null}

              <Button
                variant="primary"
                onClick={handleProceedToReview}
                className="w-full"
              >
                <FileCheck2 className="h-4 w-4" aria-hidden="true" />
                Review Case Before Submission
              </Button>
            </div>
          </Panel>
        </div>

        {/* Active Section Controls */}
        <div className="lg:col-span-8">
          <Panel>
            {(() => {
              const secMeta = FORM_SECTIONS.find((s) => s.id === activeSection)!;
              const currentIndex = FORM_SECTIONS.findIndex((s) => s.id === activeSection);
              const prevSec = currentIndex > 0 ? FORM_SECTIONS[currentIndex - 1] : null;
              const nextSec =
                currentIndex < FORM_SECTIONS.length - 1
                  ? FORM_SECTIONS[currentIndex + 1]
                  : null;
              return (
                <>
                  <SectionHeader
                    title={secMeta.title}
                    subtitle={secMeta.description}
                    action={
                      <span className="text-xs font-medium text-[#4F5F5D] tabular-nums">
                        Section {currentIndex + 1} of {FORM_SECTIONS.length}
                      </span>
                    }
                  />
                  <div className="space-y-4 p-5">
                    {activeFields.map((meta) => {
                      const disallowsNA =
                        (vteConfirmed &&
                          (meta.name === "vte_event_context" ||
                            meta.name === "vte_anatomical_category" ||
                            meta.name === "vte_presentation_mode")) ||
                        (cancerConfirmed &&
                          (meta.name === "cancer_activity_status" ||
                            meta.name === "malignancy_category" ||
                            meta.name === "intracranial_malignancy_status"));

                      return (
                        <TriStateFieldControl
                          key={meta.name}
                          meta={meta}
                          entry={form.fields[meta.name]}
                          error={validation.fieldErrors[meta.name]}
                          conditionallyDisallowsNotApplicable={disallowsNA}
                          onChange={(nextEntry) =>
                            setForm((prev) => ({
                              ...prev,
                              fields: {
                                ...prev.fields,
                                [meta.name]: nextEntry,
                              },
                            }))
                          }
                        />
                      );
                    })}

                    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[#DCE2DC] pt-4">
                      <div>
                        {prevSec ? (
                          <Button
                            variant="secondary"
                            onClick={() => setActiveSection(prevSec.id)}
                          >
                            <ArrowLeft className="h-4 w-4" aria-hidden="true" />
                            {prevSec.title}
                          </Button>
                        ) : null}
                      </div>

                      <div className="flex flex-wrap items-center gap-2">
                        {nextSec ? (
                          <Button
                            variant="secondary"
                            onClick={() => setActiveSection(nextSec.id)}
                          >
                            <span>Next: {nextSec.title}</span>
                            <ArrowRight className="h-4 w-4" aria-hidden="true" />
                          </Button>
                        ) : null}
                        <Button variant="primary" onClick={handleProceedToReview}>
                          <span>Review Before Submission</span>
                          <ArrowRight className="h-4 w-4" aria-hidden="true" />
                        </Button>
                      </div>
                    </div>
                  </div>
                </>
              );
            })()}
          </Panel>
        </div>
      </div>
    </div>
  );
}
