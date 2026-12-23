"""
app/api/auth/sso/oidc_provider.py
----------------------------------

Phase 51 — Enterprise Authentication & SSO: Generic OIDC Provider Implementation.

Implements OpenID Connect Authorization Code flow with state, nonce, PKCE,
back-channel token exchange, and rigorous cryptographic ID token validation.
"""

from __future__ import annotations

import json
import logging
import time
import urllib.parse
from typing import Any, Dict, List, Optional

import httpx
from fastapi import HTTPException, status
from jose import JWTError, jwt

from app.api.auth.sso.base import IdentityProvider

logger = logging.getLogger(__name__)


class OIDCIdentityProvider(IdentityProvider):
    """
    Standard OpenID Connect (OIDC) identity provider.

    Supports:
    - Discovery endpoint (`/.well-known/openid-configuration`)
    - JWKS remote key resolution and local caching
    - Authorization Code flow with PKCE (RFC 7636)
    - Anti-replay nonce validation
    - Cryptographic signature, issuer, audience, and expiration verification
    """

    provider_type: str = "oidc"

    def __init__(
        self,
        provider_id: str,
        name: str,
        issuer_url: str,
        client_id: str,
        client_secret: str,
        redirect_uri: Optional[str] = None,
        scopes: str = "openid email profile",
        authorization_endpoint: Optional[str] = None,
        token_endpoint: Optional[str] = None,
        jwks_uri: Optional[str] = None,
        jwks_keys: Optional[Dict[str, Any]] = None,
        http_client: Optional[httpx.Client] = None,
    ):
        super().__init__(provider_id=provider_id, name=name)
        # Normalize issuer URL (strip trailing slash)
        self.issuer_url = issuer_url.rstrip("/")
        self.client_id = client_id
        self.client_secret = client_secret
        self.default_redirect_uri = redirect_uri
        self.scopes = scopes

        self._authorization_endpoint = authorization_endpoint
        self._token_endpoint = token_endpoint
        self._jwks_uri = jwks_uri
        self._jwks_cache: Optional[Dict[str, Any]] = jwks_keys
        self._jwks_cache_time: float = 0.0
        self._discovery_loaded: bool = False
        self._http_client = http_client

    def _get_client(self) -> httpx.Client:
        if self._http_client is not None:
            return self._http_client
        return httpx.Client(timeout=10.0)

    def _ensure_discovery(self) -> None:
        """Fetch endpoints via OpenID Connect discovery if not explicitly set."""
        if self._discovery_loaded:
            return

        if self._authorization_endpoint and self._token_endpoint and self._jwks_uri:
            self._discovery_loaded = True
            return

        discovery_url = f"{self.issuer_url}/.well-known/openid-configuration"
        try:
            if self._http_client is not None:
                resp = self._http_client.get(discovery_url)
            else:
                with httpx.Client(timeout=10.0) as client:
                    resp = client.get(discovery_url)
            if resp.status_code == 200:
                doc = resp.json()
                self._authorization_endpoint = self._authorization_endpoint or doc.get("authorization_endpoint")
                self._token_endpoint = self._token_endpoint or doc.get("token_endpoint")
                self._jwks_uri = self._jwks_uri or doc.get("jwks_uri")
                self._discovery_loaded = True
            else:
                logger.warning(
                    "OIDC discovery at %s returned status %d", discovery_url, resp.status_code
                )
        except Exception as exc:
            logger.warning("Failed to fetch OIDC discovery from %s: %s", discovery_url, exc)

    @property
    def authorization_endpoint(self) -> str:
        self._ensure_discovery()
        return self._authorization_endpoint or f"{self.issuer_url}/protocol/openid-connect/auth"

    @property
    def token_endpoint(self) -> str:
        self._ensure_discovery()
        return self._token_endpoint or f"{self.issuer_url}/protocol/openid-connect/token"

    @property
    def jwks_uri(self) -> str:
        self._ensure_discovery()
        return self._jwks_uri or f"{self.issuer_url}/protocol/openid-connect/certs"

    def get_authorization_url(
        self,
        state: str,
        nonce: str,
        code_challenge: Optional[str] = None,
        redirect_uri: Optional[str] = None,
    ) -> str:
        effective_redirect = redirect_uri or self.default_redirect_uri
        if not effective_redirect:
            raise ValueError(f"No redirect_uri specified for provider '{self.provider_id}'.")

        params: Dict[str, str] = {
            "response_type": "code",
            "client_id": self.client_id,
            "redirect_uri": effective_redirect,
            "scope": self.scopes,
            "state": state,
            "nonce": nonce,
        }
        if code_challenge:
            params["code_challenge"] = code_challenge
            params["code_challenge_method"] = "S256"

        query_str = urllib.parse.urlencode(params)
        sep = "&" if "?" in self.authorization_endpoint else "?"
        return f"{self.authorization_endpoint}{sep}{query_str}"

    def exchange_code(
        self,
        code: str,
        code_verifier: Optional[str] = None,
        redirect_uri: Optional[str] = None,
    ) -> Dict[str, Any]:
        effective_redirect = redirect_uri or self.default_redirect_uri
        if not effective_redirect:
            raise ValueError(f"No redirect_uri specified for provider '{self.provider_id}'.")

        data: Dict[str, str] = {
            "grant_type": "authorization_code",
            "code": code,
            "redirect_uri": effective_redirect,
            "client_id": self.client_id,
            "client_secret": self.client_secret,
        }
        if code_verifier:
            data["code_verifier"] = code_verifier

        try:
            if self._http_client is not None:
                resp = self._http_client.post(
                    self.token_endpoint,
                    data=data,
                    headers={"Accept": "application/json"},
                )
            else:
                with httpx.Client(timeout=10.0) as client:
                    resp = client.post(
                        self.token_endpoint,
                        data=data,
                        headers={"Accept": "application/json"},
                    )
        except Exception as exc:
            logger.error("Token exchange network error for provider %s: %s", self.provider_id, exc)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail="Failed to communicate with the identity provider for token exchange.",
            )

        if resp.status_code != 200:
            logger.warning(
                "Token exchange failed for provider %s: status=%d body=%s",
                self.provider_id,
                resp.status_code,
                resp.text,
            )
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to exchange authorization code with identity provider.",
            )

        payload = resp.json()
        if "id_token" not in payload:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Identity provider did not return a valid id_token in token exchange.",
            )

        return payload

    def _fetch_jwks(self) -> Dict[str, Any]:
        """Fetch and cache JWKS keys with 1 hour TTL."""
        now = time.time()
        if self._jwks_cache and (now - self._jwks_cache_time) < 3600:
            return self._jwks_cache

        try:
            if self._http_client is not None:
                resp = self._http_client.get(self.jwks_uri)
            else:
                with httpx.Client(timeout=10.0) as client:
                    resp = client.get(self.jwks_uri)
            if resp.status_code == 200:
                self._jwks_cache = resp.json()
                self._jwks_cache_time = now
                return self._jwks_cache
        except Exception as exc:
            logger.warning("Failed to fetch JWKS from %s: %s", self.jwks_uri, exc)

        if self._jwks_cache:
            return self._jwks_cache
        return {"keys": []}

    def validate_id_token(
        self,
        id_token: str,
        nonce: Optional[str] = None,
    ) -> Dict[str, Any]:
        """
        Perform strict cryptographic and claim validation of the external ID token.
        """
        if not id_token or not isinstance(id_token, str):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing or malformed ID token.",
            )

        # 1. Unverified header inspect for kid / alg
        try:
            unverified_header = jwt.get_unverified_header(id_token)
        except JWTError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid ID token format: {str(exc)}",
            )

        alg = unverified_header.get("alg", "RS256")
        kid = unverified_header.get("kid")

        # 2. Key resolution
        key_to_use = None
        jwks = self._fetch_jwks()
        keys_list = jwks.get("keys", [])

        if kid:
            for k in keys_list:
                if k.get("kid") == kid:
                    key_to_use = k
                    break

        if not key_to_use and keys_list:
            # Fall back to first matching key if single key or algorithm match
            key_to_use = keys_list[0]

        # Strict cryptographic decode and verification — NEVER trust header 'alg'
        # or fall back to client_secret for asymmetric OIDC ID tokens.
        allowed_algs = ["RS256"]
        if alg not in allowed_algs:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unsupported ID token signing algorithm.",
            )

        if key_to_use is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unable to verify ID token signature: no matching JWKS key found.",
            )

        try:
            claims = jwt.decode(
                id_token,
                key_to_use,
                algorithms=allowed_algs,
                audience=self.client_id,
                issuer=self.issuer_url,
                options={
                    "verify_signature": True,
                    "verify_aud": True,
                    "verify_iss": True,
                    "verify_exp": True,
                    "verify_nbf": True,
                },
            )
        except JWTError as exc:
            err_msg = str(exc).lower()
            if "expired" in err_msg:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="External ID token has expired.",
                )
            elif "issuer" in err_msg:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid ID token issuer claim.",
                )
            elif "audience" in err_msg:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid ID token audience claim.",
                )
            elif "signature" in err_msg or "verification" in err_msg:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid ID token cryptographic signature.",
                )
            else:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail=f"ID token validation failed: {str(exc)}",
                )

        # 4. Nonce validation
        if nonce is not None:
            token_nonce = claims.get("nonce")
            if not token_nonce or token_nonce != nonce:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Invalid ID token nonce. Potential token replay attack detected.",
                )

        # 5. Subject presence
        sub = claims.get("sub")
        if not sub or not isinstance(sub, str) or not sub.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Missing or empty subject (sub) claim in ID token.",
            )

        return {
            "sub": str(sub).strip(),
            "iss": claims.get("iss", self.issuer_url),
            "email": claims.get("email"),
            "email_verified": bool(claims.get("email_verified", False)),
            "name": claims.get("name") or claims.get("preferred_username") or "SSO User",
            "claims": claims,
        }
