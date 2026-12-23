"""
app/api/auth/sso/state_store.py
--------------------------------

Phase 51 — Enterprise Authentication & SSO: Secure State, Nonce & PKCE Store.

Hardened with atomic single-use Redis consumption (GETDEL / pipeline fallback)
and bounded memory pruning for fallback stores.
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

STATE_TTL_SECONDS = 600
TICKET_TTL_SECONDS = 60
_MAX_MEM_ENTRIES = 5000

_MEM_STORE: Dict[str, Tuple[Dict[str, Any], float]] = {}
_TICKET_STORE: Dict[str, Tuple[str, float]] = {}


def _cleanup_store(store: dict) -> None:
    now = time.time()
    expired = [k for k, (_, exp) in store.items() if exp < now]
    for k in expired:
        store.pop(k, None)
    if len(store) > _MAX_MEM_ENTRIES:
        overflow = len(store) - _MAX_MEM_ENTRIES
        oldest = sorted(store.keys(), key=lambda k: store[k][1])[:overflow]
        for k in oldest:
            store.pop(k, None)


def _atomic_redis_getdel(redis_client, key: str):
    if hasattr(redis_client, "getdel"):
        return redis_client.getdel(key)
    pipe = redis_client.pipeline()
    pipe.get(key)
    pipe.delete(key)
    res = pipe.execute()
    return res[0] if res else None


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
            logger.warning("Failed to store SSO state in Redis, falling back to memory: %s", type(exc).__name__)

    if not saved_to_redis:
        _cleanup_store(_MEM_STORE)
        _MEM_STORE[state] = (payload, time.time() + STATE_TTL_SECONDS)

    return state, nonce, code_verifier, code_challenge


def consume_sso_state(state: str) -> Optional[Dict[str, Any]]:
    if not state or not isinstance(state, str):
        return None

    redis_client = get_redis_client()
    if redis_client:
        try:
            raw = _atomic_redis_getdel(redis_client, f"sso:state:{state}")
            if raw:
                if isinstance(raw, bytes):
                    raw = raw.decode("utf-8")
                return json.loads(raw)
        except Exception as exc:
            logger.warning("Failed to read/delete SSO state from Redis: %s", type(exc).__name__)

    _cleanup_store(_MEM_STORE)
    entry = _MEM_STORE.pop(state, None)
    if entry:
        payload, expires_at = entry
        if expires_at >= time.time():
            return payload
    return None


def create_sso_ticket(user_id_str: str) -> str:
    ticket = secrets.token_urlsafe(32)
    redis_client = get_redis_client()
    if redis_client:
        try:
            redis_client.set(f"sso:ticket:{ticket}", user_id_str, ex=TICKET_TTL_SECONDS)
            return ticket
        except Exception as exc:
            logger.warning("Failed to store SSO ticket in Redis: %s", type(exc).__name__)

    _cleanup_store(_TICKET_STORE)
    _TICKET_STORE[ticket] = (user_id_str, time.time() + TICKET_TTL_SECONDS)
    return ticket


def consume_sso_ticket(ticket: str) -> Optional[str]:
    if not ticket or not isinstance(ticket, str):
        return None

    redis_client = get_redis_client()
    if redis_client:
        try:
            user_id = _atomic_redis_getdel(redis_client, f"sso:ticket:{ticket}")
            if user_id:
                return user_id.decode("utf-8") if isinstance(user_id, bytes) else str(user_id)
        except Exception as exc:
            logger.warning("Failed to read/delete SSO ticket from Redis: %s", type(exc).__name__)

    _cleanup_store(_TICKET_STORE)
    entry = _TICKET_STORE.pop(ticket, None)
    if entry:
        user_id_str, expires_at = entry
        if expires_at >= time.time():
            return user_id_str
    return None
