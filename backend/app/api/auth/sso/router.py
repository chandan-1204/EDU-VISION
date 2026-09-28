"""
app/api/auth/sso/router.py
---------------------------

Phase 51 — Enterprise Authentication & SSO API Router.

Endpoints for:
- Discovery of configured SSO providers
- Secure PKCE / anti-CSRF authorization initiation
- Back-channel authorization code exchange
- Browser redirect callback handling with safe single-use session tickets
"""

from __future__ import annotations

import logging
import uuid
from typing import List, Optional
import urllib.parse

from fastapi import APIRouter, Depends, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from sqlalchemy.orm import Session

from app.api.auth.service import get_user_by_id
from app.api.auth.sso.registry import get_provider, list_active_providers
from app.api.auth.sso.schemas import (
    SSOAuthorizeResponse,
    SSOCallbackRequest,
    SSOProviderInfo,
    SSOTicketExchangeRequest,
)
from app.api.auth.sso.service import (
    authenticate_or_provision_sso_user,
    create_sso_session_token,
)
from app.api.auth.sso.state_store import (
    consume_sso_state,
    consume_sso_ticket,
    create_sso_state,
    create_sso_ticket,
)
from app.core.config import settings
from app.core.rate_limit import auth_rate_limiter
from app.core.roles import AccountStatus
from app.database.database import get_db
from app.database.schemas.auth import TokenResponse

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/sso",
    tags=["Enterprise SSO"],
)


@router.get(
    "/providers",
    response_model=List[SSOProviderInfo],
    summary="List active enterprise identity providers",
)
def get_sso_providers() -> List[SSOProviderInfo]:
    """
    Return a list of configured and enabled enterprise identity providers.
    Safe for public consumption (zero secrets exposed).
    """
    providers_meta = list_active_providers()
    return [SSOProviderInfo(**p) for p in providers_meta]


@router.get(
    "/{provider}/authorize",
    response_model=SSOAuthorizeResponse,
    summary="Initiate Enterprise SSO authorization flow",
    dependencies=[Depends(auth_rate_limiter)],
)
def initiate_sso_authorize(
    provider: str,
    redirect_uri: Optional[str] = Query(None, description="Optional custom frontend callback URL."),
    client_redirect: Optional[str] = Query(None, description="Optional target route after login."),
    direct_redirect: bool = Query(False, description="If True, returns HTTP 307 redirect directly to IdP."),
):
    """
    Generate an anti-CSRF state, anti-replay nonce, and PKCE challenge, then construct
    the external identity provider authorization URL.
    """
    provider_inst = get_provider(provider)

    effective_redirect_uri = redirect_uri or getattr(provider_inst, "default_redirect_uri", None)
    if not effective_redirect_uri:
        # Default to standard backend callback path if none provided
        effective_redirect_uri = f"{settings.API_V1_PREFIX}/auth/sso/{provider.lower()}/callback"

    state, nonce, code_verifier, code_challenge = create_sso_state(
        provider_id=provider.lower(),
        redirect_uri=effective_redirect_uri,
        client_redirect=client_redirect,
    )

    auth_url = provider_inst.get_authorization_url(
        state=state,
        nonce=nonce,
        code_challenge=code_challenge,
        redirect_uri=effective_redirect_uri,
    )

    if direct_redirect:
        return RedirectResponse(url=auth_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)

    return SSOAuthorizeResponse(
        authorization_url=auth_url,
        state=state,
    )


@router.post(
    "/{provider}/callback",
    response_model=TokenResponse,
    summary="Exchange authorization code for EDU-VISION session",
    dependencies=[Depends(auth_rate_limiter)],
)
def sso_code_exchange_callback(
    provider: str,
    payload: SSOCallbackRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """
    Back-channel authorization code exchange:
    1. Validates and atomically consumes anti-CSRF state token.
    2. Exchanges authorization code + PKCE verifier for external tokens.
    3. Cryptographically validates external ID token (signature, issuer, aud, exp, nonce).
    4. Resolves or links external identity to EDU-VISION user.
    5. Enforces account lifecycle status (SUSPENDED / DEACTIVATED / PENDING).
    6. Mints and returns standard EDU-VISION JWT session token.
    """
    provider_inst = get_provider(provider)

    # 1. State validation and consumption (anti-CSRF & replay protection)
    stored_state = consume_sso_state(payload.state)
    if not stored_state:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid, expired, or already used SSO state parameter.",
        )

    if stored_state.get("provider_id") != provider.lower():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="SSO state provider mismatch.",
        )

    code_verifier = payload.code_verifier or stored_state.get("code_verifier")
    redirect_uri = payload.redirect_uri or stored_state.get("redirect_uri")

    # 2. Token exchange
    token_response = provider_inst.exchange_code(
        code=payload.code,
        code_verifier=code_verifier,
        redirect_uri=redirect_uri,
    )

    # 3. ID token validation
    id_token = token_response.get("id_token")
    if not id_token:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Missing id_token in identity provider response.",
        )

    claims = provider_inst.validate_id_token(
        id_token=id_token,
        nonce=stored_state.get("nonce"),
    )

    # 4. Identity mapping and lifecycle verification
    user = authenticate_or_provision_sso_user(
        db=db,
        provider=provider_inst,
        claims=claims,
    )

    # 5. Mint and return EDU-VISION session token
    return create_sso_session_token(user)


@router.get(
    "/{provider}/callback",
    summary="Browser redirect callback handler from identity provider",
    include_in_schema=False,
)
def sso_browser_callback(
    provider: str,
    code: Optional[str] = Query(None),
    state: Optional[str] = Query(None),
    error: Optional[str] = Query(None),
    error_description: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """
    Direct browser redirect callback from external IdP.
    Safely exchanges authorization code for identity and creates a single-use
    short-lived ticket before redirecting back to the frontend.
    Zero tokens are ever included in the redirect URL.
    """
    frontend_base = "http://localhost:5173/#/login"

    if error:
        err_msg = error_description or error
        encoded_err = urllib.parse.quote(err_msg)
        return RedirectResponse(url=f"{frontend_base}?sso_error={encoded_err}")

    if not code or not state:
        return RedirectResponse(url=f"{frontend_base}?sso_error=missing_code_or_state")

    try:
        provider_inst = get_provider(provider)
        stored_state = consume_sso_state(state)
        if not stored_state:
            return RedirectResponse(url=f"{frontend_base}?sso_error=invalid_or_expired_state")

        token_response = provider_inst.exchange_code(
            code=code,
            code_verifier=stored_state.get("code_verifier"),
            redirect_uri=stored_state.get("redirect_uri"),
        )

        id_token = token_response.get("id_token")
        if not id_token:
            return RedirectResponse(url=f"{frontend_base}?sso_error=missing_id_token")

        claims = provider_inst.validate_id_token(
            id_token=id_token,
            nonce=stored_state.get("nonce"),
        )

        user = authenticate_or_provision_sso_user(
            db=db,
            provider=provider_inst,
            claims=claims,
        )

        # Issue single-use opaque ticket for frontend exchange (no tokens in URL)
        ticket = create_sso_ticket(str(user.id))
        return RedirectResponse(url=f"{frontend_base}?sso_ticket={ticket}")

    except HTTPException as exc:
        encoded_detail = urllib.parse.quote(str(exc.detail))
        return RedirectResponse(url=f"{frontend_base}?sso_error={encoded_detail}")
    except Exception as exc:
        logger.error("Unhandled error during SSO browser callback: %s", exc)
        return RedirectResponse(url=f"{frontend_base}?sso_error=authentication_failed")


@router.post(
    "/ticket/exchange",
    response_model=TokenResponse,
    summary="Exchange single-use browser callback ticket for EDU-VISION session",
    dependencies=[Depends(auth_rate_limiter)],
)
def exchange_sso_ticket(
    payload: SSOTicketExchangeRequest,
    db: Session = Depends(get_db),
) -> TokenResponse:
    """
    Exchange a short-lived single-use callback ticket for an EDU-VISION JWT session.
    Guarantees no tokens ever traveled through browser URL query parameters.
    """
    user_id_str = consume_sso_ticket(payload.ticket)
    if not user_id_str:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired SSO ticket. Please attempt login again.",
        )

    try:
        user_uuid = uuid.UUID(user_id_str)
    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Malformed user ID in ticket.",
        )

    user = get_user_by_id(db, user_uuid)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User associated with ticket not found.",
        )

    if not user.is_active or user.status != AccountStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Account is not active.",
        )

    return create_sso_session_token(user)
