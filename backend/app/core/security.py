"""
app/core/security.py
--------------------
Password hashing utilities using bcrypt.
"""

import bcrypt

# ---------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------

BCRYPT_ROUNDS = 12


# ---------------------------------------------------------------------
# Hash Password
# ---------------------------------------------------------------------

def hash_password(password: str) -> str:
    """
    Hash a plaintext password using bcrypt.
    """
    salt = bcrypt.gensalt(rounds=BCRYPT_ROUNDS)
    hashed = bcrypt.hashpw(
        password.encode("utf-8"),
        salt,
    )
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
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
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