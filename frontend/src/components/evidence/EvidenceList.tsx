import { ExternalLink } from "lucide-react";
import type {
  AllowlistedEvidenceProvenanceItem,
  AllowlistedRetrievalProvenance,
  RetrievalResult,
  RetrievedEvidence,
} from "../../types/api";
import { RETRIEVAL_STATUS_META } from "../../lib/formatters/labels";
import {
  EmptyState,
  ErrorState,
  ExpandableDetails,
  MetadataRow,
  Panel,
  SectionHeader,
  StatusBadge,
} from "../ui/Primitives";

interface NormalizedEvidenceItem {
  chunkId: string;
  documentId: string;
  sourceId: string;
  documentVersion: string;
  sectionPath: string | null;
  pageLabel: string | null;
  contentChecksum: string | null;
  score: number;
  rank: number;
  retrievalMethod: string;
  supportsClaimVerified: false;
  excerpt: string | null;
  title: string | null;
  authors: string | null;
  publicationYear: number | null;
  doi: string | null;
  pmcid: string | null;
  sourceUrl: string | null;
  licence: string | null;
  licenceUrl: string | null;
  licenceVerificationStatus: string | null;
  sourceInspectionScope: string | null;
  excerptType: string | null;
  modificationStatus: string | null;
  modificationNotice: string | null;
  citation: string | null;
}

function normalizeLiveItem(item: RetrievedEvidence): NormalizedEvidenceItem {
  const m = item.chunk.metadata;
  return {
    chunkId: item.chunk.chunk_id,
    documentId: item.chunk.document_id,
    sourceId: item.chunk.source_id,
    documentVersion: item.chunk.document_version,
    sectionPath: item.chunk.section_path,
    pageLabel: item.chunk.page_label,
    contentChecksum: item.chunk.content_checksum,
    score: item.score,
    rank: item.rank,
    retrievalMethod: item.retrieval_method,
    supportsClaimVerified: item.supports_claim_verified,
    excerpt: item.chunk.excerpt,
    title: typeof m.title === "string" ? m.title : null,
    authors: typeof m.authors === "string" ? m.authors : null,
    publicationYear: typeof m.publication_year === "number" ? m.publication_year : null,
    doi: typeof m.doi === "string" ? m.doi : null,
    pmcid: typeof m.pmcid === "string" ? m.pmcid : null,
    sourceUrl: typeof m.source_url === "string" ? m.source_url : null,
    licence: typeof m.licence === "string" ? m.licence : null,
    licenceUrl: typeof m.licence_url === "string" ? m.licence_url : null,
    licenceVerificationStatus:
      typeof m.licence_verification_status === "string" ? m.licence_verification_status : null,
    sourceInspectionScope:
      typeof m.source_inspection_scope === "string" ? m.source_inspection_scope : null,
    excerptType: typeof m.excerpt_type === "string" ? m.excerpt_type : null,
    modificationStatus:
      typeof m.modification_status === "string" ? m.modification_status : null,
    modificationNotice:
      typeof m.modification_notice === "string" ? m.modification_notice : null,
    citation: typeof m.citation === "string" ? m.citation : null,
  };
}

function normalizeSnapshotItem(item: AllowlistedEvidenceProvenanceItem): NormalizedEvidenceItem {
  return {
    chunkId: item.chunk_id,
    documentId: item.document_id,
    sourceId: item.source_id,
    documentVersion: item.document_version,
    sectionPath: item.section_path,
    pageLabel: item.page_label,
    contentChecksum: item.content_checksum,
    score: item.score,
    rank: item.rank,
    retrievalMethod: item.retrieval_method,
    supportsClaimVerified: item.supports_claim_verified,
    excerpt: null,
    title: item.title,
    authors: item.authors,
    publicationYear: item.publication_year,
    doi: item.doi,
    pmcid: null,
    sourceUrl: item.source_url,
    licence: item.licence,
    licenceUrl: item.licence_url,
    licenceVerificationStatus: item.licence_verification_status,
    sourceInspectionScope: item.source_inspection_scope,
    excerptType: item.excerpt_type,
    modificationStatus: item.modification_status,
    modificationNotice: item.modification_notice,
    citation: item.citation,
  };
}

export function EvidenceList({
  retrieval,
  isHistoricalSnapshot = false,
}: {
  retrieval: RetrievalResult | AllowlistedRetrievalProvenance;
  isHistoricalSnapshot?: boolean;
}) {
  const meta = RETRIEVAL_STATUS_META[retrieval.status];
  const items: NormalizedEvidenceItem[] = isHistoricalSnapshot
    ? (retrieval as AllowlistedRetrievalProvenance).items.map(normalizeSnapshotItem)
    : (retrieval as RetrievalResult).items.map(normalizeLiveItem);

  return (
    <Panel>
      <SectionHeader
        title="Evidence Review & Provenance"
        subtitle={
          isHistoricalSnapshot
            ? "Allowlisted historical evidence provenance (raw passage excerpts omitted from audit ledger)."
            : "Only runtime licence-verified sources returned by the backend are displayed."
        }
        action={
          <StatusBadge tone={meta.tone} mono={retrieval.status}>
            {meta.label}
          </StatusBadge>
        }
      />

      <div className="space-y-4 p-5">
        {retrieval.status === "failed" ? (
          <ErrorState
            title="Evidence retrieval failed"
            message={
              retrieval.error_message ??
              "The configured retrieval component reported a failure."
            }
          />
        ) : null}

        {retrieval.status === "skipped" ? (
          <EmptyState
            title="Evidence retrieval was skipped"
            description={
              retrieval.incomplete_reason ??
              "Downstream evidence retrieval did not run because the case was refused or blocked due to missing required safety information."
            }
          />
        ) : null}

        {retrieval.status === "not_configured" ? (
          <EmptyState
            title="Evidence retrieval not configured in active mode"
            description="Mock retrieval placeholder is active (`TC_ENABLE_LICENSED_CORPUS_RETRIEVAL=false`). Zero evidence passages were queried or returned."
          />
        ) : null}

        {retrieval.status === "empty" ? (
          <EmptyState
            title="No matching approved evidence found"
            description="Evidence retrieval executed against the approved runtime corpus and returned zero matching passages."
          />
        ) : null}

        {retrieval.status === "partial" ? (
          <div className="rounded-md border border-[#D49A42] bg-[#FBF5E8] px-4 py-2.5 text-sm text-[#7A510E]">
            Partial retrieval: {retrieval.incomplete_reason ?? "Not all requested retrieval targets completed."}
          </div>
        ) : null}

        {items.length > 0 ? (
          <div className="space-y-4">
            <div className="flex flex-wrap items-center gap-3 text-xs text-[#4F5F5D]">
              <span>
                Returned items: <strong className="text-[#243638]">{items.length}</strong>
              </span>
              <span>
                Method: <code className="font-mono">{retrieval.retrieval_method}</code>
              </span>
              <span>
                Corpus version: <code className="font-mono">{retrieval.corpus_version}</code>
              </span>
            </div>

            {items.map((item) => (
              <article
                key={item.chunkId}
                className="rounded-md border border-[#DCE2DC] bg-[#F4F3EC]/45 p-4 space-y-3"
              >
                <div className="flex flex-wrap items-start justify-between gap-2">
                  <div>
                    <div className="flex flex-wrap items-center gap-2">
                      <StatusBadge tone="teal" mono={item.sourceId}>
                        Rank #{item.rank}
                      </StatusBadge>
                      {item.licenceVerificationStatus ? (
                        <StatusBadge
                          tone={
                            item.licenceVerificationStatus === "verified_in_source_record"
                              ? "slate"
                              : "amber"
                          }
                        >
                          Licence: {item.licenceVerificationStatus}
                        </StatusBadge>
                      ) : null}
                      {item.sourceInspectionScope ? (
                        <StatusBadge tone="neutral">
                          Scope: {item.sourceInspectionScope}
                        </StatusBadge>
                      ) : null}
                      {item.excerptType ? (
                        <StatusBadge tone="neutral">
                          {item.excerptType}
                        </StatusBadge>
                      ) : null}
                    </div>
                    <h3 className="mt-2 text-sm font-semibold text-[#173F46]">
                      {item.title ?? `${item.sourceId} (${item.documentId})`}
                    </h3>
                    {item.authors || item.publicationYear ? (
                      <p className="mt-0.5 text-xs text-[#4F5F5D]">
                        {[item.authors, item.publicationYear].filter(Boolean).join(" · ")}
                      </p>
                    ) : null}
                  </div>

                  <StatusBadge tone="amber">
                    supports_claim_verified = {String(item.supportsClaimVerified)}
                  </StatusBadge>
                </div>

                {item.excerpt ? (
                  <blockquote className="rounded border-l-2 border-[#527D78] bg-[#FEFEFC] px-3.5 py-2.5 text-sm leading-relaxed text-[#243638]">
                    {item.excerpt}
                  </blockquote>
                ) : (
                  <p className="rounded border border-dashed border-[#DCE2DC] bg-[#FEFEFC] px-3.5 py-2 text-xs text-[#4F5F5D]">
                    Raw passage excerpt omitted in allowlisted historical snapshot; bibliographic provenance preserved below.
                  </p>
                )}

                {item.modificationNotice ? (
                  <p className="text-xs text-[#4F5F5D]">
                    <strong>Modification notice:</strong> {item.modificationNotice}{" "}
                    {item.modificationStatus ? (
                      <code className="font-mono">({item.modificationStatus})</code>
                    ) : null}
                  </p>
                ) : null}

                <div className="flex flex-wrap items-center gap-4 text-xs text-[#173F46]">
                  {item.sourceUrl ? (
                    <a
                      href={item.sourceUrl}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 underline hover:text-[#102E33]"
                    >
                      <span>Source Record{item.doi ? ` (DOI: ${item.doi})` : ""}</span>
                      <ExternalLink className="h-3 w-3" aria-hidden="true" />
                    </a>
                  ) : item.doi ? (
                    <span>DOI: {item.doi}</span>
                  ) : null}

                  {item.licence ? (
                    item.licenceUrl ? (
                      <a
                        href={item.licenceUrl}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="inline-flex items-center gap-1 underline hover:text-[#102E33]"
                      >
                        <span>Licence: {item.licence}</span>
                        <ExternalLink className="h-3 w-3" aria-hidden="true" />
                      </a>
                    ) : (
                      <span>Licence: {item.licence}</span>
                    )
                  ) : null}
                </div>

                <ExpandableDetails summary="Citation & technical chunk provenance">
                  <dl className="divide-y divide-[#DCE2DC]/60">
                    {item.citation ? (
                      <MetadataRow label="Citation" value={item.citation} />
                    ) : null}
                    <MetadataRow label="Chunk ID" value={item.chunkId} mono />
                    <MetadataRow label="Document ID / Version" value={`${item.documentId} (${item.documentVersion})`} mono />
                    {item.sectionPath ? (
                      <MetadataRow label="Section Path" value={item.sectionPath} />
                    ) : null}
                    {item.pageLabel ? (
                      <MetadataRow label="Page Label" value={item.pageLabel} />
                    ) : null}
                    <MetadataRow
                      label="Retrieval Score & Method"
                      value={`${item.score.toFixed(4)} via ${item.retrievalMethod}`}
                      mono
                    />
                    {item.contentChecksum ? (
                      <MetadataRow label="Content Checksum" value={item.contentChecksum} mono />
                    ) : null}
                  </dl>
                </ExpandableDetails>
              </article>
            ))}
          </div>
        ) : retrieval.status === "success" ? (
          <EmptyState
            title="Zero evidence items returned"
            description="Retrieval status was success but zero chunks were included in the response."
          />
        ) : null}
      </div>
    </Panel>
  );
}
