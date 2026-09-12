"""
migrations/versions/cd34ef56ab78_add_notifications_table.py
------------------------------------------------------------
Phase 42 — Notifications & Academic Alerts.

Adds the `notifications` table to persist academic alerts and notifications
for students, faculty, and administrators.

Migration:
  - Additive only (no existing tables or data modified)
  - Reversible (full downgrade cleanly drops table and indexes)
  - PostgreSQL compatible (uses UUID, TIMESTAMPTZ, Boolean)
  - Preserves all existing records and clean migration chain

Revision: cd34ef56ab78
Down revision: bc23de45fa67
"""

from __future__ import annotations

import uuid

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

# ------------------------------------------------------------------
# Revision identifiers
# ------------------------------------------------------------------

revision = "cd34ef56ab78"
down_revision = "bc23de45fa67"
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create the notifications table and indexes."""

    op.create_table(
        "notifications",
        sa.Column(
            "id",
            postgresql.UUID(as_uuid=True),
            primary_key=True,
            default=uuid.uuid4,
            comment="Unique identifier for this notification.",
        ),
        sa.Column(
            "user_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            nullable=False,
            comment="Recipient user ID.",
        ),
        sa.Column(
            "college_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("institutions.id", ondelete="SET NULL"),
            nullable=True,
            comment="Institution boundary of the notification.",
        ),
        sa.Column(
            "notification_type",
            sa.String(50),
            nullable=False,
            comment="Type of notification (e.g. STUDENT_PERFORMANCE, LEARNING_GAP).",
        ),
        sa.Column(
            "title",
            sa.String(255),
            nullable=False,
            comment="Short summary title of the academic alert.",
        ),
        sa.Column(
            "message",
            sa.Text(),
            nullable=False,
            comment="Supportive academic alert message text.",
        ),
        sa.Column(
            "severity",
            sa.String(20),
            nullable=False,
            server_default="INFO",
            comment="Severity level: INFO, LOW, MEDIUM, HIGH.",
        ),
        sa.Column(
            "is_read",
            sa.Boolean(),
            nullable=False,
            server_default=sa.text("false"),
            comment="Whether the recipient has marked this notification as read.",
        ),
        sa.Column(
            "related_student_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=True,
            comment="Student who this alert concerns.",
        ),
        sa.Column(
            "related_intervention_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("faculty_interventions.id", ondelete="SET NULL"),
            nullable=True,
            comment="Associated faculty intervention if applicable.",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("now()"),
            comment="When the notification was generated.",
        ),
        sa.Column(
            "read_at",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="When the notification was marked as read.",
        ),
    )

    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])
    op.create_index("ix_notifications_college_id", "notifications", ["college_id"])
    op.create_index("ix_notifications_notification_type", "notifications", ["notification_type"])
    op.create_index("ix_notifications_severity", "notifications", ["severity"])
    op.create_index("ix_notifications_is_read", "notifications", ["is_read"])
    op.create_index("ix_notifications_related_student_id", "notifications", ["related_student_id"])
    op.create_index("ix_notifications_related_intervention_id", "notifications", ["related_intervention_id"])
    op.create_index("ix_notifications_created_at", "notifications", ["created_at"])
    op.create_index(
        "ix_notifications_user_unread",
        "notifications",
        ["user_id", "is_read", "created_at"],
    )


def downgrade() -> None:
    """Drop the notifications table and indexes."""

    op.drop_index("ix_notifications_user_unread", table_name="notifications")
    op.drop_index("ix_notifications_created_at", table_name="notifications")
    op.drop_index("ix_notifications_related_intervention_id", table_name="notifications")
    op.drop_index("ix_notifications_related_student_id", table_name="notifications")
    op.drop_index("ix_notifications_is_read", table_name="notifications")
    op.drop_index("ix_notifications_severity", table_name="notifications")
    op.drop_index("ix_notifications_notification_type", table_name="notifications")
    op.drop_index("ix_notifications_college_id", table_name="notifications")
    op.drop_index("ix_notifications_user_id", table_name="notifications")

    op.drop_table("notifications")
