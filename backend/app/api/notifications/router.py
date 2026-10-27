"""
app/api/notifications/router.py
--------------------------------
Phase 42 — Notifications & Academic Alerts Router.

Endpoints for user-scoped notification retrieval, unread count polling,
and read status state transitions.
"""

from __future__ import annotations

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
from app.api.notifications.ws_manager import notification_ws_manager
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
    """
    Retrieve academic alerts and notifications for the current authenticated user.
    Strictly user-scoped and institution-isolated.
    """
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
    """
    Return count of unread notifications for the current authenticated user.
    """
    count = get_unread_notification_count(db=db, current_user=current_user)
    return UnreadCountResponse(unread_count=count)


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
    """
    Mark a specific notification as read.
    Enforces user ownership: cross-user modification is rejected (403/404).
    """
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
    """
    Mark all unread notifications for the authenticated user as read.
    """
    count = mark_all_notifications_as_read(
        db=db,
        current_user=current_user,
    )
    return MarkAllReadResponse(
        marked_count=count,
        message=f"{count} notification(s) marked as read.",
    )


# ---------------------------------------------------------------------------
# Phase 47: Authenticated Real-Time WebSocket Endpoint
# ---------------------------------------------------------------------------

@router.websocket("/ws")
async def notifications_websocket(
    websocket: WebSocket,
    token: Optional[str] = Query(None),
) -> None:
    """
    Real-time notification WebSocket endpoint for authenticated users.

    Phase 47:
      - Authenticates via JWT query parameter: `?token=<jwt>`
      - Strictly enforces user and institution boundary isolation
      - Dispatches unread counts and new notifications in real-time
      - Heartbeat / ping-pong handling
      - Safe disconnect and resource cleanup
    """
    if not token:
        await websocket.close(
            code=status.WS_1008_POLICY_VIOLATION,
            reason="Missing authentication token",
        )
        return

    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        sub: Optional[str] = payload.get("sub")
        if not sub:
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION,
                reason="Invalid token payload",
            )
            return
    except ExpiredSignatureError:
        await websocket.close(
            code=status.WS_1008_POLICY_VIOLATION,
            reason="Token expired",
        )
        return
    except JWTError:
        await websocket.close(
            code=status.WS_1008_POLICY_VIOLATION,
            reason="Invalid authentication token",
        )
        return

    # User lookup & authorization with short-lived session
    with SessionLocal() as db:
        user = None
        # Standard access tokens store user UUID string in 'sub'
        try:
            user_uuid = uuid.UUID(sub)
            user = db.execute(select(User).where(User.id == user_uuid)).scalars().first()
        except (ValueError, AttributeError):
            pass

        # Fallback for tokens storing email in 'sub'
        if not user:
            user = db.execute(select(User).where(User.email == sub)).scalars().first()

        if not user or not user.is_active or user.status == AccountStatus.SUSPENDED:
            await websocket.close(
                code=status.WS_1008_POLICY_VIOLATION,
                reason="User unauthorized or inactive",
            )
            return
        user_id = user.id
        college_id = str(user.college_id) if user.college_id else None
        unread_count = get_unread_notification_count(db=db, current_user=user)

    # Register WebSocket with connection manager
    await notification_ws_manager.connect(websocket, user_id)

    # Dispatch initial sync event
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

    # Message & keep-alive loop
    try:
        while True:
            data = await websocket.receive_text()
            try:
                msg = json.loads(data)
                msg_type = msg.get("type", "").lower()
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
                        "unread_count": count,
                    })
            except json.JSONDecodeError:
                if data.strip().lower() == "ping":
                    await websocket.send_json({"type": "pong"})
    except WebSocketDisconnect:
        await notification_ws_manager.disconnect(websocket, user_id)
    except Exception as exc:
        logger.debug("WebSocket error for user %s: %s", user_id, exc)
        await notification_ws_manager.disconnect(websocket, user_id)

