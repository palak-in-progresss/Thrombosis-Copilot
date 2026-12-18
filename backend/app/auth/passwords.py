"""Argon2id password hashing and username/password policy utilities."""

import re

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

USERNAME_PATTERN = re.compile(r"^[a-z0-9_.-]{3,64}$")
MIN_PASSWORD_LENGTH = 12
MAX_PASSWORD_LENGTH = 128

_PASSWORD_HASHER = PasswordHasher(type=Type.ID)
# Pre-computed Argon2id digest used to equalize timing when a username does not exist.
_DUMMY_ARGON2ID_HASH = _PASSWORD_HASHER.hash("thrombosis-copilot-constant-time-dummy-secret")


class PasswordPolicyError(ValueError):
    """Raised when username or password fails local policy constraints."""


def normalize_username(raw_username: str) -> str:
    """Normalize and validate an authorized operator username."""
    if not isinstance(raw_username, str):
        raise PasswordPolicyError("Username must be a string.")
    cleaned = raw_username.strip().lower()
    if not USERNAME_PATTERN.match(cleaned):
        raise PasswordPolicyError(
            "Username must be 3-64 characters containing only lowercase letters, digits, '.', '_' or '-'."
        )
    return cleaned


def validate_password_strength(password: str) -> str:
    """Validate password length constraints without silently altering whitespace."""
    if not isinstance(password, str):
        raise PasswordPolicyError("Password must be a string.")
    if len(password) < MIN_PASSWORD_LENGTH or len(password) > MAX_PASSWORD_LENGTH:
        raise PasswordPolicyError(
            f"Password must be between {MIN_PASSWORD_LENGTH} and {MAX_PASSWORD_LENGTH} characters."
        )
    return password


def hash_password(password: str) -> str:
    """Hash a validated plaintext password using Argon2id."""
    validated = validate_password_strength(password)
    return _PASSWORD_HASHER.hash(validated)


def verify_password(plain_password: str, stored_hash: str) -> tuple[bool, bool]:
    """Verify a password against an Argon2id hash, returning (is_valid, needs_rehash)."""
    if not plain_password or not stored_hash:
        return False, False
    try:
        verified = _PASSWORD_HASHER.verify(stored_hash, plain_password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False, False
    if not verified:
        return False, False
    return True, _PASSWORD_HASHER.check_needs_rehash(stored_hash)


def verify_dummy_password(plain_password: str) -> None:
    """Run constant-time Argon2id work when the requested username does not exist."""
    try:
        _PASSWORD_HASHER.verify(_DUMMY_ARGON2ID_HASH, plain_password or "invalid")
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return
