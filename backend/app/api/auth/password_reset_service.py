"""
app/api/auth/password_reset_service.py
--------------------------------------
Secure, single-use, expiring token service for:
  - Forgot / reset password flow
  - Admin-provisioned account onboarding (set initial password)

Security properties:
  - Tokens are 256-bit cryptographically random secrets (`secrets.token_urlsafe(32)`).
  - Only HMAC-SHA256 digests are persisted in PostgreSQL.
  - Previous unused tokens for the same user & purpose are invalidated on issue.
  - Forgot-password endpoint never reveals whether an email exists.
"""

from __future__ import annotations

import logging
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.email_service import send_onboarding_email, send_password_reset_email
from app.core.roles import AccountStatus
from app.core.security import (
    hash_one_time_secret,
    hash_password,
    validate_password_strength,
)
from app.database.models.password_reset_token import PasswordResetToken
from app.database.models.user import User

logger = logging.getLogger(__name__)

RESET_TOKEN_EXPIRE_MINUTES = 30
ONBOARDING_TOKEN_EXPIRE_MINUTES = 1440  # 24 hours
_PURPOSE_SECRET = "password-reset-token"


def _hash_token(raw_token: str) -> str:
    return hash_one_time_secret(raw_token, settings.SECRET_KEY, _PURPOSE_SECRET)


def issue_password_token(
    db: Session,
    user: User,
    purpose: str = "reset",
    expires_minutes: int | None = None,
    send_email: bool = True,
) -> str:
    """
    Create and persist a single-use token digest for password reset or onboarding.
    Invalidates any prior unused tokens for the same user and purpose.
    """
    ttl_minutes = expires_minutes or (
        ONBOARDING_TOKEN_EXPIRE_MINUTES if purpose == "onboarding" else RESET_TOKEN_EXPIRE_MINUTES
    )
    now = datetime.now(timezone.utc)

    prior_tokens = db.execute(
        select(PasswordResetToken).where(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.purpose == purpose,
            PasswordResetToken.is_used == False,  # noqa: E712
        )
    ).scalars().all()
    for t in prior_tokens:
        t.is_used = True

    raw_token = secrets.token_urlsafe(32)
    token_record = PasswordResetToken(
        user_id=user.id,
        token_hash=_hash_token(raw_token),
        purpose=purpose,
        is_used=False,
        expires_at=now + timedelta(minutes=ttl_minutes),
    )
    db.add(token_record)
    db.commit()

    logger.info(
        "Issued %s token for user_id=%s (expires in %d min)",
        purpose,
        user.id,
        ttl_minutes,
    )

    if send_email and getattr(user, "email", None):
        try:
            if purpose == "onboarding":
                inst_name = user.institution.name if getattr(user, "institution", None) else None
                role_label = user.role.value if hasattr(user.role, "value") else str(user.role)
                send_onboarding_email(
                    to_email=user.email,
                    setup_token=raw_token,
                    recipient_name=user.full_name,
                    role=role_label,
                    institution_name=inst_name,
                    expires_minutes=ttl_minutes,
                )
            else:
                send_password_reset_email(
                    to_email=user.email,
                    reset_token=raw_token,
                    recipient_name=user.full_name,
                    expires_minutes=ttl_minutes,
                )
        except Exception as exc:
            logger.warning(
                "Failed dispatching %s email for user_id=%s: %s",
                purpose,
                user.id,
                type(exc).__name__,
            )

    return raw_token


def request_password_reset(db: Session, email: str) -> None:
    """
    Trigger password reset if an active or invited user exists for `email`.
    Never raises for unknown/inactive emails to prevent account enumeration.
    """
    clean_email = email.lower().strip()
    user = db.execute(select(User).where(User.email == clean_email)).scalar_one_or_none()
    if user is None:
        return

    status_val = user.status.value if hasattr(user.status, "value") else str(user.status)
    if not user.is_active or status_val in (
        AccountStatus.SUSPENDED.value,
        AccountStatus.DEACTIVATED.value,
    ):
        return

    issue_password_token(db, user, purpose="reset", send_email=True)


def consume_token_and_set_password(
    db: Session,
    raw_token: str,
    new_password: str,
) -> User:
    """
    Validate and atomically consume a password reset or onboarding token,
    then update the user's password hash.
    For INVITED accounts using an onboarding token, verifies email without
    escalating role or bypassing suspension/deactivation.
    """
    validate_password_strength(new_password)

    now = datetime.now(timezone.utc)
    token_hash = _hash_token(raw_token)
    record = db.execute(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash,
            PasswordResetToken.is_used == False,  # noqa: E712
        )
    ).scalar_one_or_none()

    if record is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used password reset token.",
        )

    expires_at = record.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < now:
        record.is_used = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password reset token has expired. Please request a new one.",
        )

    user = db.execute(select(User).where(User.id == record.user_id)).scalar_one_or_none()
    if user is None:
        record.is_used = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid password reset token.",
        )

    status_val = user.status.value if hasattr(user.status, "value") else str(user.status)
    is_invited_onboarding = (
        record.purpose == "onboarding" and status_val == AccountStatus.INVITED.value
    )
    if status_val in (
        AccountStatus.SUSPENDED.value,
        AccountStatus.DEACTIVATED.value,
    ) or (not user.is_active and not is_invited_onboarding):
        record.is_used = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is suspended or deactivated.",
        )

    user.hashed_password = hash_password(new_password)
    record.is_used = True

    # Onboarding link proves email possession for admin-provisioned INVITED accounts
    if is_invited_onboarding:
        user.is_verified = True
        user.is_active = True
        user.status = AccountStatus.ACTIVE

    db.commit()
    db.refresh(user)
    logger.info("Password updated via %s token for user_id=%s", record.purpose, user.id)
    return user
