import type { RecentEvaluationReference } from "../../types/api";

const STORAGE_KEY = "tc_browser_local_recent_evaluations_v1";
const MAX_RECENT_ITEMS = 20;

export function loadRecentEvaluations(): RecentEvaluationReference[] {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    if (!raw) {
      return [];
    }
    const parsed: unknown = JSON.parse(raw);
    if (!Array.isArray(parsed)) {
      return [];
    }
    return parsed.filter((item): item is RecentEvaluationReference => {
      if (typeof item !== "object" || item === null) {
        return false;
      }
      const record = item as Record<string, unknown>;
      return (
        typeof record.audit_event_id === "string" &&
        typeof record.synthetic_case_id === "string" &&
        typeof record.disposition === "string" &&
        typeof record.event_timestamp === "string" &&
        typeof record.recorded_locally_at === "string"
      );
    });
  } catch {
    return [];
  }
}

export function saveRecentEvaluation(ref: RecentEvaluationReference): RecentEvaluationReference[] {
  const existing = loadRecentEvaluations().filter(
    (item) => item.audit_event_id !== ref.audit_event_id,
  );
  const updated = [ref, ...existing].slice(0, MAX_RECENT_ITEMS);
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(updated));
  } catch {
    // Ignore quota or storage restriction errors silently.
  }
  return updated;
}

export function clearRecentEvaluations(): void {
  try {
    window.localStorage.removeItem(STORAGE_KEY);
  } catch {
    // Ignore storage restriction errors silently.
  }
}
