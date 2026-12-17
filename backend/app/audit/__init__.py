"""Audit metadata and append-only persistence package."""

from app.audit.metadata import build_case_audit_metadata, canonical_sha256
from app.audit.service import (
    AppendOnlyAuditService,
    AuditAppendOnlyViolationError,
    AuditEventCreateInput,
    AuditServiceError,
    AuditValidationError,
    ComponentVersionCreateInput,
    SyntheticCaseCreateInput,
)

__all__ = [
    "AppendOnlyAuditService",
    "AuditAppendOnlyViolationError",
    "AuditEventCreateInput",
    "AuditServiceError",
    "AuditValidationError",
    "ComponentVersionCreateInput",
    "SyntheticCaseCreateInput",
    "build_case_audit_metadata",
    "canonical_sha256",
]
