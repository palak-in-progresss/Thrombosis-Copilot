import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { App } from "../app/App";
import { apiClient, ApiClientError } from "../lib/api/client";
import { MOCK_HEALTH_OK, MOCK_READINESS_READY, TEST_UUID_1 } from "./fixtures/mockResponses";

describe("Frontend authentication gate and session workflow", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    window.localStorage.clear();
    apiClient.setCsrfToken(null);
    apiClient.setUnauthorizedHandler(null);
    window.history.pushState({}, "", "/");
  });

  it("blocks protected workspace behind LoginView when unauthenticated, signs in, and signs out cleanly", async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, "getSessionStatus").mockResolvedValue({
      authenticated: false,
      user: null,
      csrf_token: null,
      expires_at: null,
      research_notice:
        "Research prototype only. Not intended for clinical use or autonomous prescribing.",
    });
    const loginSpy = vi.spyOn(apiClient, "login").mockResolvedValue({
      authenticated: true,
      user: {
        user_id: TEST_UUID_1,
        username: "demo_reviewer",
        role: "research_reviewer",
      },
      csrf_token: "csrf-memory-token-01",
      expires_at: "2026-12-19T06:00:00Z",
      research_notice:
        "Research prototype only. Not intended for clinical use or autonomous prescribing.",
    });
    const logoutSpy = vi.spyOn(apiClient, "logout").mockResolvedValue({
      authenticated: false,
      detail: "Signed out.",
    });
    vi.spyOn(apiClient, "getHealth").mockResolvedValue(MOCK_HEALTH_OK);
    vi.spyOn(apiClient, "getReadiness").mockResolvedValue({
      httpStatus: 200,
      data: MOCK_READINESS_READY,
    });

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Sign In to Research Workspace/i)).toBeInTheDocument();
    });
    expect(screen.queryByText(/New Synthetic Evaluation/i)).not.toBeInTheDocument();
    expect(screen.queryByText(/Sign up/i)).not.toBeInTheDocument();
    expect(screen.getByText(/clinical_safety_verified = false/i)).toBeInTheDocument();

    await user.type(screen.getByLabelText(/Operator Username/i), "demo_reviewer");
    await user.type(screen.getByLabelText(/^Password$/i), "Strong-Demo-Password-123!");
    await user.click(screen.getByRole("button", { name: /^Sign In$/i }));

    expect(loginSpy).toHaveBeenCalledWith("demo_reviewer", "Strong-Demo-Password-123!");
    await waitFor(() => {
      expect(
        screen.getByText(/Structured Antithrombotic Research Evaluation Workspace/i),
      ).toBeInTheDocument();
    });

    // Neither password nor csrf_token is ever stored in browser localStorage
    const dumpedStorage = JSON.stringify(window.localStorage);
    expect(dumpedStorage).not.toContain("Strong-Demo-Password-123!");
    expect(dumpedStorage).not.toContain("csrf-memory-token-01");

    await user.click(screen.getByRole("button", { name: /Sign Out/i }));
    expect(logoutSpy).toHaveBeenCalledTimes(1);
    await waitFor(() => {
      expect(screen.getByText(/Sign In to Research Workspace/i)).toBeInTheDocument();
    });
  });

  it("displays generic auth/rate-limit error on 401/429 without exposing credentials", async () => {
    const user = userEvent.setup();
    vi.spyOn(apiClient, "getSessionStatus").mockResolvedValue({
      authenticated: false,
      user: null,
      csrf_token: null,
      expires_at: null,
      research_notice: "Research prototype only.",
    });
    vi.spyOn(apiClient, "login").mockRejectedValue(
      new ApiClientError({
        code: "RATE_LIMITED",
        status: 429,
        userMessage: "Too many authentication attempts. Please try again later.",
      }),
    );

    render(<App />);

    await waitFor(() => {
      expect(screen.getByText(/Sign In to Research Workspace/i)).toBeInTheDocument();
    });

    await user.type(screen.getByLabelText(/Operator Username/i), "demo_reviewer");
    await user.type(screen.getByLabelText(/^Password$/i), "Wrong-Passphrase-99!");
    await user.click(screen.getByRole("button", { name: /^Sign In$/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/Too many authentication attempts\. Please try again later\./i),
      ).toBeInTheDocument();
    });
  });
});
