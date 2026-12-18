import { describe, expect, it } from "vitest";
import {
  buildSyntheticCasePayload,
  createInitialCaseFormState,
  SYNTHETIC_PRESETS,
  validateCaseForm,
} from "../lib/validation/caseSchema";

describe("Synthetic case validation and tri-state preservation", () => {
  it("initializes required fields to explicit unknown rather than normal clinical defaults", () => {
    const initial = createInitialCaseFormState();
    expect(initial.fields.active_bleeding_status.state).toBe("unknown");
    expect(initial.fields.pregnancy_status.state).toBe("unknown");
    expect(initial.fields.clinical_question_type.state).toBe("unknown");
    expect(initial.fields.hepatic_function_status.state).toBe("omitted");
    expect(initial.syntheticDataAttestation).toBe(false);
  });

  it("preserves unknown and not_applicable distinctly in serialized JSON payloads", () => {
    const blockedForm = SYNTHETIC_PRESETS[1].apply("01");
    const blockedValidation = validateCaseForm(blockedForm);
    expect(blockedValidation.isValid).toBe(true);
    expect(blockedValidation.coreSafetyUnknowns).toContain("active_bleeding_status");

    const payload = buildSyntheticCasePayload(blockedForm);
    expect(payload.active_bleeding_status).toEqual({ state: "unknown" });
    expect(payload.pregnancy_status).toEqual({ state: "not_applicable" });
    expect(payload.age_years).toEqual({ state: "known", value: 68, unit: "years" });
    expect(payload).not.toHaveProperty("hepatic_function_status");
  });

  it("enforces PHI rejection, attestation, bounds, and conditional rules matching backend Pydantic schema", () => {
    const form = SYNTHETIC_PRESETS[0].apply("02");
    form.syntheticCaseId = "MRN-12345";
    form.syntheticDataAttestation = false;
    form.fields.platelet_count_10e9_per_l = {
      state: "known",
      rawValue: "2500",
      listValues: [],
    };
    form.fields.concurrent_medications = {
      state: "known",
      rawValue: "",
      listValues: [],
    };
    form.fields.vte_event_context = {
      state: "not_applicable",
      rawValue: "",
      listValues: [],
    };

    const report = validateCaseForm(form);
    expect(report.isValid).toBe(false);
    expect(report.fieldErrors.synthetic_case_id).toMatch(/PHI marker/i);
    expect(report.fieldErrors.synthetic_data_attestation).toBeDefined();
    expect(report.fieldErrors.platelet_count_10e9_per_l).toContain("<= 2000");
    expect(report.crossFieldErrors.some((msg) => msg.includes("confirmed_complete"))).toBe(
      true,
    );
    expect(
      report.crossFieldErrors.some((msg) =>
        msg.includes("cannot use 'not_applicable' when VTE diagnosis is objectively confirmed"),
      ),
    ).toBe(true);
  });
});
