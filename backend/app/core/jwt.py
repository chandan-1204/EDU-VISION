"""
app/core/jwt.py
----------------
JWT utilities for EDU VISION.
"""

import uuid
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from app.core.config import settings
from app.database.models.user import UserRole
from app.database.schemas.auth import TokenPayload


# ---------------------------------------------------------------------
# Custom Exceptions
# ---------------------------------------------------------------------


class InvalidTokenError(Exception):
    """Raised when a JWT token is invalid."""


class TokenExpiredError(Exception):
    """Raised when a JWT token has expired."""


# ---------------------------------------------------------------------
# Create Access Token
# ---------------------------------------------------------------------


def create_access_token(
    user_id: uuid.UUID,
    role: UserRole,
    expires_delta: timedelta | None = None,
    college_id: uuid.UUID | None = None,
    status: str | None = None,
) -> str:
    """
    Create a signed JWT access token.
    """

    if expires_delta is None:
        expires_delta = timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )

    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "role": role.value,
        "iat": now,
        "exp": now + expires_delta,
    }

    if college_id is not None:
        payload["college_id"] = str(college_id)

    if status is not None:
        payload["status"] = status

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )


# ---------------------------------------------------------------------
# Decode Token
# ---------------------------------------------------------------------


def decode_access_token(
    token: str,
) -> TokenPayload:
    """
    Decode and validate a JWT token.
    """

    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )

        return TokenPayload.model_validate(payload)

    except JWTError as exc:

        message = str(exc).lower()

        if "expired" in message:
            raise TokenExpiredError(
                "Access token has expired."
            ) from exc

        raise InvalidTokenError(
            "Invalid access token."
        ) from exc


# ---------------------------------------------------------------------
# Optional Helper
# ---------------------------------------------------------------------


def get_token_expiry() -> timedelta:
    """
    Return configured access token lifetime.
    """

    return timedelta(
        minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )