"""
app/api/auth/sso/registry.py
-----------------------------

Phase 51 — Enterprise Authentication & SSO: Identity Provider Registry.

Manages active IdentityProvider instances (OIDC, Google, Microsoft, Mock).
Allows dynamic registration of mock providers during automated test runs.
"""

from __future__ import annotations

import logging
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status

from app.api.auth.sso.base import IdentityProvider
from app.api.auth.sso.oidc_provider import OIDCIdentityProvider
from app.core.config import settings

logger = logging.getLogger(__name__)

# Registry dictionary: provider_id -> IdentityProvider
_PROVIDERS: Dict[str, IdentityProvider] = {}


def register_provider(provider: IdentityProvider) -> None:
    """Register an identity provider instance."""
    _PROVIDERS[provider.provider_id.lower()] = provider
    logger.info("Registered SSO provider: '%s' (%s)", provider.provider_id, provider.name)


def unregister_provider(provider_id: str) -> None:
    """Unregister an identity provider by ID."""
    _PROVIDERS.pop(provider_id.lower(), None)


def reset_registry() -> None:
    """Clear all registered providers and reload default configuration."""
    _PROVIDERS.clear()
    _init_default_providers()


def _init_default_providers() -> None:
    """Initialize providers configured via environment / Settings."""
    if settings.SSO_ENABLED or settings.TESTING:
        if settings.OIDC_ISSUER_URL and settings.OIDC_CLIENT_ID and settings.OIDC_CLIENT_SECRET:
            default_prov = OIDCIdentityProvider(
                provider_id=settings.SSO_DEFAULT_PROVIDER.lower(),
                name="Enterprise Single Sign-On",
                issuer_url=settings.OIDC_ISSUER_URL,
                client_id=settings.OIDC_CLIENT_ID,
                client_secret=settings.OIDC_CLIENT_SECRET,
                redirect_uri=settings.OIDC_REDIRECT_URI,
                scopes=settings.OIDC_SCOPES,
            )
            register_provider(default_prov)


# Initialize default providers upon import
_init_default_providers()


def get_provider(provider_id: str) -> IdentityProvider:
    """
    Retrieve an active identity provider by its ID.
    Raises HTTPException(404) if provider is not configured or enabled.
    """
    pid = provider_id.lower().strip()
    provider = _PROVIDERS.get(pid)
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"SSO Provider '{provider_id}' is not configured or disabled.",
        )
    return provider


def list_active_providers() -> List[Dict[str, Any]]:
    """
    Return a list of safe public metadata for all active SSO providers.
    Safe for frontend consumption (zero secrets exposed).
    """
    return [prov.get_public_metadata() for prov in _PROVIDERS.values()]


def is_sso_available() -> bool:
    """Check whether at least one SSO provider is active."""
    return len(_PROVIDERS) > 0 and (settings.SSO_ENABLED or settings.TESTING)
