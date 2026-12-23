"""
app/api/notifications/router.py
--------------------------------
Phase 42 & 47 — Notifications & Academic Alerts Router.

Hardened WebSocket authentication:
  - Preferred: short-lived single-use opaque ticket via POST /notifications/ws-ticket
    then WS /notifications/ws?ticket=<ticket>
  - Supported: first-frame JSON auth {"type": "auth", "token": "<jwt>"} (no JWT in URL)
  - Strictly enforces AccountStatus.ACTIVE (rejects pending/invited/deactivated/suspended)
  - Legacy ?token=<jwt> disabled unless ALLOW_WS_QUERY_TOKEN=true
"""

from __future__ import annotations

import asyncio
import json
import logging
import uuid
from datetime import datetime, timezone
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, WebSocket, WebSocketDisconnect, status
from jose import ExpiredSignatureError, JWTError, jwt
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.auth.dependencies import get_current_active_user
from app.api.notifications.service import (
    get_unread_notification_count,
    get_user_notifications,
    mark_all_notifications_as_read,
    mark_notification_as_read,
)
from app.api.notifications.ws_manager import (
    WS_TICKET_TTL_SECONDS,
    consume_ws_ticket,
    create_ws_ticket,
    notification_ws_manager,
)
from app.core.config import settings
from app.core.roles import AccountStatus
from app.database.database import SessionLocal, get_db
from app.database.models.notification import Notification
from app.database.models.user import User
from app.database.schemas.notification import (
    MarkAllReadResponse,
    NotificationItem,
    UnreadCountResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/notifications",
    tags=["Notifications & Alerts"],
)


@router.get(
    "",
    response_model=List[NotificationItem],
    summary="List notifications for authenticated user",
)
def list_notifications(
    unread_only: bool = Query(False, description="Filter for unread notifications only."),
    notification_type: Optional[str] = Query(None, description="Filter by notification type."),
    severity: Optional[str] = Query(None, description="Filter by severity level (INFO, LOW, MEDIUM, HIGH)."),
    limit: int = Query(50, ge=1, le=100, description="Page limit."),
    offset: int = Query(0, ge=0, description="Page offset."),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> List[NotificationItem]:
    return get_user_notifications(
        db=db,
        current_user=current_user,
        unread_only=unread_only,
        notification_type=notification_type,
        severity=severity,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/unread-count",
    response_model=UnreadCountResponse,
    summary="Get unread notification count",
)
def get_unread_count(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> UnreadCountResponse:
    count = get_unread_notification_count(db=db, current_user=current_user)
    return UnreadCountResponse(unread_count=count)


@router.post(
    "/ws-ticket",
    summary="Issue short-lived single-use WebSocket authentication ticket",
)
def issue_ws_ticket(
    current_user: User = Depends(get_current_active_user),
) -> dict[str, str | int]:
    """
    Issue a 30-second single-use opaque ticket so clients never need to place
    a long-lived JWT in WebSocket URL query parameters.
    """
    ticket = create_ws_ticket(current_user.id)
    return {"ticket": ticket, "expires_in": WS_TICKET_TTL_SECONDS}


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationItem,
    summary="Mark single notification as read",
)
def mark_as_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> NotificationItem:
    return mark_notification_as_read(
        db=db,
        current_user=current_user,
        notification_id=notification_id,
    )


@router.patch(
    "/read-all",
    response_model=MarkAllReadResponse,
    summary="Mark all user notifications as read",
)
def mark_all_read(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> MarkAllReadResponse:
    count = mark_all_notifications_as_read(
        db=db,
        current_user=current_user,
    )
    return MarkAllReadResponse(
        marked_count=count,
        message=f"{count} notification(s) marked as read.",
    )


def _decode_ws_jwt_subject(raw_token: str) -> tuple[Optional[str], Optional[str]]:
    """Decode JWT token and return (sub, error_reason)."""
    try:
        payload = jwt.decode(
            raw_token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        tok_type = payload.get("typ")
        if tok_type is not None and tok_type != "access":
            return None, "Invalid token type"
        sub = payload.get("sub")
        if not sub:
            return None, "Invalid token payload"
        return str(sub), None
    except ExpiredSignatureError:
        return None, "Token expired"
    except JWTError:
        return None, "Invalid authentication token"


def _load_active_ws_user(sub: str) -> tuple[Optional[uuid.UUID], Optional[str], int]:
    """Resolve active user strictly enforcing AccountStatus.ACTIVE."""
    with SessionLocal() as db:
        user = None
        try:
            user_uuid = uuid.UUID(sub)
            user = db.execute(select(User).where(User.id == user_uuid)).scalars().first()
        except (ValueError, AttributeError):
            user = None

        if not user:
            return None, None, 0

        user_status = user.status.value if hasattr(user.status, "value") else str(user.status)
        if not user.is_active or user_status != AccountStatus.ACTIVE.value:
            return None, None, 0

        college_id = str(user.college_id) if user.college_id else None
        unread_count = get_unread_notification_count(db=db, current_user=user)
        return user.id, college_id, unread_count


@router.websocket("/ws")
async def notifications_websocket(
    websocket: WebSocket,
    ticket: Optional[str] = Query(None),
    token: Optional[str] = Query(None),
) -> None:
    """
    Real-time notification WebSocket endpoint.
    Preferred authentication: `?ticket=<single-use-opaque-ticket>` from POST /notifications/ws-ticket.
    Alternative authentication: connect without query token, send `{"type":"auth","token":"<jwt>"}` as first frame.
    """
    sub: Optional[str] = None
    accepted_early = False

    if ticket:
        sub = consume_ws_ticket(ticket)
        if not sub:
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION,
                reason="Invalid or expired WebSocket ticket",
            )
            return
    elif token and settings.ALLOW_WS_QUERY_TOKEN and not settings.is_production:
        sub, err = _decode_ws_jwt_subject(token)
        if err or not sub:
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION,
                reason=err or "Invalid authentication token",
            )
            return
    elif token:
        await websocket.close(
            code=status.WS_1008_POLICY_VIOLATION,
            reason="Query-string JWT authentication is disabled; use /notifications/ws-ticket",
        )
        return
    else:
        # Support secure first-frame authentication (never logs token in URLs)
        await websocket.accept()
        accepted_early = True
        try:
            raw_auth = await asyncio.wait_for(websocket.receive_text(), timeout=5.0)
            auth_msg = json.loads(raw_auth)
            if not isinstance(auth_msg, dict) or auth_msg.get("type") != "auth" or not auth_msg.get("token"):
                await websocket.close(
                    code=status.WS_1008_POLICY_VIOLATION,
                    reason="Missing authentication credentials",
                )
                return
            sub, err = _decode_ws_jwt_subject(str(auth_msg["token"]))
            if err or not sub:
                await websocket.close(
                    code=status.WS_1008_POLICY_VIOLATION,
                    reason=err or "Invalid authentication token",
                )
                return
        except (asyncio.TimeoutError, json.JSONDecodeError, WebSocketDisconnect, Exception):
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION,
                reason="Authentication timeout or invalid frame",
            )
            return

    user_id, college_id, unread_count = _load_active_ws_user(sub)
    if user_id is None:
        await websocket.close(
            code=status.WS_1008_POLICY_VIOLATION,
            reason="User unauthorized or inactive",
        )
        return

    if accepted_early:
        lock = notification_ws_manager._get_lock()
        async with lock:
            notification_ws_manager._connections.setdefault(user_id, set()).add(websocket)
        notification_ws_manager.set_loop(asyncio.get_running_loop())
    else:
        await notification_ws_manager.connect(websocket, user_id)

    try:
        await websocket.send_json({
            "type": "INITIAL_SYNC",
            "user_id": str(user_id),
            "college_id": college_id,
            "unread_count": unread_count,
            "connected_at": datetime.now(timezone.utc).isoformat(),
        })
    except Exception:
        await notification_ws_manager.disconnect(websocket, user_id)
        return

    try:
        while True:
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                msg_type = str(msg.get("type", "")).lower()
                if msg_type == "ping":
                    await websocket.send_json({
                        "type": "pong",
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                    })
                elif msg_type == "sync_unread":
                    with SessionLocal() as db:
                        count = db.execute(
                            select(func.count(Notification.id)).where(
                                Notification.user_id == user_id,
                                Notification.is_read == False,  # noqa: E712
                            )
                        ).scalar() or 0
                    await websocket.send_json({
                        "type": "UNREAD_COUNT_SYNC",
                        "unread_count": int(count),
                    })
            except json.JSONDecodeError:
                if data.strip().lower() == "ping":
                    await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        await notification_ws_manager.disconnect(websocket, user_id)
    except Exception as exc:
        logger.debug("WebSocket error for user %s: %s", user_id, type(exc).__name__)
        await notification_ws_manager.disconnect(websocket, user_id)
