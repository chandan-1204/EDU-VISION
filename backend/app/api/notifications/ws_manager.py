"""
app/api/notifications/ws_manager.py
-----------------------------------
Phase 47 — Real-Time Notification WebSocket Connection Manager.

Hardened with:
  - Per-user multi-tab connection tracking with strict user isolation
  - Single-use short-lived opaque WebSocket authentication tickets
  - Real background Redis Pub/Sub subscriber for multi-instance broadcasting
  - Safe event-loop handling (no cross-loop asyncio.run fallback on bound sockets)
  - Graceful startup, reconnect, and shutdown cleanup
"""

from __future__ import annotations

import asyncio
import json
import logging
import secrets
import time
import uuid
from typing import Any, Optional

from fastapi import WebSocket, WebSocketDisconnect
from redis.exceptions import RedisError

from app.core.config import settings
from app.core.redis_client import get_redis_client

logger = logging.getLogger(__name__)

WS_TICKET_TTL_SECONDS = 30
_WS_TICKET_MEM: dict[str, tuple[str, float]] = {}
_MAX_MEM_TICKETS = 5000


def _prune_mem_tickets() -> None:
    now = time.time()
    expired = [k for k, (_, exp) in _WS_TICKET_MEM.items() if exp < now]
    for k in expired:
        _WS_TICKET_MEM.pop(k, None)
    if len(_WS_TICKET_MEM) > _MAX_MEM_TICKETS:
        overflow = len(_WS_TICKET_MEM) - _MAX_MEM_TICKETS
        oldest = sorted(_WS_TICKET_MEM.keys(), key=lambda k: _WS_TICKET_MEM[k][1])[:overflow]
        for k in oldest:
            _WS_TICKET_MEM.pop(k, None)


def create_ws_ticket(user_id: uuid.UUID | str) -> str:
    """Issue a short-lived, single-use opaque ticket for WebSocket authentication."""
    ticket = secrets.token_urlsafe(32)
    uid_str = str(user_id)
    redis_client = get_redis_client()
    if redis_client is not None:
        try:
            redis_client.set(f"ws:ticket:{ticket}", uid_str, ex=WS_TICKET_TTL_SECONDS)
            return ticket
        except (RedisError, OSError) as exc:
            logger.debug("Redis unavailable for WS ticket; using memory fallback: %s", exc)

    _prune_mem_tickets()
    _WS_TICKET_MEM[ticket] = (uid_str, time.time() + WS_TICKET_TTL_SECONDS)
    return ticket


def consume_ws_ticket(ticket: str) -> Optional[str]:
    """Atomically consume a single-use WebSocket auth ticket."""
    if not ticket or not isinstance(ticket, str):
        return None

    redis_client = get_redis_client()
    if redis_client is not None:
        try:
            key = f"ws:ticket:{ticket}"
            if hasattr(redis_client, "getdel"):
                val = redis_client.getdel(key)
            else:
                pipe = redis_client.pipeline()
                pipe.get(key)
                pipe.delete(key)
                val = pipe.execute()[0]
            if val:
                return val.decode("utf-8") if isinstance(val, bytes) else str(val)
        except (RedisError, OSError) as exc:
            logger.debug("Redis unavailable consuming WS ticket: %s", exc)

    _prune_mem_tickets()
    entry = _WS_TICKET_MEM.pop(ticket, None)
    if entry and entry[1] >= time.time():
        return entry[0]
    return None


class NotificationConnectionManager:
    """Manages active WebSockets and multi-instance Redis Pub/Sub fan-out."""

    def __init__(self) -> None:
        self._connections: dict[uuid.UUID, set[WebSocket]] = {}
        self._lock: Optional[asyncio.Lock] = None
        self._lock_loop: Optional[asyncio.AbstractEventLoop] = None
        self._main_loop: Optional[asyncio.AbstractEventLoop] = None
        self._redis_listener_task: Optional[asyncio.Task] = None
        self._stop_event: Optional[asyncio.Event] = None

    def _get_lock(self) -> asyncio.Lock:
        loop = asyncio.get_running_loop()
        if self._lock is None or self._lock_loop is not loop:
            self._lock = asyncio.Lock()
            self._lock_loop = loop
        return self._lock

    def set_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        self._main_loop = loop

    async def connect(self, websocket: WebSocket, user_id: uuid.UUID) -> None:
        await websocket.accept()
        lock = self._get_lock()
        async with lock:
            self._connections.setdefault(user_id, set()).add(websocket)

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
        lock = self._get_lock()
        async with lock:
            user_sockets = self._connections.get(user_id)
            if user_sockets and websocket in user_sockets:
                user_sockets.remove(websocket)
                if not user_sockets:
                    self._connections.pop(user_id, None)

        logger.info("WebSocket disconnected for user %s", user_id)

    async def send_to_user(self, user_id: uuid.UUID, message: dict[str, Any]) -> int:
        lock = self._get_lock()
        async with lock:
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

        if dead_sockets:
            async with lock:
                current_sockets = self._connections.get(user_id)
                if current_sockets:
                    for dead_ws in dead_sockets:
                        current_sockets.discard(dead_ws)
                    if not current_sockets:
                        self._connections.pop(user_id, None)

        return delivered

    def broadcast_sync(self, user_id: uuid.UUID, message: dict[str, Any]) -> None:
        """
        Thread-safe publish from synchronous services.
        1. Publishes to Redis Pub/Sub for multi-instance fan-out (if online).
        2. Schedules local delivery on the registered event loop (without unsafe cross-loop asyncio.run).
        """
        try:
            redis_client = get_redis_client()
            if redis_client is not None:
                channel = f"notifications:user:{user_id}"
                redis_client.publish(channel, json.dumps(message))
        except (RedisError, OSError) as exc:
            logger.debug("Redis pub/sub dispatch skipped (offline): %s", exc)
        except Exception as exc:
            logger.warning("Redis pub/sub publish error: %s", type(exc).__name__)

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
                logger.debug("Failed scheduling local notification dispatch: %s", exc)

    # -----------------------------------------------------------------
    # Redis Pub/Sub Subscriber Lifecycle
    # -----------------------------------------------------------------

    def start_redis_listener(self) -> None:
        """Start background Redis Pub/Sub listener task on the active event loop."""
        if settings.TESTING or (settings.RATE_LIMIT_STORAGE or "").lower() == "memory":
            logger.debug("Redis Pub/Sub listener skipped (testing or memory mode).")
            return
        if self._redis_listener_task is not None and not self._redis_listener_task.done():
            return
        try:
            loop = asyncio.get_running_loop()
            self._stop_event = asyncio.Event()
            self._redis_listener_task = loop.create_task(self._redis_pubsub_loop())
        except RuntimeError:
            logger.debug("No running event loop; Redis Pub/Sub listener deferred.")

    async def stop_redis_listener(self) -> None:
        """Gracefully terminate background Redis Pub/Sub listener."""
        if self._stop_event is not None:
            self._stop_event.set()
        if self._redis_listener_task is not None:
            self._redis_listener_task.cancel()
            try:
                await self._redis_listener_task
            except (asyncio.CancelledError, Exception):
                pass
            self._redis_listener_task = None

    async def _redis_pubsub_loop(self) -> None:
        """Subscribe to `notifications:user:*` off the event loop and forward payloads."""
        backoff = 1.0
        offline_logged = False
        while self._stop_event is not None and not self._stop_event.is_set():
            pubsub = None
            try:
                redis_client = get_redis_client()
                if redis_client is None:
                    await asyncio.sleep(5.0)
                    continue

                def _subscribe():
                    ps = redis_client.pubsub(ignore_subscribe_messages=True)
                    ps.psubscribe("notifications:user:*")
                    return ps

                # Run blocking network connect/subscribe off the asyncio event loop
                pubsub = await asyncio.to_thread(_subscribe)
                backoff = 1.0
                if offline_logged:
                    logger.info("Redis notification Pub/Sub listener reconnected.")
                    offline_logged = False
                else:
                    logger.info("Redis notification Pub/Sub listener subscribed to notifications:user:*")

                while not self._stop_event.is_set():
                    msg = await asyncio.to_thread(pubsub.get_message, timeout=1.0)
                    if msg and msg.get("type") == "pmessage":
                        channel = msg.get("channel", "")
                        if isinstance(channel, bytes):
                            channel = channel.decode("utf-8")
                        raw_data = msg.get("data", "")
                        if isinstance(raw_data, bytes):
                            raw_data = raw_data.decode("utf-8")
                        try:
                            target_uid = uuid.UUID(channel.split(":")[-1])
                            payload = json.loads(raw_data)
                            await self.send_to_user(target_uid, payload)
                        except (ValueError, json.JSONDecodeError) as parse_exc:
                            logger.debug("Ignoring malformed Redis notification message: %s", parse_exc)
                    await asyncio.sleep(0.05)

            except asyncio.CancelledError:
                break
            except (RedisError, OSError) as exc:
                if not offline_logged:
                    logger.info(
                        "Redis Pub/Sub unavailable (%s); continuing with local delivery and retrying in background.",
                        exc,
                    )
                    offline_logged = True
                await asyncio.sleep(min(60.0, backoff))
                backoff = min(60.0, backoff * 2)
            except Exception as exc:
                if not offline_logged:
                    logger.warning("Unexpected Redis Pub/Sub listener error: %s", type(exc).__name__)
                    offline_logged = True
                await asyncio.sleep(min(60.0, backoff))
                backoff = min(60.0, backoff * 2)
            finally:
                if pubsub is not None:
                    try:
                        await asyncio.to_thread(pubsub.close)
                    except Exception:
                        pass

    def get_active_user_count(self) -> int:
        return len(self._connections)

    def is_user_connected(self, user_id: uuid.UUID) -> bool:
        return bool(self._connections.get(user_id))


notification_ws_manager = NotificationConnectionManager()
