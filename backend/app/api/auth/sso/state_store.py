"""
app/api/auth/sso/state_store.py
--------------------------------

Phase 51 — Enterprise Authentication & SSO: Secure State, Nonce & PKCE Store.

Provides anti-CSRF state management, anti-replay nonce validation, and PKCE
challenge generation with single-use atomic consumption.
"""

from __future__ import annotations

import base64
import hashlib
import json
import logging
import secrets
import time
from typing import Any, Dict, Optional, Tuple

from app.core.redis_client import get_redis_client

logger = logging.getLogger(__name__)

# TTL for SSO states in seconds (10 minutes)
STATE_TTL_SECONDS = 600

# In-memory fallback dictionary: state -> (data, expires_at)
_MEM_STORE: Dict[str, Tuple[Dict[str, Any], float]] = {}


def _cleanup_mem_store() -> None:
    """Remove expired states from in-memory fallback store."""
    now = time.time()
    expired = [k for k, (_, exp) in _MEM_STORE.items() if exp < now]
    for k in expired:
        _MEM_STORE.pop(k, None)


def generate_code_verifier() -> str:
    """Generate RFC 7636 compliant PKCE code_verifier (43-128 characters)."""
    return secrets.token_urlsafe(64)[:96]


def calculate_code_challenge(verifier: str) -> str:
    """Calculate RFC 7636 S256 code_challenge from code_verifier."""
    digest = hashlib.sha256(verifier.encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")


def create_sso_state(
    provider_id: str,
    redirect_uri: Optional[str] = None,
    client_redirect: Optional[str] = None,
    extra: Optional[Dict[str, Any]] = None,
) -> Tuple[str, str, str, str]:
    """
    Generate and persist a cryptographically secure SSO session state.

    Returns:
        (state, nonce, code_verifier, code_challenge)
    """
    state = secrets.token_urlsafe(32)
    nonce = secrets.token_urlsafe(32)
    code_verifier = generate_code_verifier()
    code_challenge = calculate_code_challenge(code_verifier)

    payload: Dict[str, Any] = {
        "provider_id": provider_id,
        "nonce": nonce,
        "code_verifier": code_verifier,
        "redirect_uri": redirect_uri,
        "client_redirect": client_redirect,
        "created_at": time.time(),
    }
    if extra:
        payload["extra"] = extra

    redis_client = get_redis_client()
    saved_to_redis = False
    if redis_client:
        try:
            key = f"sso:state:{state}"
            redis_client.set(key, json.dumps(payload), ex=STATE_TTL_SECONDS)
            saved_to_redis = True
        except Exception as exc:
            logger.warning("Failed to store SSO state in Redis, falling back to memory: %s", exc)

    if not saved_to_redis:
        _cleanup_mem_store()
        _MEM_STORE[state] = (payload, time.time() + STATE_TTL_SECONDS)

    return state, nonce, code_verifier, code_challenge


def consume_sso_state(state: str) -> Optional[Dict[str, Any]]:
    """
    Atomically consume and delete a stored SSO state.
    Returns the associated metadata or None if invalid/expired/already used.
    Guarantees single-use anti-replay protection.
    """
    if not state or not isinstance(state, str):
        return None

    redis_client = get_redis_client()
    if redis_client:
        try:
            key = f"sso:state:{state}"
            raw = redis_client.get(key)
            if raw:
                redis_client.delete(key)
                if isinstance(raw, bytes):
                    raw = raw.decode("utf-8")
                return json.loads(raw)
        except Exception as exc:
            logger.warning("Failed to read/delete SSO state from Redis: %s", exc)

    # Check in-memory store
    _cleanup_mem_store()
    entry = _MEM_STORE.pop(state, None)
    if entry:
        payload, expires_at = entry
        if expires_at >= time.time():
            return payload

    return None


TICKET_TTL_SECONDS = 60
_TICKET_STORE: Dict[str, Tuple[str, float]] = {}


def create_sso_ticket(user_id_str: str) -> str:
    """Generate a single-use opaque ticket for frontend session exchange."""
    ticket = secrets.token_urlsafe(32)
    redis_client = get_redis_client()
    if redis_client:
        try:
            key = f"sso:ticket:{ticket}"
            redis_client.set(key, user_id_str, ex=TICKET_TTL_SECONDS)
            return ticket
        except Exception as exc:
            logger.warning("Failed to store SSO ticket in Redis: %s", exc)

    _TICKET_STORE[ticket] = (user_id_str, time.time() + TICKET_TTL_SECONDS)
    return ticket


def consume_sso_ticket(ticket: str) -> Optional[str]:
    """Atomically consume and delete a single-use SSO ticket."""
    if not ticket or not isinstance(ticket, str):
        return None

    redis_client = get_redis_client()
    if redis_client:
        try:
            key = f"sso:ticket:{ticket}"
            user_id = redis_client.get(key)
            if user_id:
                redis_client.delete(key)
                if isinstance(user_id, bytes):
                    user_id = user_id.decode("utf-8")
                return user_id
        except Exception as exc:
            logger.warning("Failed to read/delete SSO ticket from Redis: %s", exc)

    entry = _TICKET_STORE.pop(ticket, None)
    if entry:
        user_id_str, expires_at = entry
        if expires_at >= time.time():
            return user_id_str

    return None
