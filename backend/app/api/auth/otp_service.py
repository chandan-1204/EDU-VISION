"""
app/api/auth/otp_service.py
----------------------------
Secure OTP generation, HMAC hashing, attempt limiting, expiration, and verification.
"""

from __future__ import annotations

import hmac
import logging
import secrets
import string
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.email_service import send_otp_email
from app.core.security import hash_one_time_secret, verify_one_time_secret
from app.database.models.email_otp import EmailOTP
from app.database.models.user import User

logger = logging.getLogger(__name__)

OTP_EXPIRE_MINUTES = 15
OTP_LENGTH = 6
OTP_MAX_ATTEMPTS = 5
_OTP_PURPOSE = "email-otp"


def _hash_otp(otp_code: str) -> str:
    return hash_one_time_secret(otp_code, settings.SECRET_KEY, _OTP_PURPOSE)


def _otp_matches(submitted_otp: str, stored_value: str) -> bool:
    """
    Constant-time match against HMAC-SHA256 digest.
    Also supports legacy 6-digit plaintext rows already present in DB/unit tests
    using constant-time comparison.
    """
    clean = submitted_otp.strip()
    if len(stored_value) == 64:
        return verify_one_time_secret(clean, stored_value, settings.SECRET_KEY, _OTP_PURPOSE)
    return hmac.compare_digest(clean, stored_value.strip())


def generate_and_store_otp(
    db: Session,
    user: User,
    expires_minutes: int = OTP_EXPIRE_MINUTES,
) -> str:
    """
    Generate a cryptographically random 6-digit OTP, invalidate previous unused
    OTPs, persist the HMAC-SHA256 digest (never plaintext), and send email.
    """
    now = datetime.now(timezone.utc)

    stmt = select(EmailOTP).where(
        EmailOTP.user_id == user.id,
        EmailOTP.is_used == False,  # noqa: E712
    )
    active_otps = db.execute(stmt).scalars().all()
    for existing in active_otps:
        existing.is_used = True

    otp_code = "".join(secrets.choice(string.digits) for _ in range(OTP_LENGTH))
    expires_at = now + timedelta(minutes=expires_minutes)

    new_otp = EmailOTP(
        user_id=user.id,
        otp=_hash_otp(otp_code),
        attempts=0,
        is_used=False,
        expires_at=expires_at,
    )
    db.add(new_otp)
    db.commit()
    db.refresh(new_otp)

    logger.info(
        "Generated new verification OTP for user_id=%s (expires in %s minutes)",
        user.id,
        expires_minutes,
    )

    try:
        user_email = getattr(user, "email", None)
        user_name = getattr(user, "full_name", None)
        if user_email:
            send_otp_email(
                to_email=user_email,
                otp_code=otp_code,
                recipient_name=user_name,
                purpose="Account Verification",
            )
    except Exception as email_err:
        logger.warning(
            "Failed to dispatch OTP verification email for user_id=%s: %s",
            getattr(user, "id", None),
            type(email_err).__name__,
        )

    return otp_code


def verify_user_otp(
    db: Session,
    user: User,
    otp_code: str,
) -> bool:
    """
    Verify an OTP submitted by a user with:
    - Single-use enforcement
    - Expiration enforcement
    - Max 5 failed attempt lockout
    - Constant-time HMAC verification
    """
    now = datetime.now(timezone.utc)
    clean_otp = otp_code.strip()

    # Load latest active OTP record for this user so we can enforce attempt limits
    latest_stmt = (
        select(EmailOTP)
        .where(
            EmailOTP.user_id == user.id,
            EmailOTP.is_used == False,  # noqa: E712
        )
        .order_by(EmailOTP.created_at.desc())
    )
    otp_record = db.execute(latest_stmt).scalars().first()

    if otp_record is None:
        logger.warning("OTP verification failed: no active OTP for user_id=%s", user.id)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used verification code.",
        )

    record_expires = otp_record.expires_at
    if record_expires.tzinfo is None:
        record_expires = record_expires.replace(tzinfo=timezone.utc)

    if record_expires < now:
        otp_record.is_used = True
        db.commit()
        logger.warning("OTP verification failed: expired OTP for user_id=%s", user.id)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification code has expired. Please request a new one.",
        )

    current_attempts = int(getattr(otp_record, "attempts", 0) or 0)
    if current_attempts >= OTP_MAX_ATTEMPTS:
        otp_record.is_used = True
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Maximum OTP verification attempts exceeded. Please request a new code.",
        )

    if not _otp_matches(clean_otp, otp_record.otp):
        new_attempts = current_attempts + 1
        try:
            otp_record.attempts = new_attempts
            if new_attempts >= OTP_MAX_ATTEMPTS:
                otp_record.is_used = True
            db.commit()
        except Exception:
            db.rollback()
        logger.warning(
            "OTP verification failed: code mismatch for user_id=%s (attempt %d/%d)",
            user.id,
            new_attempts,
            OTP_MAX_ATTEMPTS,
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used verification code.",
        )

    otp_record.is_used = True
    db.commit()
    logger.info("OTP verified successfully for user_id=%s", user.id)
    return True
