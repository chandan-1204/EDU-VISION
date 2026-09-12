"""
app/database/models/notification.py
-----------------------------------
Phase 42 — Notifications & Academic Alerts.

SQLAlchemy model for persistent academic alerts and notifications for
students, teachers, and administrators.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base

if TYPE_CHECKING:
    from app.database.models.faculty_intervention import FacultyIntervention
    from app.database.models.institution import Institution
    from app.database.models.user import User


class Notification(Base):
    """
    Persistent academic alert / notification record for a user.
    """

    __tablename__ = "notifications"

    __table_args__ = (
        Index("ix_notifications_user_unread", "user_id", "is_read", "created_at"),
        {"extend_existing": True},
    )

    # ------------------------------------------------------------------
    # Primary Key
    # ------------------------------------------------------------------

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for this notification.",
    )

    # ------------------------------------------------------------------
    # Ownership & Institution Scoping
    # ------------------------------------------------------------------

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Recipient user ID.",
    )

    college_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Institution boundary of the notification.",
    )

    # ------------------------------------------------------------------
    # Notification Details
    # ------------------------------------------------------------------

    notification_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Type of notification (e.g. STUDENT_PERFORMANCE, LEARNING_GAP).",
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Short summary title of the academic alert.",
    )

    message: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Supportive academic alert message text.",
    )

    severity: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="INFO",
        server_default="INFO",
        index=True,
        comment="Severity level: INFO, LOW, MEDIUM, HIGH.",
    )

    is_read: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        index=True,
        comment="Whether the recipient has marked this notification as read.",
    )

    # ------------------------------------------------------------------
    # Optional Related Entities
    # ------------------------------------------------------------------

    related_student_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Student who this alert concerns (for teachers/admins).",
    )

    related_intervention_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("faculty_interventions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Associated faculty intervention if applicable.",
    )

    # ------------------------------------------------------------------
    # Timestamps
    # ------------------------------------------------------------------

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        index=True,
        comment="When the notification was generated.",
    )

    read_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="When the notification was marked as read.",
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------

    recipient: Mapped[User] = relationship(
        "User",
        foreign_keys=[user_id],
        backref="notifications",
    )

    institution: Mapped[Institution | None] = relationship(
        "Institution",
        foreign_keys=[college_id],
    )

    related_student: Mapped[User | None] = relationship(
        "User",
        foreign_keys=[related_student_id],
    )

    related_intervention: Mapped[FacultyIntervention | None] = relationship(
        "FacultyIntervention",
        foreign_keys=[related_intervention_id],
    )
