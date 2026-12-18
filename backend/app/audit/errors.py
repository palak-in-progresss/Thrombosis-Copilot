"""Domain exceptions and hash validation helpers for audit persistence and reconstruction."""

import re

_SHA256_HEX_RE = re.compile(r"^[0-9a-f]{64}$")


class AuditServiceError(RuntimeError):
    """Base exception for audit persistence and reconstruction errors."""


class AuditAppendOnlyViolationError(AuditServiceError):
    """Raised when an application caller attempts to update or delete an audit event."""


class AuditValidationError(AuditServiceError):
    """Raised when an audit or case payload violates persistence invariants."""


class SyntheticCaseConflictError(AuditServiceError):
    """Raised when a synthetic_case_id collides with a different canonical_input_sha256 (HTTP 409)."""


class VersionChecksumConflictError(AuditServiceError):
    """Raised when a component version identifier conflicts with a different checksum (HTTP 409)."""


class AuditRecordNotFoundError(AuditServiceError):
    """Raised when a requested persisted audit event or synthetic case does not exist (HTTP 404)."""


class AuditIntegrityError(AuditServiceError):
    """Raised when persisted hashes, allowlist metadata, or component versions fail verification."""


def validate_sha256_hex(value: str, field_name: str) -> str:
    """Validate and normalize a 64-character lowercase SHA-256 hex digest."""
    cleaned = value.strip().lower()
    if not _SHA256_HEX_RE.match(cleaned):
        raise ValueError(f"{field_name} must be a 64-character lowercase SHA-256 hex digest.")
    return cleaned
