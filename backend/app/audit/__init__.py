"""Audit metadata and append-only persistence package."""

from app.audit.allowlist import (
    AllowlistedEvaluationSnapshot,
    MetadataAllowlistError,
    build_allowlisted_snapshot,
    canonical_snapshot_hash,
    validate_allowlisted_metadata,
    validate_no_forbidden_metadata,
)
from app.audit.errors import (
    AuditAppendOnlyViolationError,
    AuditIntegrityError,
    AuditRecordNotFoundError,
    AuditServiceError,
    AuditValidationError,
    SyntheticCaseConflictError,
    VersionChecksumConflictError,
)
from app.audit.metadata import build_case_audit_metadata, canonical_sha256
from app.audit.service import (
    AppendOnlyAuditService,
    AuditEventCreateInput,
    ComponentVersionCreateInput,
    SyntheticCaseCreateInput,
)

__all__ = [
    "AllowlistedEvaluationSnapshot",
    "AppendOnlyAuditService",
    "AuditAppendOnlyViolationError",
    "AuditEventCreateInput",
    "AuditIntegrityError",
    "AuditRecordNotFoundError",
    "AuditServiceError",
    "AuditValidationError",
    "ComponentVersionCreateInput",
    "MetadataAllowlistError",
    "SyntheticCaseConflictError",
    "SyntheticCaseCreateInput",
    "VersionChecksumConflictError",
    "build_allowlisted_snapshot",
    "build_case_audit_metadata",
    "canonical_sha256",
    "canonical_snapshot_hash",
    "validate_allowlisted_metadata",
    "validate_no_forbidden_metadata",
]
