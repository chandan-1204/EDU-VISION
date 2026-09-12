"""
app/database/schemas/notification.py
------------------------------------
Phase 42 — Notifications & Academic Alerts Pydantic Schemas.

All schemas enforce strict credential hygiene:
Passwords, password hashes, salts, reset tokens, and OTPs are never exposed.
"""

from __future__ import annotations

import enum
import uuid
from datetime import datetime
from typing import Any, List, Optional

from pydantic import BaseModel, ConfigDict, Field


class NotificationType(str, enum.Enum):
    STUDENT_PERFORMANCE = "STUDENT_PERFORMANCE"
    LEARNING_GAP = "LEARNING_GAP"
    RECOMMENDATION = "RECOMMENDATION"
    INTERVENTION = "INTERVENTION"
    INTERVENTION_OUTCOME = "INTERVENTION_OUTCOME"
    FACULTY_ATTENTION = "FACULTY_ATTENTION"
    ACADEMIC_REMINDER = "ACADEMIC_REMINDER"
    SYSTEM = "SYSTEM"


class NotificationSeverity(str, enum.Enum):
    INFO = "INFO"
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"


class NotificationItem(BaseModel):
    """
    Representation of a user notification or academic alert.
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    user_id: uuid.UUID
    college_id: Optional[uuid.UUID] = None
    notification_type: str = Field(..., description="Notification category or alert type.")
    title: str = Field(..., description="Brief title of the academic notification.")
    message: str = Field(..., description="Supportive, evidence-grounded academic text.")
    severity: str = Field(default="INFO", description="Urgency/importance: INFO, LOW, MEDIUM, HIGH.")
    is_read: bool = Field(default=False, description="Read state of this notification.")
    related_student_id: Optional[uuid.UUID] = Field(default=None, description="Related student if applicable.")
    related_intervention_id: Optional[uuid.UUID] = Field(default=None, description="Related intervention if applicable.")
    created_at: str = Field(..., description="ISO 8601 creation timestamp.")
    read_at: Optional[str] = Field(default=None, description="ISO 8601 read timestamp.")


class UnreadCountResponse(BaseModel):
    """
    Unread notifications count for the authenticated user.
    """

    unread_count: int = Field(default=0, description="Total unread notifications count.")


class MarkAllReadResponse(BaseModel):
    """
    Result of marking all notifications as read.
    """

    marked_count: int = Field(default=0, description="Number of notifications marked as read.")
    message: str = Field(default="All notifications marked as read.", description="Status message.")


class NotificationListResponse(BaseModel):
    """
    Paginated notification listing response.
    """

    total: int = 0
    unread_count: int = 0
    items: List[NotificationItem] = Field(default_factory=list)
