"""
app/api/auth/sso/schemas.py
----------------------------

Phase 51 — Enterprise Authentication & SSO Pydantic Schemas.
"""

from __future__ import annotations

from typing import Optional
from pydantic import BaseModel, Field


class SSOProviderInfo(BaseModel):
    """Public metadata describing an available SSO provider."""
    id: str = Field(..., description="Provider identifier (e.g. google, microsoft, oidc).")
    name: str = Field(..., description="Display name for UI button.")
    type: str = Field(default="oidc", description="Provider protocol type.")


class SSOAuthorizeResponse(BaseModel):
    """Response containing authorization URL and state token."""
    authorization_url: str = Field(..., description="External identity provider redirect URL.")
    state: str = Field(..., description="Cryptographically random anti-CSRF state token.")


class SSOCallbackRequest(BaseModel):
    """Payload for back-channel authorization code exchange."""
    code: str = Field(..., description="Authorization code issued by external identity provider.")
    state: str = Field(..., description="Anti-CSRF state token returned by provider.")
    redirect_uri: Optional[str] = Field(None, description="Optional custom redirect URI matching authorization step.")
    code_verifier: Optional[str] = Field(None, description="PKCE code_verifier string if managed client-side.")


class SSOTicketExchangeRequest(BaseModel):
    """Payload to exchange a single-use server callback ticket for an EDU-VISION JWT session."""
    ticket: str = Field(..., description="Opaque, short-lived single-use callback ticket.")
