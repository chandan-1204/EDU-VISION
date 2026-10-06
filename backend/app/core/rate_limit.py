"""
app/core/rate_limit.py
-----------------------
Distributed sliding window rate limiter for FastAPI endpoints with Redis backing
and thread-safe in-memory fallback.

Phase 46:
  - Distributed multi-instance rate limiting via Redis sorted sets (ZSET)
  - Automatic key TTL expiry to prevent stale memory/key accumulation
  - Safe in-memory fallback if Redis is unavailable or unconfigured
  - Standard rate limit headers (Retry-After, X-RateLimit-*)
  - Preserves exact endpoints, limits, and TESTING bypass behavior
"""

import logging
import threading
import time
import uuid
from typing import Optional

from fastapi import HTTPException, Response, status
from starlette.requests import Request
from redis.exceptions import RedisError

from app.core.config import settings
from app.core.redis_client import get_redis_client

logger = logging.getLogger(__name__)


class InMemoryRateLimiter:
    """Thread-safe sliding window rate limiter bounded in memory."""

    def __init__(self, max_requests: int, window_seconds: int) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._lock = threading.Lock()
        # client_ip -> list of epoch timestamps
        self._records: dict[str, list[float]] = {}

    def _get_client_ip(self, request: Request) -> str:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            # First IP in X-Forwarded-For list is the client
            return forwarded.split(",")[0].strip()
        if request.client and request.client.host:
            return request.client.host
        return "127.0.0.1"

    def is_allowed(self, client_id: str) -> tuple[bool, int]:
        """
        Check if request is allowed.
        Returns:
            (allowed: bool, retry_after: int)
        """
        now = time.time()
        window_start = now - self.window_seconds

        with self._lock:
            # Clean expired timestamps for this client
            timestamps = self._records.get(client_id, [])
            valid_timestamps = [t for t in timestamps if t > window_start]

            if len(valid_timestamps) >= self.max_requests:
                oldest = valid_timestamps[0]
                retry_after = max(1, int(oldest + self.window_seconds - now))
                self._records[client_id] = valid_timestamps
                return False, retry_after

            valid_timestamps.append(now)
            self._records[client_id] = valid_timestamps

            # Memory safeguard: prune client entries that have no active timestamps
            if len(self._records) > 5000:
                self._prune_expired(now)

            return True, 0

    def _prune_expired(self, now: float) -> None:
        """Internal prune pass across all tracked IPs to prevent unbounded memory."""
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

    async def __call__(self, request: Request) -> None:
        """FastAPI dependency entrypoint."""
        # Bypass rate limit during automated test runs or if explicitly disabled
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


class DistributedRateLimiter(InMemoryRateLimiter):
    """
    Redis-backed sliding window rate limiter with automatic in-memory fallback.
    Inherits from InMemoryRateLimiter for backward compatibility.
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
        Check rate limit using Redis sorted set with automatic in-memory fallback.
        Returns:
            (allowed: bool, retry_after: int)
        """
        if settings.RATE_LIMIT_STORAGE.lower() != "redis":
            return super().is_allowed(client_id)

        client = get_redis_client()
        if client is None:
            return super().is_allowed(client_id)

        now = time.time()
        window_start = now - self.window_seconds
        key = self._get_redis_key(client_id)

        try:
            # Sliding window using Redis pipeline
            pipe = client.pipeline()
            # 1. Purge entries outside current window
            pipe.zremrangebyscore(key, "-inf", window_start)
            # 2. Count requests in current window
            pipe.zcard(key)
            # 3. Retrieve oldest item in current window to calculate precise retry_after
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

            # Allow request: record current timestamp and set TTL expiry
            member = f"{now}:{uuid.uuid4().hex[:8]}"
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
                    # Scan and delete keys matching this prefix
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
rag_heavy_rate_limiter = create_rate_limiter(max_requests=20, window_seconds=60, prefix="rag_heavy")
chat_rate_limiter = create_rate_limiter(max_requests=30, window_seconds=60, prefix="rag_chat")
