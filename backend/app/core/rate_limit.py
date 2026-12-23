"""
app/core/rate_limit.py
-----------------------
Distributed sliding window rate limiter for FastAPI endpoints with Redis backing
and thread-safe bounded in-memory fallback.

Hardening:
  - Atomic Redis Lua script eliminates sliding-window race conditions.
  - Trusted-proxy verification prevents X-Forwarded-For IP spoofing.
  - Bounded in-memory fallback evicts stale/oldest keys under pressure.
  - Standard rate limit headers (Retry-After, X-RateLimit-*) on 429 and allowed responses.
"""

from __future__ import annotations

import logging
import threading
import time
import uuid
from typing import Optional

from fastapi import HTTPException, Response, status
from redis.exceptions import RedisError
from starlette.requests import Request

from app.core.config import settings
from app.core.redis_client import get_redis_client

logger = logging.getLogger(__name__)

MAX_MEMORY_CLIENTS = 10000

# Atomic sliding-window check-and-add Lua script:
# KEYS[1] = rate limit key
# ARGV[1] = now (float seconds)
# ARGV[2] = window_start (float seconds)
# ARGV[3] = max_requests (int)
# ARGV[4] = window_seconds (int)
# ARGV[5] = unique member string
# Returns: {allowed (1/0), remaining (int), retry_after (int)}
_SLIDING_WINDOW_LUA = """
local key = KEYS[1]
local now = tonumber(ARGV[1])
local window_start = tonumber(ARGV[2])
local max_req = tonumber(ARGV[3])
local window_sec = tonumber(ARGV[4])
local member = ARGV[5]

redis.call('ZREMRANGEBYSCORE', key, '-inf', window_start)
local count = redis.call('ZCARD', key)

if count >= max_req then
    local oldest = redis.call('ZRANGE', key, 0, 0, 'WITHSCORES')
    local retry = window_sec
    if oldest and #oldest >= 2 then
        retry = math.max(1, math.floor(tonumber(oldest[2]) + window_sec - now))
    end
    return {0, 0, retry}
end

redis.call('ZADD', key, now, member)
redis.call('EXPIRE', key, window_sec + 5)
local remaining = math.max(0, max_req - count - 1)
return {1, remaining, 0}
"""


class InMemoryRateLimiter:
    """Thread-safe sliding window rate limiter bounded in memory."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._lock = threading.Lock()
        self._records: dict[str, list[float]] = {}

    def _get_client_ip(self, request: Request) -> str:
        peer_ip = request.client.host if request.client and request.client.host else "127.0.0.1"
        trusted = {ip.strip() for ip in (settings.TRUSTED_PROXY_IPS or []) if ip and ip.strip()}

        # Only trust X-Forwarded-For when the immediate TCP peer is a trusted proxy
        if peer_ip in trusted:
            forwarded = request.headers.get("x-forwarded-for")
            if forwarded:
                candidate = forwarded.split(",")[0].strip()
                if candidate:
                    return candidate
        return peer_ip

    def is_allowed(self, client_id: str) -> tuple[bool, int]:
        """
        Check if request is allowed.
        Returns: (allowed: bool, retry_after: int)
        """
        now = time.time()
        window_start = now - self.window_seconds

        with self._lock:
            timestamps = self._records.get(client_id, [])
            valid_timestamps = [t for t in timestamps if t > window_start]

            if len(valid_timestamps) >= self.max_requests:
                oldest = valid_timestamps[0]
                retry_after = max(1, int(oldest + self.window_seconds - now))
                self._records[client_id] = valid_timestamps
                return False, retry_after

            valid_timestamps.append(now)
            self._records[client_id] = valid_timestamps

            if len(self._records) > MAX_MEMORY_CLIENTS:
                self._prune_expired(now)
                if len(self._records) > MAX_MEMORY_CLIENTS:
                    # Evict oldest-active client entries to enforce hard memory cap
                    overflow = len(self._records) - MAX_MEMORY_CLIENTS
                    oldest_keys = sorted(
                        self._records.keys(),
                        key=lambda k: self._records[k][-1] if self._records[k] else 0.0,
                    )[:overflow]
                    for k in oldest_keys:
                        self._records.pop(k, None)

            return True, 0

    def _prune_expired(self, now: float) -> None:
        """Remove client entries whose timestamps have all expired."""
        window_start = now - self.window_seconds
        stale_keys = [
            ip for ip, timestamps in self._records.items()
            if not timestamps or timestamps[-1] <= window_start
        ]
        for ip in stale_keys:
            self._records.pop(ip, None)

    def reset(self) -> None:
        """Reset internal state (primarily used in tests)."""
        with self._lock:
            self._records.clear()

    async def __call__(self, request: Request, response: Response = None) -> None:  # type: ignore[assignment]
        """FastAPI dependency entrypoint (response is optional for direct unit test calls)."""
        if settings.TESTING or not settings.RATE_LIMIT_ENABLED:
            return

        client_ip = self._get_client_ip(request)
        allowed, retry_after = self.is_allowed(client_ip)

        if not allowed:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please try again later.",
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(self.max_requests),
                    "X-RateLimit-Remaining": "0",
                    "X-RateLimit-Reset": str(retry_after),
                },
            )

        if response is not None:
            response.headers.setdefault("X-RateLimit-Limit", str(self.max_requests))


class DistributedRateLimiter(InMemoryRateLimiter):
    """
    Redis-backed atomic sliding window rate limiter with bounded in-memory fallback.
    """

    def __init__(
        self,
        max_requests: int,
        window_seconds: int = 60,
        prefix: str = "rl",
    ) -> None:
        super().__init__(max_requests=max_requests, window_seconds=window_seconds)
        self.prefix = prefix

    def _get_redis_key(self, client_id: str) -> str:
        return f"rate_limit:{self.prefix}:{client_id}"

    def is_allowed(self, client_id: str) -> tuple[bool, int]:
        """
        Check rate limit atomically in Redis with automatic in-memory fallback.
        Returns: (allowed: bool, retry_after: int)
        """
        if settings.RATE_LIMIT_STORAGE.lower() != "redis":
            return super().is_allowed(client_id)

        client = get_redis_client()
        if client is None:
            return super().is_allowed(client_id)

        now = time.time()
        window_start = now - self.window_seconds
        key = self._get_redis_key(client_id)
        member = f"{now}:{uuid.uuid4().hex[:8]}"

        try:
            # Prefer atomic Lua execution on real Redis; fall back cleanly for mocks
            if hasattr(client, "eval"):
                lua_res = client.eval(
                    _SLIDING_WINDOW_LUA,
                    1,
                    key,
                    str(now),
                    str(window_start),
                    str(self.max_requests),
                    str(self.window_seconds),
                    member,
                )
                if isinstance(lua_res, (list, tuple)) and len(lua_res) >= 3:
                    allowed_flag = int(lua_res[0]) == 1
                    retry_after = int(lua_res[2])
                    return allowed_flag, retry_after

            # Compatibility path for simple mock Redis clients without Lua support
            pipe = client.pipeline()
            pipe.zremrangebyscore(key, "-inf", window_start)
            pipe.zcard(key)
            pipe.zrange(key, 0, 0, withscores=True)
            res = pipe.execute()

            current_count = res[1]
            oldest_items = res[2]

            if current_count >= self.max_requests:
                if oldest_items and len(oldest_items) > 0:
                    oldest_ts = float(oldest_items[0][1])
                    retry_after = max(1, int(oldest_ts + self.window_seconds - now))
                else:
                    retry_after = self.window_seconds
                return False, retry_after

            pipe = client.pipeline()
            pipe.zadd(key, {member: now})
            pipe.expire(key, self.window_seconds + 5)
            pipe.execute()

            return True, 0

        except (RedisError, OSError) as exc:
            logger.debug(
                "Redis unavailable for rate limiting key %s, using in-memory fallback: %s",
                key,
                exc,
            )
            return super().is_allowed(client_id)
        except Exception as exc:
            logger.warning(
                "Unexpected error during Redis rate limit evaluation: %s",
                exc,
            )
            return super().is_allowed(client_id)

    def reset(self, client_id: Optional[str] = None) -> None:
        """Reset state in both memory and Redis."""
        super().reset()
        client = get_redis_client()
        if client is not None:
            try:
                if client_id:
                    client.delete(self._get_redis_key(client_id))
                else:
                    pattern = f"rate_limit:{self.prefix}:*"
                    for k in client.scan_iter(match=pattern, count=100):
                        client.delete(k)
            except Exception as exc:
                logger.debug("Redis reset failed (non-critical): %s", exc)


def create_rate_limiter(
    max_requests: int,
    window_seconds: int = 60,
    prefix: str = "rl",
) -> DistributedRateLimiter:
    """Factory helper creating a DistributedRateLimiter instance."""
    return DistributedRateLimiter(
        max_requests=max_requests,
        window_seconds=window_seconds,
        prefix=prefix,
    )


# Preconfigured rate limiters for EDU-VISION
auth_rate_limiter = create_rate_limiter(max_requests=15, window_seconds=60, prefix="auth_login")
register_rate_limiter = create_rate_limiter(max_requests=10, window_seconds=60, prefix="auth_register")
otp_rate_limiter = create_rate_limiter(max_requests=15, window_seconds=60, prefix="auth_otp")
resend_otp_rate_limiter = create_rate_limiter(max_requests=5, window_seconds=60, prefix="auth_resend_otp")
password_reset_rate_limiter = create_rate_limiter(max_requests=5, window_seconds=60, prefix="auth_pwd_reset")
rag_heavy_rate_limiter = create_rate_limiter(max_requests=20, window_seconds=60, prefix="rag_heavy")
chat_rate_limiter = create_rate_limiter(max_requests=30, window_seconds=60, prefix="rag_chat")
upload_rate_limiter = create_rate_limiter(max_requests=10, window_seconds=60, prefix="rag_upload")
