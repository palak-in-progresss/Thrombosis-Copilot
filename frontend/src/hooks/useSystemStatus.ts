import { useCallback, useEffect, useState } from "react";
import { apiClient, ApiClientError } from "../lib/api/client";
import type { HealthResponse, ReadinessResponse } from "../types/api";

export interface SystemStatusSnapshot {
  health: HealthResponse | null;
  readiness: ReadinessResponse | null;
  readinessHttpStatus: number | null;
  loading: boolean;
  errorMessage: string | null;
  lastCheckedAt: string | null;
  lastSuccessAt: string | null;
  refresh: () => void;
}

export function useSystemStatus(enabled = true): SystemStatusSnapshot {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [readiness, setReadiness] = useState<ReadinessResponse | null>(null);
  const [readinessHttpStatus, setReadinessHttpStatus] = useState<number | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [lastCheckedAt, setLastCheckedAt] = useState<string | null>(null);
  const [lastSuccessAt, setLastSuccessAt] = useState<string | null>(null);
  const [tick, setTick] = useState(0);

  const refresh = useCallback(() => {
    setTick((prev) => prev + 1);
  }, []);

  useEffect(() => {
    if (!enabled) {
      setLoading(false);
      return;
    }
    const controller = new AbortController();
    let active = true;

    async function load() {
      setLoading(true);
      setErrorMessage(null);
      try {
        const [healthRes, readyRes] = await Promise.all([
          apiClient.getHealth(controller.signal),
          apiClient.getReadiness(controller.signal),
        ]);
        if (!active) {
          return;
        }
        const nowIso = new Date().toISOString();
        setHealth(healthRes);
        setReadiness(readyRes.data);
        setReadinessHttpStatus(readyRes.httpStatus);
        setLastCheckedAt(nowIso);
        setLastSuccessAt(nowIso);
      } catch (err) {
        if (!active) {
          return;
        }
        if (err instanceof ApiClientError && err.code === "REQUEST_ABORTED") {
          return;
        }
        const nowIso = new Date().toISOString();
        setLastCheckedAt(nowIso);
        setHealth(null);
        setReadiness(null);
        setReadinessHttpStatus(null);
        setErrorMessage(
          err instanceof ApiClientError
            ? err.userMessage
            : "Backend status probes could not be completed.",
        );
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void load();
    return () => {
      active = false;
      controller.abort();
    };
  }, [enabled, tick]);

  return {
    health,
    readiness,
    readinessHttpStatus,
    loading,
    errorMessage,
    lastCheckedAt,
    lastSuccessAt,
    refresh,
  };
}
