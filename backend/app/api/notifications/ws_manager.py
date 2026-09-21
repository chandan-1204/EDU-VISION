"""
app/api/notifications/ws_manager.py
-----------------------------------
Phase 47 — Real-Time Notification WebSocket Connection Manager.

Manages active WebSocket connections for authenticated users:
  - Per-user connection tracking (supports multiple tabs / devices per user)
  - Thread-safe and async-safe connection registration & cleanup
  - Event publishing to target user (user isolation guaranteed)
  - Sync-to-async bridge for SQLAlchemy services (broadcast_sync)
  - Multi-instance ready: optionally leverages Phase 46 Redis Pub/Sub
  - Graceful disconnection and dead-connection pruning
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from typing import Any, Dict, Optional, Set

from fastapi import WebSocket, WebSocketDisconnect
from redis.exceptions import RedisError

from app.core.redis_client import get_redis_client

logger = logging.getLogger(__name__)


class NotificationConnectionManager:
    """Manages active WebSockets for real-time notification delivery."""

    def __init__(self) -> None:
        # user_id -> set of active WebSocket instances
        self._connections: dict[uuid.UUID, set[WebSocket]] = {}
        self._lock = asyncio.Lock()
        self._main_loop: Optional[asyncio.AbstractEventLoop] = None
        self._redis_listener_task: Optional[asyncio.Task] = None

    def set_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        """Register the running event loop for cross-thread sync dispatch."""
        self._main_loop = loop

    async def connect(self, websocket: WebSocket, user_id: uuid.UUID) -> None:
        """Accept connection and register user WebSocket."""
        await websocket.accept()
        async with self._lock:
            if user_id not in self._connections:
                self._connections[user_id] = set()
            self._connections[user_id].add(websocket)

        # Ensure we record the current event loop
        try:
            self._main_loop = asyncio.get_running_loop()
        except RuntimeError:
            pass

        logger.info(
            "WebSocket connected for user %s (active connections: %d)",
            user_id,
            len(self._connections[user_id]),
        )

    async def disconnect(self, websocket: WebSocket, user_id: uuid.UUID) -> None:
        """Unregister connection and clean up user entry when empty."""
        async with self._lock:
            user_sockets = self._connections.get(user_id)
            if user_sockets and websocket in user_sockets:
                user_sockets.remove(websocket)
                if not user_sockets:
                    self._connections.pop(user_id, None)

        logger.info("WebSocket disconnected for user %s", user_id)

    async def send_to_user(self, user_id: uuid.UUID, message: dict[str, Any]) -> int:
        """
        Send a JSON payload directly to all connected WebSockets for a specific user.
        Guarantees strict user isolation.
        Returns the number of sockets successfully reached.
        """
        async with self._lock:
            user_sockets = list(self._connections.get(user_id, []))

        if not user_sockets:
            return 0

        delivered = 0
        dead_sockets: list[WebSocket] = []

        for ws in user_sockets:
            try:
                await ws.send_json(message)
                delivered += 1
            except (WebSocketDisconnect, RuntimeError, Exception) as exc:
                logger.debug("Failed sending to socket for user %s: %s", user_id, exc)
                dead_sockets.append(ws)

        # Prune any closed/broken sockets
        if dead_sockets:
            async with self._lock:
                current_sockets = self._connections.get(user_id)
                if current_sockets:
                    for dead_ws in dead_sockets:
                        current_sockets.discard(dead_ws)
                    if not current_sockets:
                        self._connections.pop(user_id, None)

        return delivered

    def broadcast_sync(self, user_id: uuid.UUID, message: dict[str, Any]) -> None:
        """
        Thread-safe synchronous publishing method callable from synchronous services.
        1. Emits to locally connected WebSockets via asyncio.
        2. If Redis is configured, publishes to Redis Pub/Sub for multi-instance delivery.
        """
        # 1. Multi-instance Redis publish (if available)
        try:
            redis_client = get_redis_client()
            if redis_client is not None:
                channel = f"notifications:user:{user_id}"
                redis_client.publish(channel, json.dumps(message))
        except (RedisError, OSError) as exc:
            logger.debug("Redis pub/sub dispatch skipped (offline): %s", exc)
        except Exception as exc:
            logger.warning("Redis pub/sub publish error: %s", exc)

        # 2. Local delivery to active WebSockets in this instance
        loop = self._main_loop
        if loop is None:
            try:
                loop = asyncio.get_running_loop()
            except RuntimeError:
                loop = None

        if loop is not None and loop.is_running():
            try:
                asyncio.run_coroutine_threadsafe(self.send_to_user(user_id, message), loop)
            except Exception as exc:
                logger.debug("Failed to schedule local notification dispatch: %s", exc)
        else:
            # Fallback: run on new temporary loop if needed
            try:
                asyncio.run(self.send_to_user(user_id, message))
            except Exception:
                pass

    def get_active_user_count(self) -> int:
        """Return count of users with at least one active connection."""
        return len(self._connections)

    def is_user_connected(self, user_id: uuid.UUID) -> bool:
        """Return True if user has any active WebSocket connections."""
        return bool(self._connections.get(user_id))


# Global singleton instance
notification_ws_manager = NotificationConnectionManager()
