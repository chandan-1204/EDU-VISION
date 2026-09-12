"""
app/api/notifications/router.py
--------------------------------
Phase 42 — Notifications & Academic Alerts Router.

Endpoints for user-scoped notification retrieval, unread count polling,
and read status state transitions.
"""

from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.auth.dependencies import get_current_active_user
from app.api.notifications.service import (
    get_unread_notification_count,
    get_user_notifications,
    mark_all_notifications_as_read,
    mark_notification_as_read,
)
from app.database.database import get_db
from app.database.models.user import User
from app.database.schemas.notification import (
    MarkAllReadResponse,
    NotificationItem,
    UnreadCountResponse,
)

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
