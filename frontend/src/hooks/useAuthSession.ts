import { useCallback, useEffect, useState } from "react";
import { apiClient, ApiClientError } from "../lib/api/client";
import { clearRecentEvaluations } from "../lib/storage/recentEvaluations";
import type { AuthenticatedUserInfo } from "../types/api";

export interface AuthSessionState {
  loading: boolean;
  submitting: boolean;
  authenticated: boolean;
  user: AuthenticatedUserInfo | null;
  researchNotice: string | undefined;
  errorMessage: string | null;
  signIn: (username: string, password: string) => Promise<boolean>;
  signOut: () => Promise<void>;
  refreshSession: () => void;
}

export function useAuthSession(): AuthSessionState {
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [authenticated, setAuthenticated] = useState(false);
  const [user, setUser] = useState<AuthenticatedUserInfo | null>(null);
  const [researchNotice, setResearchNotice] = useState<string | undefined>(undefined);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [tick, setTick] = useState(0);

  const refreshSession = useCallback(() => {
    setTick((prev) => prev + 1);
  }, []);

  useEffect(() => {
    apiClient.setUnauthorizedHandler(() => {
      setAuthenticated(false);
      setUser(null);
      apiClient.setCsrfToken(null);
      setErrorMessage("Your session has expired or was signed out. Please sign in again.");
    });
    return () => {
      apiClient.setUnauthorizedHandler(null);
    };
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    let active = true;

    async function probeSession() {
      setLoading(true);
      try {
        const res = await apiClient.getSessionStatus(controller.signal);
        if (!active) {
          return;
        }
        setAuthenticated(res.authenticated);
        setUser(res.authenticated ? res.user : null);
        setResearchNotice(res.research_notice);
        apiClient.setCsrfToken(res.authenticated ? res.csrf_token : null);
      } catch (err) {
        if (!active) {
          return;
        }
        if (err instanceof ApiClientError && err.code === "REQUEST_ABORTED") {
          return;
        }
        setAuthenticated(false);
        setUser(null);
        apiClient.setCsrfToken(null);
        setErrorMessage(
          err instanceof ApiClientError
            ? err.userMessage
            : "Unable to verify session status.",
        );
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }

    void probeSession();
    return () => {
      active = false;
      controller.abort();
    };
  }, [tick]);

  const signIn = useCallback(async (username: string, password: string): Promise<boolean> => {
    setSubmitting(true);
    setErrorMessage(null);
    try {
      const res = await apiClient.login(username.trim(), password);
      setAuthenticated(true);
      setUser(res.user);
      setResearchNotice(res.research_notice);
      apiClient.setCsrfToken(res.csrf_token);
      return true;
    } catch (err) {
      setAuthenticated(false);
      setUser(null);
      apiClient.setCsrfToken(null);
      setErrorMessage(
        err instanceof ApiClientError
          ? err.userMessage
          : "Authentication request failed.",
      );
      return false;
    } finally {
      setSubmitting(false);
    }
  }, []);

  const signOut = useCallback(async () => {
    setSubmitting(true);
    try {
      await apiClient.logout();
    } catch {
      // Clear local auth UI state cleanly even if network call drops.
    } finally {
      clearRecentEvaluations();
      apiClient.setCsrfToken(null);
      setAuthenticated(false);
      setUser(null);
      setErrorMessage(null);
      setSubmitting(false);
    }
  }, []);

  return {
    loading,
    submitting,
    authenticated,
    user,
    researchNotice,
    errorMessage,
    signIn,
    signOut,
    refreshSession,
  };
}
