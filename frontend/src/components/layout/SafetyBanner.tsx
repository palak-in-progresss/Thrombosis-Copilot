import { ShieldAlert } from "lucide-react";

export function SafetyBanner({
  researchNotice,
  humanReviewStatus = "pending_clinician_review",
  clinicalSafetyVerified = false,
  treatmentRecommendationEmitted = false,
  compact = false,
}: {
  researchNotice?: string;
  humanReviewStatus?: string;
  clinicalSafetyVerified?: boolean;
  treatmentRecommendationEmitted?: boolean;
  compact?: boolean;
}) {
  const notice =
    researchNotice ||
    "Research prototype only. Not intended for clinical use or autonomous prescribing.";

  return (
    <aside
      aria-label="Research prototype safety boundary"
      className={`rounded-md border border-[#C77A60]/70 bg-[#FAF0EC] text-[#243638] ${
        compact ? "px-3.5 py-2" : "px-4 py-3"
      }`}
    >
      <div className="flex flex-wrap items-start justify-between gap-2">
        <div className="flex items-start gap-2.5">
          <ShieldAlert
            className="mt-0.5 h-4 w-4 shrink-0 text-[#8B3F28]"
            aria-hidden="true"
          />
          <p className="text-xs sm:text-sm font-medium text-[#243638]">
            {notice} Synthetic data only.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-[11px] font-mono tabular-nums">
          <span className="rounded border border-[#C77A60]/60 bg-[#FEFEFC] px-2 py-0.5 text-[#8B3F28]">
            clinical_safety_verified = {String(clinicalSafetyVerified)}
          </span>
          <span className="rounded border border-[#C77A60]/60 bg-[#FEFEFC] px-2 py-0.5 text-[#8B3F28]">
            treatment_recommendation_emitted = {String(treatmentRecommendationEmitted)}
          </span>
          <span className="rounded border border-[#B8C4C2] bg-[#FEFEFC] px-2 py-0.5 text-[#243638]">
            human_review_status = {humanReviewStatus}
          </span>
        </div>
      </div>
    </aside>
  );
}
