import type {
  CaseAuditHistoryResponse,
  FastApiValidationIssue,
  HealthResponse,
  OrchestratedEvaluationResponse,
  PersistedCaseResponse,
  ReadinessResponse,
  ReconstructedEvaluationResponse,
  RootResponse,
  SyntheticCaseRequest,
} from "../../types/api";

export type ApiErrorCode =
  | "NETWORK_UNREACHABLE"
  | "REQUEST_ABORTED"
  | "NOT_FOUND"
  | "CONFLICT"
  | "VALIDATION_ERROR"
  | "INTEGRITY_ERROR"
  | "SERVICE_UNAVAILABLE"
  | "HTTP_ERROR"
  | "INVALID_RESPONSE";

export class ApiClientError extends Error {
  readonly code: ApiErrorCode;
  readonly status: number | null;
  readonly userMessage: string;
  readonly validationDetails: string[];
  readonly payload?: unknown;

  constructor(options: {
    code: ApiErrorCode;
    status: number | null;
    userMessage: string;
    validationDetails?: string[];
    payload?: unknown;
  }) {
    super(options.userMessage);
    this.name = "ApiClientError";
    this.code = options.code;
    this.status = options.status;
    this.userMessage = options.userMessage;
    this.validationDetails = options.validationDetails ?? [];
    this.payload = options.payload;
  }
}

export function resolveApiBaseUrl(configuredBaseUrl?: string): string {
  const raw =
    configuredBaseUrl !== undefined
      ? configuredBaseUrl
      : (import.meta.env.VITE_API_BASE_URL ?? "");
  return raw.trim().replace(/\/+$/, "");
}

function buildUrl(baseUrl: string, path: string): string {
  const cleanPath = path.startsWith("/") ? path : `/${path}`;
  return baseUrl ? `${baseUrl}${cleanPath}` : cleanPath;
}

function isObjectRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function sanitizeMessage(text: string): string {
  // Never surface multi-line stack traces or credentialed URLs to the UI.
  const withoutCreds = text.replace(
    /[a-zA-Z][a-zA-Z0-9+.-]*:\/\/[^\s/:@]+:[^\s/@]+@/g,
    "[redacted-uri]@",
  );
  const firstLine = withoutCreds.split(/\r?\n/)[0]?.trim() ?? "";
  if (/traceback\s*\(most recent call last\)/i.test(withoutCreds)) {
    return "The backend returned an internal error while processing this request.";
  }
  return firstLine || "Request could not be completed.";
}

function extractValidationDetails(detail: unknown): string[] {
  if (!Array.isArray(detail)) {
    return [];
  }
  const issues: string[] = [];
  for (const entry of detail) {
    if (isObjectRecord(entry) && typeof entry.msg === "string") {
      const issue = entry as unknown as FastApiValidationIssue;
      const loc = Array.isArray(issue.loc)
        ? issue.loc.filter((part) => part !== "body").join(".")
        : "";
      issues.push(loc ? `${loc}: ${sanitizeMessage(issue.msg)}` : sanitizeMessage(issue.msg));
    }
  }
  return issues;
}

function mapHttpError(status: number, body: unknown): ApiClientError {
  const detail = isObjectRecord(body) ? body.detail : undefined;
  const detailStr = typeof detail === "string" ? sanitizeMessage(detail) : null;
  const validationDetails = extractValidationDetails(detail);

  if (status === 404) {
    return new ApiClientError({
      code: "NOT_FOUND",
      status,
      userMessage:
        detailStr ?? "Requested audit event or synthetic case record was not found.",
    });
  }
  if (status === 409) {
    return new ApiClientError({
      code: "CONFLICT",
      status,
      userMessage:
        detailStr ??
        "Synthetic case ID conflicts with an existing record having a different canonical input hash or component checksum.",
    });
  }
  if (status === 422) {
    return new ApiClientError({
      code: "VALIDATION_ERROR",
      status,
      userMessage:
        detailStr ??
        "Synthetic case payload failed backend structural, tri-state, or non-PHI validation.",
      validationDetails,
    });
  }
  if (status === 500) {
    return new ApiClientError({
      code: "INTEGRITY_ERROR",
      status,
      userMessage:
        detailStr ?? "Stored audit record failed backend integrity verification.",
    });
  }
  if (status === 503) {
    return new ApiClientError({
      code: "SERVICE_UNAVAILABLE",
      status,
      userMessage:
        detailStr ?? "Backend persistence or safety configuration is unavailable.",
      payload: body,
    });
  }
  return new ApiClientError({
    code: "HTTP_ERROR",
    status,
    userMessage: detailStr ?? `Unexpected backend response (HTTP ${status}).`,
  });
}

async function parseJsonSafely(response: Response): Promise<unknown> {
  const text = await response.text();
  if (!text) {
    return null;
  }
  try {
    return JSON.parse(text) as unknown;
  } catch {
    return null;
  }
}

export interface ReadinessProbeResult {
  httpStatus: number;
  data: ReadinessResponse;
}

export interface ApiClient {
  getRoot(signal?: AbortSignal): Promise<RootResponse>;
  getHealth(signal?: AbortSignal): Promise<HealthResponse>;
  getReadiness(signal?: AbortSignal): Promise<ReadinessProbeResult>;
  evaluateCase(
    payload: SyntheticCaseRequest,
    signal?: AbortSignal,
  ): Promise<OrchestratedEvaluationResponse>;
  getReconstructedEvaluation(
    auditEventId: string,
    signal?: AbortSignal,
  ): Promise<ReconstructedEvaluationResponse>;
  getPersistedCase(
    syntheticCaseId: string,
    signal?: AbortSignal,
  ): Promise<PersistedCaseResponse>;
  getCaseAuditHistory(
    syntheticCaseId: string,
    signal?: AbortSignal,
  ): Promise<CaseAuditHistoryResponse>;
}

export function createApiClient(options?: {
  baseUrl?: string;
  fetchImpl?: typeof fetch;
}): ApiClient {
  const baseUrl = resolveApiBaseUrl(options?.baseUrl);
  const fetchFn = options?.fetchImpl ?? fetch;

  async function requestJson<T>(
    path: string,
    init?: RequestInit & { allowStatuses?: number[] },
  ): Promise<{ status: number; data: T }> {
    const url = buildUrl(baseUrl, path);
    let response: Response;
    try {
      response = await fetchFn(url, {
        ...init,
        headers: {
          Accept: "application/json",
          ...(init?.body ? { "Content-Type": "application/json" } : {}),
          ...init?.headers,
        },
      });
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") {
        throw new ApiClientError({
          code: "REQUEST_ABORTED",
          status: null,
          userMessage: "The request was cancelled before completion.",
        });
      }
      throw new ApiClientError({
        code: "NETWORK_UNREACHABLE",
        status: null,
        userMessage:
          "Unable to reach the FastAPI backend. Confirm the API server and Vite proxy are running.",
      });
    }

    const body = await parseJsonSafely(response);
    const allowed = init?.allowStatuses ?? [];
    if (!response.ok && !allowed.includes(response.status)) {
      throw mapHttpError(response.status, body);
    }

    if (body === null) {
      throw new ApiClientError({
        code: "INVALID_RESPONSE",
        status: response.status,
        userMessage: "Backend returned an empty or malformed JSON response.",
      });
    }

    return { status: response.status, data: body as T };
  }

  return {
    async getRoot(signal?: AbortSignal): Promise<RootResponse> {
      const { data } = await requestJson<RootResponse>("/", { method: "GET", signal });
      return data;
    },

    async getHealth(signal?: AbortSignal): Promise<HealthResponse> {
      const { data } = await requestJson<HealthResponse>("/health", {
        method: "GET",
        signal,
      });
      return data;
    },

    async getReadiness(signal?: AbortSignal): Promise<ReadinessProbeResult> {
      const { status, data } = await requestJson<ReadinessResponse>("/ready", {
        method: "GET",
        signal,
        allowStatuses: [503],
      });
      return { httpStatus: status, data };
    },

    async evaluateCase(
      payload: SyntheticCaseRequest,
      signal?: AbortSignal,
    ): Promise<OrchestratedEvaluationResponse> {
      const { data } = await requestJson<OrchestratedEvaluationResponse>(
        "/api/v1/evaluations",
        {
          method: "POST",
          body: JSON.stringify(payload),
          signal,
        },
      );
      return data;
    },

    async getReconstructedEvaluation(
      auditEventId: string,
      signal?: AbortSignal,
    ): Promise<ReconstructedEvaluationResponse> {
      const encoded = encodeURIComponent(auditEventId.trim());
      const { data } = await requestJson<ReconstructedEvaluationResponse>(
        `/api/v1/evaluations/${encoded}`,
        { method: "GET", signal },
      );
      return data;
    },

    async getPersistedCase(
      syntheticCaseId: string,
      signal?: AbortSignal,
    ): Promise<PersistedCaseResponse> {
      const encoded = encodeURIComponent(syntheticCaseId.trim());
      const { data } = await requestJson<PersistedCaseResponse>(
        `/api/v1/cases/${encoded}`,
        { method: "GET", signal },
      );
      return data;
    },

    async getCaseAuditHistory(
      syntheticCaseId: string,
      signal?: AbortSignal,
    ): Promise<CaseAuditHistoryResponse> {
      const encoded = encodeURIComponent(syntheticCaseId.trim());
      const { data } = await requestJson<CaseAuditHistoryResponse>(
        `/api/v1/cases/${encoded}/audit`,
        { method: "GET", signal },
      );
      return data;
    },
  };
}

export const apiClient = createApiClient();
