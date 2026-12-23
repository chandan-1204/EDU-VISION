"""
app/core/security.py
--------------------
Password hashing, validation, and verification utilities using bcrypt.
"""

from __future__ import annotations

import hashlib
import hmac

import bcrypt

# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------

BCRYPT_ROUNDS = 12
BCRYPT_MAX_BYTES = 72
PASSWORD_MIN_LENGTH = 8
PASSWORD_SPECIAL_CHARS = set("!@#$%^&*()_-+=<>?/[]{}")


# ---------------------------------------------------------------------
# Password Complexity & Length Validation
# ---------------------------------------------------------------------

def validate_password_strength(password: str) -> str:
    """
    Validate password strength and bcrypt UTF-8 byte ceiling.
    Raises ValueError with a clear message on failure.
    Never silently truncates passwords.
    """
    if not isinstance(password, str) or len(password) < PASSWORD_MIN_LENGTH:
        raise ValueError(f"Password must be at least {PASSWORD_MIN_LENGTH} characters long.")
    if len(password.encode("utf-8")) > BCRYPT_MAX_BYTES:
        raise ValueError(f"Password must not exceed {BCRYPT_MAX_BYTES} UTF-8 bytes.")
    if not any(c.isupper() for c in password):
        raise ValueError("Password must contain at least one uppercase letter.")
    if not any(c.islower() for c in password):
        raise ValueError("Password must contain at least one lowercase letter.")
    if not any(c.isdigit() for c in password):
        raise ValueError("Password must contain at least one number.")
    if not any(c in PASSWORD_SPECIAL_CHARS for c in password):
        raise ValueError("Password must contain at least one special character.")
    return password


# ---------------------------------------------------------------------
# Hash Password
# ---------------------------------------------------------------------

def hash_password(password: str) -> str:
    """
    Hash a plaintext password using bcrypt.
    Rejects passwords exceeding bcrypt's 72-byte UTF-8 limit without silent truncation.
    """
    encoded = password.encode("utf-8")
    if len(encoded) > BCRYPT_MAX_BYTES:
        raise ValueError(f"Password must not exceed {BCRYPT_MAX_BYTES} UTF-8 bytes.")
    salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    hashed = bcrypt.hashpw(encoded, salt)
    return hashed.decode("utf-8")


# ---------------------------------------------------------------------
# Verify Password
# ---------------------------------------------------------------------

def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """
    Verify a plaintext password against a bcrypt hash.
    """
    try:
        encoded = plain_password.encode("utf-8")
        if len(encoded) > BCRYPT_MAX_BYTES:
            return False
        return bcrypt.checkpw(
            encoded,
            hashed_password.encode("utf-8"),
        )
    except Exception:
        return False


# ---------------------------------------------------------------------
# Check Rehash
# ---------------------------------------------------------------------

def password_needs_rehash(
    hashed_password: str,
) -> bool:
    """
    Returns True if the stored hash was generated with
    fewer rounds than the current configuration.
    """
    try:
        parts = hashed_password.split("$")
        if len(parts) >= 3:
            rounds = int(parts[2])
            return rounds < BCRYPT_ROUNDS
    except Exception:
        pass
    return False


# ---------------------------------------------------------------------
# Domain-Separated Signing Keys & Constant-Time Token / OTP Hashing
# ---------------------------------------------------------------------

def derive_signing_key(secret_key: str, purpose: str) -> bytes:
    """Derive a domain-separated HMAC key from the master SECRET_KEY."""
    return hmac.new(
        secret_key.encode("utf-8"),
        f"edu-vision:{purpose}".encode("utf-8"),
        hashlib.sha256,
    ).digest()


def hash_one_time_secret(value: str, secret_key: str, purpose: str) -> str:
    """Compute a deterministic HMAC-SHA256 hex digest for OTPs / reset tokens."""
    key = derive_signing_key(secret_key, purpose)
    return hmac.new(key, value.strip().encode("utf-8"), hashlib.sha256).hexdigest()


def verify_one_time_secret(value: str, stored_hash: str, secret_key: str, purpose: str) -> bool:
    """Constant-time verification of a one-time secret against its stored HMAC digest."""
    expected = hash_one_time_secret(value, secret_key, purpose)
    return hmac.compare_digest(expected, stored_hash)
