"""
app/api/auth/sso/service.py
----------------------------

Phase 51 — Enterprise Authentication & SSO: Identity Resolution & Lifecycle Engine.

Maps external identities (issuer, subject) to local EDU-VISION users.
Enforces:
  - Multi-tenant institution isolation
  - Authoritative local RBAC (external claims never grant ADMIN)
  - Strict account lifecycle checks (SUSPENDED / DEACTIVATED / PENDING)
  - Safe account linking and restricted auto-provisioning
  - Standard EDU-VISION JWT session minting
"""

from __future__ import annotations

import logging
import secrets
import uuid
from typing import Any, Dict, Optional, Tuple

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.auth.service import get_user_by_email
from app.api.auth.sso.base import IdentityProvider
from app.core.config import settings
from app.core.jwt import create_access_token
from app.core.roles import AccountStatus, UserRole
from app.core.security import hash_password
from app.database.models.external_identity import ExternalIdentity
from app.database.models.institution import Institution
from app.database.models.user import User
from app.database.schemas.auth import TokenResponse

logger = logging.getLogger(__name__)

# Configurable approved domain mappings: domain -> institution code
# Can be extended via environment or database
DEFAULT_APPROVED_DOMAINS: Dict[str, str] = {
    "sampoorna.edu": "SZ",
    "sit.edu": "SZ",
}


def _get_approved_domains() -> Dict[str, str]:
    """Load approved SSO domain->institution_code mappings from settings with defaults."""
    domains = dict(DEFAULT_APPROVED_DOMAINS)
    raw = (settings.SSO_APPROVED_DOMAINS or "").strip()
    if raw:
        parsed: Dict[str, str] = {}
        for pair in raw.split(","):
            if ":" in pair:
                d, code = pair.split(":", 1)
                d = d.strip().lower()
                code = code.strip().upper()
                if d and code:
                    parsed[d] = code
        if parsed:
            domains = parsed
    return domains


def find_external_identity(
    db: Session,
    issuer: str,
    subject: str,
) -> Optional[ExternalIdentity]:
    """Look up an external identity record by exact issuer and subject."""
    clean_iss = issuer.rstrip("/")
    stmt = select(ExternalIdentity).where(
        func.rtrim(ExternalIdentity.issuer, "/") == clean_iss,
        ExternalIdentity.subject == subject,
    )
    return db.execute(stmt).scalar_one_or_none()


def resolve_institution_for_email(
    db: Session,
    email: str,
) -> Optional[Institution]:
    """
    Resolve an approved institution for an email domain.
    Never assigns arbitrary institutions.
    """
    if not email or "@" not in email:
        return None

    domain = email.split("@")[-1].lower().strip()
    inst_code = _get_approved_domains().get(domain)
    if not inst_code:
        return None

    stmt = select(Institution).where(
        func.upper(Institution.code) == inst_code.upper(),
        Institution.is_active.is_(True),
    )
    return db.execute(stmt).scalar_one_or_none()


def authenticate_or_provision_sso_user(
    db: Session,
    provider: IdentityProvider,
    claims: Dict[str, Any],
    expected_institution_id: Optional[uuid.UUID] = None,
) -> User:
    """
    Resolve or link external identity to an EDU-VISION User and enforce lifecycle gates.

    Security guarantees:
      1. Uses (issuer, subject) as the stable identity key.
      2. Enforces AccountStatus (SUSPENDED / DEACTIVATED / PENDING rejected).
      3. Never overrides local role with external claims; auto-provisions strictly as STUDENT.
      4. Validates institutional boundary if institution scope is specified.
      5. Rejects unknown identities if auto-provisioning is disabled.
    """
    issuer = claims.get("iss", "").rstrip("/")
    subject = str(claims.get("sub", "")).strip()
    raw_email = claims.get("email")
    email = raw_email.lower().strip() if raw_email else None
    email_verified = bool(claims.get("email_verified", False))

    if not issuer or not subject:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="External identity missing required issuer (iss) or subject (sub) claims.",
        )

    # 1. Check existing external identity
    ext_id = find_external_identity(db, issuer, subject)
    user: Optional[User] = None

    if ext_id is not None:
        user = db.get(User, ext_id.user_id)
        if not user:
            # Orphaned external identity - remove it
            db.delete(ext_id)
            db.commit()
            ext_id = None

    # 2. If unlinked identity, attempt safe linking or auto-provisioning
    if ext_id is None:
        if email and email_verified:
            # Check for existing local user with this verified email
            existing_user = get_user_by_email(db, email)
            if existing_user:
                if not settings.SSO_AUTO_LINK_EXISTING_USERS:
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Automatic account linking is disabled. Please contact your institution administrator.",
                    )
                # Link existing user
                user = existing_user
                ext_id = ExternalIdentity(
                    id=uuid.uuid4(),
                    user_id=user.id,
                    provider=provider.provider_id,
                    issuer=issuer,
                    subject=subject,
                    email_at_link_time=email,
                    last_login_at=func.now(),
                )
                db.add(ext_id)
                db.commit()
                logger.info(
                    "Linked external identity (%s, %s) to existing user %s",
                    issuer,
                    subject,
                    user.id,
                )

        if user is None:
            # User does not exist locally — check auto-provisioning
            if not settings.SSO_ALLOW_AUTO_PROVISION:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="No EDU-VISION account linked to this external identity. Self-registration is required.",
                )

            if not email:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Cannot auto-provision account: email claim missing from external identity provider.",
                )

            # Match domain against approved institutions
            matched_inst = resolve_institution_for_email(db, email)
            if not matched_inst:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail=f"Email domain '{email.split('@')[-1]}' is not approved for any institution.",
                )

            # Create new student account (never ADMIN or SUPER_ADMIN!)
            dummy_password_hash = hash_password(secrets.token_urlsafe(32))
            display_name = claims.get("name") or email.split("@")[0].capitalize()

            user = User(
                id=uuid.uuid4(),
                full_name=display_name,
                email=email,
                hashed_password=dummy_password_hash,
                role=UserRole.STUDENT,
                is_active=True,
                is_verified=True,
                status=AccountStatus.ACTIVE,
                college_id=matched_inst.id,
            )
            db.add(user)
            db.flush()

            ext_id = ExternalIdentity(
                id=uuid.uuid4(),
                user_id=user.id,
                provider=provider.provider_id,
                issuer=issuer,
                subject=subject,
                email_at_link_time=email,
                last_login_at=func.now(),
            )
            db.add(ext_id)
            db.commit()
            db.refresh(user)
            logger.info("Auto-provisioned new student account %s for external identity (%s, %s)", user.id, issuer, subject)

    # 3. Multi-tenant institution isolation check
    if expected_institution_id is not None:
        if user.college_id != expected_institution_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: External identity belongs to a different institution.",
            )

    # 4. Account Lifecycle & Status Enforcement
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is disabled.",
        )

    user_status = user.status.value if hasattr(user.status, "value") else str(user.status)
    if user_status == AccountStatus.SUSPENDED.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account has been suspended. Please contact your institution administrator.",
        )
    elif user_status == AccountStatus.DEACTIVATED.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account has been deactivated.",
        )
    elif user_status in (AccountStatus.PENDING.value, AccountStatus.INVITED.value, AccountStatus.OTP_VERIFIED.value):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account pending verification (status: {user_status}). Awaiting administrator approval.",
        )
    elif user_status != AccountStatus.ACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Account is not active (status: {user_status}).",
        )

    # Update last login timestamp on external identity record
    if ext_id is not None:
        ext_id.last_login_at = func.now()
        db.commit()

    return user


def create_sso_session_token(user: User) -> TokenResponse:
    """
    Issue a standard EDU-VISION JWT session token for an authenticated SSO user.
    The external token is never exposed to the frontend as the session token.
    """
    access_token = create_access_token(
        user_id=user.id,
        role=user.role,
        college_id=user.college_id,
        status=user.status.value if hasattr(user.status, "value") else str(user.status),
    )
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
    )
