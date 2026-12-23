"""
app/core/jwt.py
----------------
JWT utilities for EDU VISION.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt

from app.core.config import settings
from app.database.models.user import UserRole
from app.database.schemas.auth import TokenPayload


TOKEN_ISSUER = "edu-vision-api"


class InvalidTokenError(Exception):
    """Raised when a JWT token is invalid."""


class TokenExpiredError(Exception):
    """Raised when a JWT token has expired."""


def create_access_token(
    user_id: uuid.UUID,
    role: UserRole,
    expires_delta: timedelta | None = None,
    college_id: uuid.UUID | None = None,
    status: str | None = None,
) -> str:
    """
    Create a signed JWT access token with unique jti and token type claims.
    """
    if expires_delta is None:
        expires_delta = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

    now = datetime.now(timezone.utc)

    payload: dict[str, object] = {
        "sub": str(user_id),
        "role": role.value if hasattr(role, "value") else str(role),
        "iat": now,
        "exp": now + expires_delta,
        "jti": uuid.uuid4().hex,
        "typ": "access",
        "iss": TOKEN_ISSUER,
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


def decode_access_token(token: str) -> TokenPayload:
    """
    Decode and validate a JWT access token.
    Accepts legacy tokens missing optional `typ`/`iss`/`jti` claims for session
    continuity, while rejecting tokens whose `typ` is explicitly not 'access'.
    """
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={"verify_iss": False},
        )
        tok_type = payload.get("typ")
        if tok_type is not None and tok_type != "access":
            raise InvalidTokenError("Invalid token type.")

        tok_iss = payload.get("iss")
        if tok_iss is not None and tok_iss != TOKEN_ISSUER:
            raise InvalidTokenError("Invalid token issuer.")

        return TokenPayload.model_validate(payload)

    except InvalidTokenError:
        raise
    except JWTError as exc:
        message = str(exc).lower()
        if "expired" in message:
            raise TokenExpiredError("Access token has expired.") from exc
        raise InvalidTokenError("Invalid access token.") from exc


def get_token_expiry() -> timedelta:
    """Return configured access token lifetime."""
    return timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
