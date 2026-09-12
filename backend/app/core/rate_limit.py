"""
app/core/rate_limit.py
-----------------------
Thread-safe, in-memory sliding window rate limiter for FastAPI endpoints.

Protects sensitive endpoints (e.g., authentication, OTP verification, RAG heavy ops)
from brute-force, credential stuffing, and DoS attacks without requiring external
infrastructure like Redis.
"""

import threading
import time
from typing import Callable, Dict, List, Tuple

from fastapi import HTTPException, Request, status

from app.core.config import settings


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
                headers={"Retry-After": str(retry_after)},
            )


def create_rate_limiter(max_requests: int, window_seconds: int = 60) -> InMemoryRateLimiter:
    """Factory helper creating an InMemoryRateLimiter instance."""
    return InMemoryRateLimiter(max_requests=max_requests, window_seconds=window_seconds)


# Preconfigured rate limiters for EDU-VISION
auth_rate_limiter = create_rate_limiter(max_requests=15, window_seconds=60)
register_rate_limiter = create_rate_limiter(max_requests=10, window_seconds=60)
otp_rate_limiter = create_rate_limiter(max_requests=15, window_seconds=60)
resend_otp_rate_limiter = create_rate_limiter(max_requests=5, window_seconds=60)
rag_heavy_rate_limiter = create_rate_limiter(max_requests=20, window_seconds=60)
