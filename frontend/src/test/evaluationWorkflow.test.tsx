import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { EvaluateCasePage } from "../features/synthetic-case/EvaluateCasePage";
import { EvaluationResultView } from "../components/evaluation/EvaluationResultView";
import { TriStateFieldControl } from "../components/forms/TriStateFieldControl";
import { FIELD_META_BY_NAME } from "../lib/validation/caseSchema";
import { apiClient } from "../lib/api/client";
import { makeMockEvaluationResponse } from "./fixtures/mockResponses";

describe("Evaluation workflow & results UI", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  it("validates unknown/known states, enforces review confirmation, and prevents duplicate POST submissions", async () => {
    const user = userEvent.setup();
    let resolvePost!: (val: ReturnType<typeof makeMockEvaluationResponse>) => void;
    const postPromise = new Promise<ReturnType<typeof makeMockEvaluationResponse>>(
      (resolve) => {
        resolvePost = resolve;
      },
    );
    const evalSpy = vi.spyOn(apiClient, "evaluateCase").mockReturnValue(postPromise);

    render(
      <MemoryRouter>
        <EvaluateCasePage />
      </MemoryRouter>,
    );

    // Load Sample A explicitly (never auto-submits)
    await user.click(
      screen.getByRole("button", { name: /Sample A — Complete Structural Intake/i }),
    );
    expect(evalSpy).not.toHaveBeenCalled();

    // Proceed to pre-submission review
    await user.click(
      screen.getByRole("button", { name: /Review Case Before Submission/i }),
    );
    expect(screen.getByText("Pre-Submission Case Review")).toBeInTheDocument();

    const submitBtn = screen.getByRole("button", {
      name: /Submit Synthetic Evaluation/i,
    });
    expect(submitBtn).toBeDisabled();

    // Confirm research attestation checkbox on review screen
    await user.click(
      screen.getByRole("checkbox", {
        name: /I confirm this submission contains strictly synthetic research data/i,
      }),
    );
    expect(submitBtn).toBeEnabled();

    // Click submit — transitions to loading state immediately so duplicate click cannot fire second POST
    await user.click(submitBtn);
    expect(evalSpy).toHaveBeenCalledTimes(1);
    expect(screen.getByRole("status")).toHaveTextContent(
      /Duplicate submissions are locked/i,
    );

    // Resolve request -> transitions to Screen 5 Results
    resolvePost(makeMockEvaluationResponse());
    await waitFor(() => {
      expect(
        screen.getByText(/Evaluation Outcome — SYNTH-TEST-01/i),
      ).toBeInTheDocument();
    });

    // Safety banner invariants visible
    expect(screen.getByText(/clinical_safety_verified = false/i)).toBeInTheDocument();
    expect(
      screen.getByText(/treatment_recommendation_emitted = false/i),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/human_review_status = pending_clinician_review/i),
    ).toBeInTheDocument();
  });

  it("renders all five backend dispositions accurately without green safe/approved clinical badges", () => {
    const dispositions = [
      { code: "completed_mock_only" as const, text: "Mock Pipeline Completed (Unverified)" },
      { code: "blocked_missing_data" as const, text: "Blocked — Missing Required Data" },
      { code: "refused" as const, text: "Refused — Out of Scope / Safety Gate" },
      { code: "degraded" as const, text: "Degraded — Uncertainty / Partial Outcome" },
      { code: "failed" as const, text: "Failed — Component Execution Error" },
    ];

    for (const item of dispositions) {
      const mock = makeMockEvaluationResponse({ disposition: item.code });
      const { unmount } = render(
        <MemoryRouter>
          <EvaluationResultView result={mock} />
        </MemoryRouter>,
      );

      expect(screen.getAllByText(item.text).length).toBeGreaterThan(0);
      expect(screen.getAllByText(item.code).length).toBeGreaterThan(0);
      expect(screen.queryByText(/clinically approved/i)).not.toBeInTheDocument();
      expect(screen.queryByText(/clinically safe/i)).not.toBeInTheDocument();
      unmount();
    }
  });

  it("renders skipped retrieval and empty retrieval distinctly and never fabricates citations", () => {
    const skippedResp = makeMockEvaluationResponse({
      disposition: "blocked_missing_data",
      component_statuses: {
        rules_status: "skipped",
        retrieval_status: "skipped",
        llm_status: "skipped",
        verification_status: "skipped",
      },
      retrieval_result: {
        status: "skipped",
        corpus_version: "0.1.0-m6",
        retrieval_method: "bm25",
        executed: false,
        total_candidates: 0,
        items: [],
        incomplete_reason: "Skipped due to unknown active_bleeding_status.",
        error_message: null,
      },
      llm_response: {
        status: "skipped",
        generated_content: null,
        structured_payload: null,
        model_id: "mock-non-clinical-v0",
        provider_id: "mock",
        model_revision: "local-mock",
        prompt_version: "0.0.0-placeholder",
        structured_output_status: "not_evaluated",
        usage: null,
        latency_ms: null,
        error: null,
      },
      verification_result: {
        status: "skipped",
        verifier_id: "mock_claim_verifier",
        verifier_version: "0.0.0-placeholder",
        verification_method: "mock_not_evaluated",
        results: [],
        error_message: null,
      },
    });

    const { rerender } = render(
      <MemoryRouter>
        <EvaluationResultView result={skippedResp} />
      </MemoryRouter>,
    );

    expect(screen.getByText("Evidence retrieval was skipped")).toBeInTheDocument();
    expect(screen.queryByText(/SRC-ADD-008/i)).not.toBeInTheDocument();

    const emptyResp = makeMockEvaluationResponse({
      disposition: "degraded",
      component_statuses: {
        rules_status: "not_configured",
        retrieval_status: "empty",
        llm_status: "success",
        verification_status: "completed",
      },
      retrieval_result: {
        status: "empty",
        corpus_version: "0.1.0-m6",
        retrieval_method: "bm25",
        executed: true,
        total_candidates: 0,
        items: [],
        incomplete_reason: null,
        error_message: null,
      },
    });

    rerender(
      <MemoryRouter>
        <EvaluationResultView result={emptyResp} />
      </MemoryRouter>,
    );
    expect(screen.getByText("No matching approved evidence found")).toBeInTheDocument();
  });

  it("displays verified evidence provenance attributes when returned", () => {
    const resp = makeMockEvaluationResponse();
    render(
      <MemoryRouter>
        <EvaluationResultView result={resp} />
      </MemoryRouter>,
    );

    expect(
      screen.getByText("Verified CC BY 4.0 Synthetic Corpus Fixture"),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/supports_claim_verified = false/i),
    ).toBeInTheDocument();
    expect(screen.getByText(/Licence: CC BY 4.0/i)).toBeInTheDocument();
    expect(
      screen.getByText(/Derived test summary passage from verified CC BY 4.0 corpus fixture\./i),
    ).toBeInTheDocument();
  });

  it("associates field label with control only in known state across all four tri-state modes", () => {
    const meta = FIELD_META_BY_NAME.treatment_phase;
    const onChange = vi.fn();
    const { container, rerender } = render(
      <TriStateFieldControl
        meta={meta}
        entry={{ state: "known", rawValue: "acute", listValues: [] }}
        onChange={onChange}
      />,
    );

    const control = screen.getByLabelText("Treatment Phase");
    expect(control).toHaveAttribute("id", "field-treatment_phase-input");
    expect(
      container.querySelector('label[for="field-treatment_phase-input"]'),
    ).toBeInTheDocument();

    for (const nonKnownState of ["unknown", "not_applicable", "omitted"] as const) {
      rerender(
        <TriStateFieldControl
          meta={meta}
          entry={{ state: nonKnownState, rawValue: "", listValues: [] }}
          onChange={onChange}
        />,
      );

      expect(container.querySelector("label")).toBeNull();
      expect(
        document.getElementById("field-treatment_phase-input"),
      ).toBeNull();
      expect(screen.getByText("Treatment Phase")).toBeInTheDocument();
      expect(
        screen.getByRole("group", { name: "Treatment Phase knowledge state" }),
      ).toBeInTheDocument();
    }
  });
});
