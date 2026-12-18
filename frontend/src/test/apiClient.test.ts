import { describe, expect, it, vi } from "vitest";
import {
  ApiClientError,
  createApiClient,
  resolveApiBaseUrl,
} from "../lib/api/client";
import {
  MOCK_HEALTH_OK,
  MOCK_READINESS_READY,
  MOCK_READINESS_UNAVAILABLE,
  makeMockEvaluationResponse,
  makeMockReconstruction,
  TEST_UUID_1,
} from "./fixtures/mockResponses";
import {
  buildSyntheticCasePayload,
  SYNTHETIC_PRESETS,
} from "../lib/validation/caseSchema";

function jsonResponse(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status,
    headers: { "Content-Type": "application/json" },
  });
}

describe("API client", () => {
  it("resolves API base URL safely without trailing slashes", () => {
    expect(resolveApiBaseUrl("http://127.0.0.1:8000/")).toBe("http://127.0.0.1:8000");
    expect(resolveApiBaseUrl("")).toBe("");
  });

  it("handles /health, /ready (200 and 503), POST /api/v1/evaluations, and reconstruction success", async () => {
    const evalResp = makeMockEvaluationResponse();
    const recResp = makeMockReconstruction();
    const fetchMock = vi.fn<typeof fetch>(async (input) => {
      const url = String(input);
      if (url.endsWith("/health")) return jsonResponse(MOCK_HEALTH_OK, 200);
      if (url.endsWith("/ready")) return jsonResponse(MOCK_READINESS_READY, 200);
      if (url.endsWith("/api/v1/evaluations")) return jsonResponse(evalResp, 200);
      if (url.endsWith(`/api/v1/evaluations/${TEST_UUID_1}`))
        return jsonResponse(recResp, 200);
      throw new Error(`Unexpected URL: ${url}`);
    });

    const client = createApiClient({ baseUrl: "", fetchImpl: fetchMock });

    const health = await client.getHealth();
    expect(health.status).toBe("ok");

    const ready = await client.getReadiness();
    expect(ready.httpStatus).toBe(200);
    expect(ready.data.pgvector_version).toBe("0.8.7");

    const payload = buildSyntheticCasePayload(SYNTHETIC_PRESETS[0].apply("01"));
    const evaluated = await client.evaluateCase(payload);
    expect(evaluated.audit_event_id).toBe(TEST_UUID_1);
    expect(evaluated.clinical_safety_verified).toBe(false);

    const reconstructed = await client.getReconstructedEvaluation(TEST_UUID_1);
    expect(reconstructed.integrity_verified).toBe(true);
  });

  it("accepts HTTP 503 readiness JSON payload cleanly without throwing", async () => {
    const fetchMock = vi.fn<typeof fetch>(async () =>
      jsonResponse(MOCK_READINESS_UNAVAILABLE, 503),
    );
    const client = createApiClient({ baseUrl: "", fetchImpl: fetchMock });

    const probe = await client.getReadiness();
    expect(probe.httpStatus).toBe(503);
    expect(probe.data.status).toBe("not_ready");
    expect(probe.data.database_status).toBe("unavailable");
  });

  it("maps 409, 422, 500, 503, and network errors safely without tracebacks or secrets", async () => {
    const payload = buildSyntheticCasePayload(SYNTHETIC_PRESETS[0].apply("02"));

    const conflictClient = createApiClient({
      baseUrl: "",
      fetchImpl: async () =>
        jsonResponse(
          { detail: "Synthetic case ID already exists with a different canonical input hash." },
          409,
        ),
    });
    await expect(conflictClient.evaluateCase(payload)).rejects.toMatchObject({
      code: "CONFLICT",
      status: 409,
    });

    const validationClient = createApiClient({
      baseUrl: "",
      fetchImpl: async () =>
        jsonResponse(
          {
            detail: [
              {
                loc: ["body", "active_bleeding_status"],
                msg: "Field required",
                type: "missing",
              },
            ],
          },
          422,
        ),
    });
    try {
      await validationClient.evaluateCase(payload);
      throw new Error("Expected 422 error");
    } catch (err) {
      expect(err).toBeInstanceOf(ApiClientError);
      const apiErr = err as ApiClientError;
      expect(apiErr.code).toBe("VALIDATION_ERROR");
      expect(apiErr.validationDetails[0]).toContain("active_bleeding_status: Field required");
    }

    const integrityClient = createApiClient({
      baseUrl: "",
      fetchImpl: async () =>
        jsonResponse(
          { detail: "Stored audit record failed integrity verification." },
          500,
        ),
    });
    await expect(
      integrityClient.getReconstructedEvaluation(TEST_UUID_1),
    ).rejects.toMatchObject({
      code: "INTEGRITY_ERROR",
      status: 500,
    });

    const unsafeCredTracebackClient = createApiClient({
      baseUrl: "",
      fetchImpl: async () =>
        jsonResponse(
          {
            detail:
              "Traceback (most recent call last):\npostgresql://user:secret@host:5432/db",
          },
          503,
        ),
    });
    try {
      await unsafeCredTracebackClient.evaluateCase(payload);
      throw new Error("Expected 503 error");
    } catch (err) {
      const apiErr = err as ApiClientError;
      expect(apiErr.code).toBe("SERVICE_UNAVAILABLE");
      expect(apiErr.userMessage).not.toContain("secret");
      expect(apiErr.userMessage).not.toContain("Traceback");
    }

    const networkFailClient = createApiClient({
      baseUrl: "",
      fetchImpl: async () => {
        throw new TypeError("Failed to fetch");
      },
    });
    await expect(networkFailClient.getHealth()).rejects.toMatchObject({
      code: "NETWORK_UNREACHABLE",
      status: null,
    });
  });
});
