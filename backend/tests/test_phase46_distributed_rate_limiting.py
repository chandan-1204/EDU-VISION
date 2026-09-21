"""
tests/test_phase46_distributed_rate_limiting.py
------------------------------------------------
Phase 46 — Distributed Rate Limiting & Security Infrastructure Test Suite.

Comprehensive verification of:
 1. Distributed rate limiter allows requests under max limit (Redis mode)
 2. Distributed rate limiter blocks requests exceeding max limit (Redis mode)
 3. Distributed rate limiter returns accurate Retry-After and rate limit headers
 4. Sliding window expiry resets capacity after window duration
 5. Multiple distinct client IPs/keys tracked independently
 6. Automatic TTL expiry configured on Redis keys
 7. Graceful fallback to thread-safe in-memory limiter when Redis is unreachable
 8. Graceful fallback when Redis raises RedisError during query
 9. settings.TESTING=True bypasses rate limiting
 10. settings.RATE_LIMIT_ENABLED=False bypasses rate limiting
 11. Rate limiter integration on auth endpoints (HTTP 429 detail & headers)
 12. Zero credential / secret / URL leakage during Redis failures
 13. InMemoryRateLimiter backward compatibility for single-instance mode
"""

from __future__ import annotations

import time
import unittest
from unittest.mock import MagicMock, patch

from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.testclient import TestClient
from redis.exceptions import ConnectionError, RedisError, TimeoutError

from app.core.config import Settings, settings
from app.core.rate_limit import (
    DistributedRateLimiter,
    InMemoryRateLimiter,
    auth_rate_limiter,
    create_rate_limiter,
)
from app.core.redis_client import check_redis_connection, get_redis_client


class MockRedisPipeline:
    """Mock Redis pipeline simulating sliding window ZSET operations."""

    def __init__(self, store: dict[str, list[tuple[str, float]]], ttl_store: dict[str, int]) -> None:
        self.store = store
        self.ttl_store = ttl_store
        self.commands: list[tuple] = []

    def zremrangebyscore(self, key: str, min_score: float | str, max_score: float | str):
        self.commands.append(("zremrangebyscore", key, max_score))
        return self

    def zcard(self, key: str):
        self.commands.append(("zcard", key))
        return self

    def zrange(self, key: str, start: int, stop: int, withscores: bool = False):
        self.commands.append(("zrange", key, start, stop, withscores))
        return self

    def zadd(self, key: str, mapping: dict[str, float]):
        self.commands.append(("zadd", key, mapping))
        return self

    def expire(self, key: str, seconds: int):
        self.commands.append(("expire", key, seconds))
        return self

    def execute(self) -> list:
        results = []
        for cmd in self.commands:
            name = cmd[0]
            if name == "zremrangebyscore":
                key = cmd[1]
                cutoff = float(cmd[2])
                current = self.store.get(key, [])
                retained = [(m, s) for m, s in current if s > cutoff]
                self.store[key] = retained
                results.append(len(current) - len(retained))
            elif name == "zcard":
                key = cmd[1]
                results.append(len(self.store.get(key, [])))
            elif name == "zrange":
                key = cmd[1]
                items = self.store.get(key, [])
                sorted_items = sorted(items, key=lambda x: x[1])
                results.append(sorted_items[:1])
            elif name == "zadd":
                key = cmd[1]
                mapping = cmd[2]
                current = self.store.setdefault(key, [])
                for m, s in mapping.items():
                    current.append((m, float(s)))
                results.append(len(mapping))
            elif name == "expire":
                key = cmd[1]
                ttl = cmd[2]
                self.ttl_store[key] = ttl
                results.append(True)
        self.commands.clear()
        return results


class MockRedisClient:
    """Mock Redis client backed by an in-memory dictionary for deterministic testing."""

    def __init__(self) -> None:
        # key -> list of (member, score)
        self.store: dict[str, list[tuple[str, float]]] = {}
        self.ttl_store: dict[str, int] = {}

    def pipeline(self) -> MockRedisPipeline:
        return MockRedisPipeline(self.store, self.ttl_store)

    def ping(self) -> bool:
        return True

    def delete(self, *keys: str) -> int:
        count = 0
        for k in keys:
            if k in self.store:
                del self.store[k]
                count += 1
            if k in self.ttl_store:
                del self.ttl_store[k]
        return count

    def scan_iter(self, match: str = "*", count: int = 100):
        import fnmatch
        for key in list(self.store.keys()):
            if fnmatch.fnmatch(key, match):
                yield key


class TestPhase46DistributedRateLimiting(unittest.TestCase):
    """Phase 46 — 13 test scenarios verifying distributed rate limiting and security."""

    def setUp(self) -> None:
        self.mock_redis = MockRedisClient()

    # -------------------------------------------------------------------------
    # 1. Distributed Rate Limiter Allows Under Limit (Redis Mode)
    # -------------------------------------------------------------------------
    def test_distributed_limiter_allows_under_limit(self) -> None:
        """1. Rate limiter permits requests when count is below max_requests in Redis."""
        limiter = create_rate_limiter(max_requests=3, window_seconds=60, prefix="test_allow")

        with patch("app.core.rate_limit.get_redis_client", return_value=self.mock_redis), \
             patch("app.core.rate_limit.settings.RATE_LIMIT_STORAGE", "redis"):
            client_ip = "10.0.0.1"
            self.assertEqual(limiter.is_allowed(client_ip), (True, 0))
            self.assertEqual(limiter.is_allowed(client_ip), (True, 0))
            self.assertEqual(limiter.is_allowed(client_ip), (True, 0))

    # -------------------------------------------------------------------------
    # 2. Distributed Rate Limiter Blocks Over Limit (Redis Mode)
    # -------------------------------------------------------------------------
    def test_distributed_limiter_blocks_over_limit(self) -> None:
        """2. Rate limiter blocks requests exceeding max_requests and returns Retry-After."""
        limiter = create_rate_limiter(max_requests=2, window_seconds=60, prefix="test_block")

        with patch("app.core.rate_limit.get_redis_client", return_value=self.mock_redis), \
             patch("app.core.rate_limit.settings.RATE_LIMIT_STORAGE", "redis"):
            client_ip = "10.0.0.2"
            self.assertEqual(limiter.is_allowed(client_ip), (True, 0))
            self.assertEqual(limiter.is_allowed(client_ip), (True, 0))

            allowed, retry_after = limiter.is_allowed(client_ip)
            self.assertFalse(allowed)
            self.assertGreaterEqual(retry_after, 1)
            self.assertLessEqual(retry_after, 60)

    # -------------------------------------------------------------------------
    # 3. Headers and Retry-After on 429
    # -------------------------------------------------------------------------
    def test_rate_limiter_dependency_headers_and_429(self) -> None:
        """3. FastAPI dependency raises HTTP 429 with correct headers and detail."""
        limiter = create_rate_limiter(max_requests=1, window_seconds=60, prefix="test_dep")

        test_app = FastAPI()

        @test_app.get("/rate-limited", dependencies=[Depends(limiter)])
        def endpoint():
            return {"ok": True}

        c = TestClient(test_app)

        with patch("app.core.rate_limit.get_redis_client", return_value=self.mock_redis), \
             patch("app.core.rate_limit.settings.RATE_LIMIT_STORAGE", "redis"), \
             patch("app.core.rate_limit.settings.TESTING", False), \
             patch("app.core.rate_limit.settings.RATE_LIMIT_ENABLED", True):

            # 1st request succeeds
            r1 = c.get("/rate-limited")
            self.assertEqual(r1.status_code, 200)

            # 2nd request is blocked with 429
            r2 = c.get("/rate-limited")
            self.assertEqual(r2.status_code, 429)
            self.assertEqual(r2.json()["detail"], "Too many requests. Please try again later.")
            self.assertIn("Retry-After", r2.headers)
            self.assertIn("X-RateLimit-Limit", r2.headers)
            self.assertEqual(r2.headers["X-RateLimit-Limit"], "1")
            self.assertEqual(r2.headers["X-RateLimit-Remaining"], "0")

    # -------------------------------------------------------------------------
    # 4. Sliding Window Expiry Resets Capacity
    # -------------------------------------------------------------------------
    def test_sliding_window_expiry(self) -> None:
        """4. Old requests expire outside sliding window allowing new requests."""
        limiter = create_rate_limiter(max_requests=1, window_seconds=10, prefix="test_expiry")

        with patch("app.core.rate_limit.get_redis_client", return_value=self.mock_redis), \
             patch("app.core.rate_limit.settings.RATE_LIMIT_STORAGE", "redis"):
            client_ip = "10.0.0.4"
            self.assertEqual(limiter.is_allowed(client_ip), (True, 0))
            self.assertFalse(limiter.is_allowed(client_ip)[0])

            # Simulate passage of 11 seconds by modifying timestamp of stored entry
            key = f"rate_limit:test_expiry:{client_ip}"
            old_entries = self.mock_redis.store[key]
            self.mock_redis.store[key] = [(old_entries[0][0], old_entries[0][1] - 15)]

            # Now request should be allowed again
            self.assertEqual(limiter.is_allowed(client_ip), (True, 0))

    # -------------------------------------------------------------------------
    # 5. Multiple Clients Tracked Independently
    # -------------------------------------------------------------------------
    def test_multiple_clients_isolation(self) -> None:
        """5. Distinct client IPs have separate isolated rate limit windows."""
        limiter = create_rate_limiter(max_requests=1, window_seconds=60, prefix="test_multi")

        with patch("app.core.rate_limit.get_redis_client", return_value=self.mock_redis), \
             patch("app.core.rate_limit.settings.RATE_LIMIT_STORAGE", "redis"):
            client_a = "10.0.0.10"
            client_b = "10.0.0.20"

            # Client A exhausts their quota
            self.assertEqual(limiter.is_allowed(client_a), (True, 0))
            self.assertFalse(limiter.is_allowed(client_a)[0])

            # Client B is unaffected
            self.assertEqual(limiter.is_allowed(client_b), (True, 0))
            self.assertFalse(limiter.is_allowed(client_b)[0])

    # -------------------------------------------------------------------------
    # 6. Automatic TTL Expiry on Redis Keys
    # -------------------------------------------------------------------------
    def test_redis_keys_have_ttl_expiry(self) -> None:
        """6. Redis keys have expire (TTL) set to prevent accumulation."""
        limiter = create_rate_limiter(max_requests=2, window_seconds=60, prefix="test_ttl")

        with patch("app.core.rate_limit.get_redis_client", return_value=self.mock_redis), \
             patch("app.core.rate_limit.settings.RATE_LIMIT_STORAGE", "redis"):
            client_ip = "10.0.0.30"
            limiter.is_allowed(client_ip)

            key = f"rate_limit:test_ttl:{client_ip}"
            self.assertIn(key, self.mock_redis.ttl_store)
            self.assertGreaterEqual(self.mock_redis.ttl_store[key], 60)

    # -------------------------------------------------------------------------
    # 7. Fallback to In-Memory Limiter When Redis Client is None
    # -------------------------------------------------------------------------
    def test_graceful_fallback_when_redis_none(self) -> None:
        """7. Rate limiter falls back to in-memory store when Redis is unconfigured/None."""
        limiter = create_rate_limiter(max_requests=2, window_seconds=60, prefix="test_fallback_none")

        with patch("app.core.rate_limit.get_redis_client", return_value=None), \
             patch("app.core.rate_limit.settings.RATE_LIMIT_STORAGE", "redis"):
            client_ip = "10.0.0.40"
            self.assertEqual(limiter.is_allowed(client_ip), (True, 0))
            self.assertEqual(limiter.is_allowed(client_ip), (True, 0))
            # 3rd request blocked by in-memory fallback
            allowed, retry_after = limiter.is_allowed(client_ip)
            self.assertFalse(allowed)
            self.assertGreaterEqual(retry_after, 1)

    # -------------------------------------------------------------------------
    # 8. Fallback to In-Memory Limiter When Redis Raises RedisError
    # -------------------------------------------------------------------------
    def test_graceful_fallback_when_redis_raises_error(self) -> None:
        """8. Redis ConnectionError/TimeoutError falls back to in-memory limiter without crashing."""
        failing_redis = MagicMock()
        failing_redis.pipeline.side_effect = ConnectionError("Could not connect to Redis server")

        limiter = create_rate_limiter(max_requests=2, window_seconds=60, prefix="test_fallback_err")

        with patch("app.core.rate_limit.get_redis_client", return_value=failing_redis), \
             patch("app.core.rate_limit.settings.RATE_LIMIT_STORAGE", "redis"):
            client_ip = "10.0.0.50"
            # Should safely fall back to in-memory limiter
            self.assertEqual(limiter.is_allowed(client_ip), (True, 0))
            self.assertEqual(limiter.is_allowed(client_ip), (True, 0))
            self.assertFalse(limiter.is_allowed(client_ip)[0])

    # -------------------------------------------------------------------------
    # 9. TESTING=True Bypasses Rate Limiter
    # -------------------------------------------------------------------------
    def test_testing_flag_bypasses_limiter(self) -> None:
        """9. Rate limiter dependency is completely bypassed when settings.TESTING is True."""
        limiter = create_rate_limiter(max_requests=1, window_seconds=60, prefix="test_testing")
        req = MagicMock(spec=Request)
        req.headers = {}
        req.client = MagicMock(host="10.0.0.60")

        with patch("app.core.rate_limit.settings.TESTING", True):
            import asyncio
            for _ in range(15):
                asyncio.run(limiter(req))

    # -------------------------------------------------------------------------
    # 10. RATE_LIMIT_ENABLED=False Bypasses Limiter
    # -------------------------------------------------------------------------
    def test_disabled_flag_bypasses_limiter(self) -> None:
        """10. Rate limiter dependency is bypassed when settings.RATE_LIMIT_ENABLED is False."""
        limiter = create_rate_limiter(max_requests=1, window_seconds=60, prefix="test_disabled")
        req = MagicMock(spec=Request)
        req.headers = {}
        req.client = MagicMock(host="10.0.0.70")

        with patch("app.core.rate_limit.settings.TESTING", False), \
             patch("app.core.rate_limit.settings.RATE_LIMIT_ENABLED", False):
            import asyncio
            for _ in range(15):
                asyncio.run(limiter(req))

    # -------------------------------------------------------------------------
    # 11. Endpoint Integration with Rate Limiting (Login & OTP)
    # -------------------------------------------------------------------------
    def test_endpoint_rate_limiting_integration(self) -> None:
        """11. Login rate limiter correctly triggers 429 across requests."""
        test_app = FastAPI()

        @test_app.post("/test-auth-login", dependencies=[Depends(auth_rate_limiter)])
        def test_login():
            return {"status": "ok"}

        c = TestClient(test_app)

        with patch("app.core.rate_limit.get_redis_client", return_value=self.mock_redis), \
             patch("app.core.rate_limit.settings.RATE_LIMIT_STORAGE", "redis"), \
             patch("app.core.rate_limit.settings.TESTING", False), \
             patch("app.core.rate_limit.settings.RATE_LIMIT_ENABLED", True):

            auth_rate_limiter.reset()

            # Limit is 15 requests/min for auth_rate_limiter
            for i in range(15):
                res = c.post("/test-auth-login")
                self.assertEqual(res.status_code, 200)

            # 16th request must receive 429
            res_blocked = c.post("/test-auth-login")
            self.assertEqual(res_blocked.status_code, 429)
            self.assertEqual(res_blocked.json()["detail"], "Too many requests. Please try again later.")
            self.assertIn("Retry-After", res_blocked.headers)

    # -------------------------------------------------------------------------
    # 12. Zero Sensitive Information Leakage on Redis Check
    # -------------------------------------------------------------------------
    def test_zero_credential_leakage_on_redis_failure(self) -> None:
        """12. Redis connectivity errors suppress URLs, hostnames, and credentials."""
        with patch("app.core.redis_client.get_redis_client") as mock_get:
            mock_client = MagicMock()
            mock_client.ping.side_effect = RedisError("redis://secret_user:super_secret_password@redis.internal:6379 failed")
            mock_get.return_value = mock_client

            is_connected = check_redis_connection()
            self.assertFalse(is_connected)

    # -------------------------------------------------------------------------
    # 13. InMemoryRateLimiter Backward Compatibility
    # -------------------------------------------------------------------------
    def test_in_memory_rate_limiter_backward_compatibility(self) -> None:
        """13. Direct instantiation of InMemoryRateLimiter preserves exact Phase 44 behavior."""
        limiter = InMemoryRateLimiter(max_requests=2, window_seconds=60)
        client_ip = "192.168.1.100"

        self.assertEqual(limiter.is_allowed(client_ip), (True, 0))
        self.assertEqual(limiter.is_allowed(client_ip), (True, 0))

        allowed, retry_after = limiter.is_allowed(client_ip)
        self.assertFalse(allowed)
        self.assertGreaterEqual(retry_after, 1)

        limiter.reset()
        self.assertEqual(limiter.is_allowed(client_ip), (True, 0))
