"""
app/database/models/faculty_intervention.py
--------------------------------------------

Phase 39 — Faculty Intervention Tracking & Student Progress Loop.

SQLAlchemy model for persistent faculty academic interventions, lifecycle
state management (RECOMMENDED -> ACKNOWLEDGED -> IN_PROGRESS -> COMPLETED/DISMISSED),
faculty academic notes, and empirical outcome tracking.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any, List

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base

if TYPE_CHECKING:
    from app.database.models.institution import Institution
    from app.database.models.user import User


class FacultyIntervention(Base):
    """
    Persistent record of a faculty academic intervention for a student.

    Allows faculty to record, track, update lifecycle states, add academic
    notes, and measure post-intervention performance shifts.
    """

    __tablename__ = "faculty_interventions"

    __table_args__ = {"extend_existing": True}

    # ------------------------------------------------------------------
    # Primary Key
    # ------------------------------------------------------------------

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for this faculty intervention.",
    )

    # ------------------------------------------------------------------
    # Ownership & Institution Scoping
    # ------------------------------------------------------------------

    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Target student for this intervention.",
    )

    college_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Institution affiliation of the student/intervention.",
    )

    created_by: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Teacher or administrator who created/recorded this intervention.",
    )

    # ------------------------------------------------------------------
    # Pedagogical Directive Attributes
    # ------------------------------------------------------------------

    intervention_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Intervention directive type (e.g. CONCEPT_SUPPORT, ANSWER_WRITING_SUPPORT).",
    )

    severity: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        index=True,
        comment="Urgency severity (CRITICAL, HIGH, MODERATE, LOW).",
    )

    priority: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=1,
        server_default="1",
        comment="Numerical priority rank (1 is highest).",
    )

    topic: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
        comment="Syllabus topic targeted by this intervention.",
    )

    reason: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Constructive, evidence-based reason explaining why intervention is needed.",
    )

    evidence: Mapped[list[str] | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Supporting performance and learning gap evidence strings.",
    )

    recommended_action: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Actionable faculty pedagogical directive.",
    )

    expected_outcome: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="Target measurable academic improvement outcome.",
    )

    # ------------------------------------------------------------------
    # Lifecycle & Faculty Notes
    # ------------------------------------------------------------------

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="RECOMMENDED",
        server_default="RECOMMENDED",
        index=True,
        comment="Intervention status: RECOMMENDED, ACKNOWLEDGED, IN_PROGRESS, COMPLETED, DISMISSED.",
    )

    faculty_note: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        comment="Concise faculty notes, observations, or check-in logs.",
    )

    # ------------------------------------------------------------------
    # Timestamps
    # ------------------------------------------------------------------

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
        comment="Timestamp when intervention was created/recommended.",
    )

    acknowledged_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when faculty acknowledged the intervention.",
    )

    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Timestamp when intervention was marked COMPLETED.",
    )

    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        onupdate=func.now(),
        comment="Timestamp when record was last updated.",
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------

    student: Mapped["User"] = relationship(
        "User",
        foreign_keys=[student_id],
    )

    creator: Mapped["User | None"] = relationship(
        "User",
        foreign_keys=[created_by],
    )

    institution: Mapped["Institution | None"] = relationship(
        "Institution",
        foreign_keys=[college_id],
    )

    # ------------------------------------------------------------------
    # Representation
    # ------------------------------------------------------------------

    def __repr__(self) -> str:
        return (
            f"<FacultyIntervention("
            f"id='{self.id}', "
            f"student_id='{self.student_id}', "
            f"type='{self.intervention_type}', "
            f"status='{self.status}'"
            f")>"
        )
