"""
app/api/auth/otp_service.py
----------------------------
Secure OTP generation, expiration, and verification service.
Uses the existing email_otps table.
"""

from __future__ import annotations

import logging
import secrets
import string
from datetime import datetime, timedelta, timezone
import uuid

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models.email_otp import EmailOTP
from app.database.models.user import User
from app.core.email_service import send_otp_email

logger = logging.getLogger(__name__)

OTP_EXPIRE_MINUTES = 15
OTP_LENGTH = 6


def generate_and_store_otp(
    db: Session,
    user: User,
    expires_minutes: int = OTP_EXPIRE_MINUTES,
) -> str:
    """
    Generate a cryptographically random 6-digit numeric OTP,
    invalidate previous unused OTPs for this user, and persist
    the new OTP record.

    SECURITY:
    - Never log the plaintext OTP value.
    - Single-use and time-bound.
    """
    now = datetime.now(timezone.utc)

    # Invalidate existing unused OTPs for this user
    stmt = (
        select(EmailOTP)
        .where(
            EmailOTP.user_id == user.id,
            EmailOTP.is_used == False,
        )
    )
    active_otps = db.execute(stmt).scalars().all()
    for existing in active_otps:
        existing.is_used = True

    # Generate 6-digit numeric OTP
    otp_code = "".join(secrets.choice(string.digits) for _ in range(OTP_LENGTH))

    expires_at = now + timedelta(minutes=expires_minutes)

    new_otp = EmailOTP(
        user_id=user.id,
        otp=otp_code,
        is_used=False,
        expires_at=expires_at,
    )
    db.add(new_otp)
    db.commit()
    db.refresh(new_otp)

    logger.info("Generated new verification OTP for user_id=%s (expires in %s minutes)", user.id, expires_minutes)

    # Automatically dispatch real-time verification email from official address (eduvision2027@gmail.com)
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
        logger.warning("Failed to dispatch OTP verification email for user_id=%s: %s", getattr(user, "id", None), email_err)

    return otp_code


def verify_user_otp(
    db: Session,
    user: User,
    otp_code: str,
) -> bool:
    """
    Verify an OTP submitted by a user.
    Enforces:
    - Code matches
    - Not already used
    - Not expired
    - Marks as used upon successful verification
    """
    now = datetime.now(timezone.utc)

    stmt = (
        select(EmailOTP)
        .where(
            EmailOTP.user_id == user.id,
            EmailOTP.otp == otp_code.strip(),
            EmailOTP.is_used == False,
        )
        .order_by(EmailOTP.created_at.desc())
    )
    otp_record = db.execute(stmt).scalars().first()

    if otp_record is None:
        logger.warning("OTP verification failed: invalid or already used OTP for user_id=%s", user.id)
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or already used verification code.",
        )

    # Check expiration
    # Normalize timezone for comparison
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

    # Mark as used (single-use enforcement)
    otp_record.is_used = True
    db.commit()

    logger.info("OTP verified successfully for user_id=%s", user.id)
    return True
