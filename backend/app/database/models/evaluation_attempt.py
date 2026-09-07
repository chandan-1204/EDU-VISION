"""
app/database/models/evaluation_attempt.py
------------------------------------------

SQLAlchemy model for individual student answer evaluation attempts.

Phase 33: Student Performance Intelligence Profile.

Each row represents one evaluated answer from a mock exam (single or full).
Created automatically when a student submits an answer to /rag/mock-exam/evaluate
or /rag/mock-exam/full/evaluate.

This is the persistent foundation for the StudentPerformanceProfile aggregation.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, Any

from sqlalchemy import (
    DateTime,
    Float,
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


class EvaluationAttempt(Base):
    """
    Stores one evaluated answer for a student.

    Each mock exam evaluation (single or full) produces one EvaluationAttempt
    per question. The full evaluation and feedback dicts from MockAnswerEvaluator
    are stored in JSONB so they can be re-aggregated at any time.

    Institution isolation is enforced via college_id.
    Students can only view their own attempts.
    """

    __tablename__ = "evaluation_attempts"

    __table_args__ = {"extend_existing": True}

    # ------------------------------------------------------------------
    # Primary Key
    # ------------------------------------------------------------------

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for this evaluation attempt.",
    )

    # ------------------------------------------------------------------
    # Ownership & Institution
    # ------------------------------------------------------------------

    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Student who submitted this answer.",
    )

    college_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Institution the student belongs to at time of attempt.",
    )

    # ------------------------------------------------------------------
    # Question & Answer Metadata
    # ------------------------------------------------------------------

    question: Mapped[str] = mapped_column(
        Text,
        nullable=False,
        comment="The VTU question text that was answered.",
    )

    maximum_marks: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=10,
        comment="Maximum marks for this question.",
    )

    estimated_marks: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        comment="Marks awarded by the evaluation engine.",
    )

    score_percentage: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
        comment="Score as a percentage (0–100).",
    )

    # ------------------------------------------------------------------
    # Academic Classification (derived from QuestionAnalyzer)
    # ------------------------------------------------------------------

    subject: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        index=True,
        comment="Identified academic subject.",
    )

    module: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        index=True,
        comment="Identified module (e.g. 'Module 5').",
    )

    topic: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        comment="Identified topic extracted from the question.",
    )

    question_type: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Classified question type (e.g. 'explanation', 'architecture').",
    )

    # ------------------------------------------------------------------
    # Full Evaluation Data (JSONB)
    # ------------------------------------------------------------------

    evaluation: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Full evaluation dict from MockAnswerEvaluator (Phase 24).",
    )

    feedback: Mapped[dict[str, Any] | None] = mapped_column(
        JSONB,
        nullable=True,
        comment="Full feedback dict from MockAnswerEvaluator (Phase 24).",
    )

    # ------------------------------------------------------------------
    # Attempt Source
    # ------------------------------------------------------------------

    attempt_source: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        default="mock_single",
        server_default="mock_single",
        comment="Origin of this attempt: 'mock_single' or 'mock_full'.",
    )

    # ------------------------------------------------------------------
    # Timestamps
    # ------------------------------------------------------------------

    submitted_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
        index=True,
        comment="When the student submitted this answer.",
    )

    # ------------------------------------------------------------------
    # Relationships
    # ------------------------------------------------------------------

    student: Mapped["User"] = relationship(
        "User",
        foreign_keys=[student_id],
        back_populates="evaluation_attempts",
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
            f"<EvaluationAttempt("
            f"student_id='{self.student_id}', "
            f"marks={self.estimated_marks}/{self.maximum_marks}, "
            f"topic='{self.topic}'"
            f")>"
        )
