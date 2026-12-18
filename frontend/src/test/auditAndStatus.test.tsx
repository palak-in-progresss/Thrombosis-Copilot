import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { HistoryAuditPage } from "../features/audit/HistoryAuditPage";
import { SystemStatusPage } from "../features/system-status/SystemStatusPage";
import { WorkspacePage } from "../features/workspace/WorkspacePage";
import { apiClient, ApiClientError } from "../lib/api/client";
import type { SystemStatusSnapshot } from "../hooks/useSystemStatus";
import {
  MOCK_CASE_AUDIT_HISTORY,
  MOCK_HEALTH_OK,
  MOCK_PERSISTED_CASE,
  MOCK_READINESS_UNAVAILABLE,
  makeMockReconstruction,
  TEST_UUID_1,
} from "./fixtures/mockResponses";

describe("Historical audit reconstruction & readiness unavailable states", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
  });

  it("loads historical reconstruction via auditEventId and caseId without re-execution", async () => {
    vi.spyOn(apiClient, "getReconstructedEvaluation").mockResolvedValue(
      makeMockReconstruction(),
    );
    vi.spyOn(apiClient, "getPersistedCase").mockResolvedValue(MOCK_PERSISTED_CASE);
    vi.spyOn(apiClient, "getCaseAuditHistory").mockResolvedValue(
      MOCK_CASE_AUDIT_HISTORY,
    );

    render(
      <MemoryRouter initialEntries={[`/history?auditEventId=${TEST_UUID_1}&caseId=SYNTH-HIST-01`]}>
        <HistoryAuditPage />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(
        screen.getByText(/Reconstructed Evaluation — SYNTH-HIST-01/i),
      ).toBeInTheDocument();
    });

    expect(screen.getByText(/integrity_verified = true/i)).toBeInTheDocument();
    expect(screen.getByText(/integrity_verified_all = true/i)).toBeInTheDocument();
    expect(screen.getByText(/LLM text omitted:/i)).toBeInTheDocument();
  });

  it("renders prominent warning when historical reconstruction fails integrity check (HTTP 500)", async () => {
    vi.spyOn(apiClient, "getReconstructedEvaluation").mockRejectedValue(
      new ApiClientError({
        code: "INTEGRITY_ERROR",
        status: 500,
        userMessage: "Stored audit record failed integrity verification.",
      }),
    );

    render(
      <MemoryRouter initialEntries={[`/history?auditEventId=${TEST_UUID_1}`]}>
        <HistoryAuditPage />
      </MemoryRouter>,
    );

    await waitFor(() => {
      expect(
        screen.getByText(/Audit Integrity Verification Failure \(HTTP 500\)/i),
      ).toBeInTheDocument();
    });
    expect(
      screen.getByText(/Stored audit record failed integrity verification\./i),
    ).toBeInTheDocument();
  });

  it("renders readiness unavailable / 503 states honestly on System Status and Workspace", () => {
    const unavailableSnapshot: SystemStatusSnapshot = {
      health: MOCK_HEALTH_OK,
      readiness: MOCK_READINESS_UNAVAILABLE,
      readinessHttpStatus: 503,
      loading: false,
      errorMessage: null,
      lastCheckedAt: "2026-12-18T10:00:00Z",
      lastSuccessAt: "2026-12-18T10:00:00Z",
      refresh: vi.fn(),
    };

    const { rerender } = render(
      <MemoryRouter>
        <SystemStatusPage systemStatus={unavailableSnapshot} />
      </MemoryRouter>,
    );

    expect(screen.getByText("not_ready (HTTP 503)")).toBeInTheDocument();
    expect(screen.getByText("unavailable")).toBeInTheDocument();
    expect(screen.getByText(/Technical Readiness != Clinical Readiness/i)).toBeInTheDocument();

    rerender(
      <MemoryRouter>
        <WorkspacePage systemStatus={unavailableSnapshot} />
      </MemoryRouter>,
    );

    expect(screen.getByText(/Recent Evaluations \(Browser-Local References\)/i)).toBeInTheDocument();
    expect(screen.getByText(/not_ready/i)).toBeInTheDocument();
  });
});
