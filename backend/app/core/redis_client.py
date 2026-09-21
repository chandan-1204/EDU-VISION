"""
app/core/redis_client.py
------------------------
Centralized Redis client and connection pool manager for EDU-VISION.

Provides resilient Redis access for:
  - Phase 46: Distributed sliding-window rate limiting
  - Phase 47: Multi-instance real-time notification Pub/Sub

Features:
  - Resilient connection management with pooling
  - Thread-safe singleton
  - Safe error handling: never exposes passwords or internal endpoints
  - Health check helper (check_redis_connection)
  - Graceful degradation when Redis is offline
"""

from __future__ import annotations

import logging
from typing import Optional

import redis
from redis.exceptions import RedisError

from app.core.config import settings

logger = logging.getLogger(__name__)

_redis_client: Optional[redis.Redis] = None
_redis_pool: Optional[redis.ConnectionPool] = None


def get_redis_pool() -> Optional[redis.ConnectionPool]:
    """Return or initialize the shared Redis connection pool."""
    global _redis_pool
    if _redis_pool is not None:
        return _redis_pool

    try:
        if settings.REDIS_URL:
            _redis_pool = redis.ConnectionPool.from_url(
                settings.REDIS_URL,
                decode_responses=True,
                socket_timeout=settings.REDIS_SOCKET_TIMEOUT,
                socket_connect_timeout=settings.REDIS_SOCKET_CONNECT_TIMEOUT,
            )
        else:
            _redis_pool = redis.ConnectionPool(
                host=settings.REDIS_HOST,
                port=settings.REDIS_PORT,
                db=settings.REDIS_DB,
                password=settings.REDIS_PASSWORD,
                decode_responses=True,
                socket_timeout=settings.REDIS_SOCKET_TIMEOUT,
                socket_connect_timeout=settings.REDIS_SOCKET_CONNECT_TIMEOUT,
            )
        return _redis_pool
    except Exception as exc:
        logger.warning("Failed to initialize Redis connection pool: %s", exc)
        return None


def get_redis_client() -> Optional[redis.Redis]:
    """
    Return a thread-safe Redis client instance.
    Returns None if Redis is not configured or cannot be initialized.
    """
    global _redis_client
    if _redis_client is not None:
        return _redis_client

    pool = get_redis_pool()
    if pool is None:
        return None

    try:
        _redis_client = redis.Redis(connection_pool=pool)
        return _redis_client
    except Exception as exc:
        logger.warning("Failed to create Redis client: %s", exc)
        return None


def check_redis_connection() -> bool:
    """
    Check if Redis is reachable.
    Returns True if ping succeeds, False otherwise.
    Safe: suppresses connection errors and avoids leaking sensitive parameters.
    """
    client = get_redis_client()
    if client is None:
        return False

    try:
        return bool(client.ping())
    except (RedisError, OSError) as exc:
        logger.debug("Redis ping check failed (service offline or unreachable): %s", exc)
        return False
    except Exception as exc:
        logger.warning("Unexpected error during Redis connectivity check: %s", exc)
        return False


def close_redis_client() -> None:
    """Close active Redis client and pool connections."""
    global _redis_client, _redis_pool
    if _redis_client is not None:
        try:
            _redis_client.close()
        except Exception:
            pass
        _redis_client = None

    if _redis_pool is not None:
        try:
            _redis_pool.disconnect()
        except Exception:
            pass
        _redis_pool = None
