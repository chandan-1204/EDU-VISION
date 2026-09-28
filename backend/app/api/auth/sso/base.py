"""
app/api/auth/sso/base.py
-------------------------

Phase 51 — Enterprise Authentication & SSO: Identity Provider Abstraction.

Defines the abstract interface for all authentication providers, ensuring
EDU-VISION is not tightly coupled to any specific vendor.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, Optional


class IdentityProvider(ABC):
    """
    Abstract interface for an identity provider (Local, OIDC, SAML, Mock).
    """

    def __init__(self, provider_id: str, name: str):
        self.provider_id = provider_id
        self.name = name

    @abstractmethod
    def get_authorization_url(
        self,
        state: str,
        nonce: str,
        code_challenge: Optional[str] = None,
        redirect_uri: Optional[str] = None,
    ) -> str:
        """
        Build the external authorization URL for the user agent redirect.
        """
        pass

    @abstractmethod
    def exchange_code(
        self,
        code: str,
        code_verifier: Optional[str] = None,
        redirect_uri: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Exchange an authorization code for external tokens (back-channel).
        Returns a dictionary containing `id_token`, and optionally `access_token`.
        """
        pass

    @abstractmethod
    def validate_id_token(
        self,
        id_token: str,
        nonce: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Cryptographically validate the external ID token.
        Must verify:
          - signature using provider keys (JWKS)
          - issuer (iss claim)
          - audience (aud claim)
          - expiration (exp claim)
          - nonce matching
        Returns the decoded claims dictionary.
        """
        pass

    def get_public_metadata(self) -> Dict[str, Any]:
        """
        Safe public metadata exposed to frontend (never contains client secrets).
        """
        return {
            "id": self.provider_id,
            "name": self.name,
            "type": getattr(self, "provider_type", "oidc"),
        }
