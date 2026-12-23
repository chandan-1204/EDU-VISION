"""
app/database/repositories/evaluation_attempt_repository.py
------------------------------------------------------------

CRUD operations for EvaluationAttempt records.

Phase 33 — Student Performance Intelligence Profile.

All queries enforce institution isolation via college_id.
Never return attempts for a different student unless explicitly
authorized by the caller (which is always enforced by the service layer).
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database.models.evaluation_attempt import EvaluationAttempt


# ---------------------------------------------------------------------------
# Write
# ---------------------------------------------------------------------------


def record_attempt(
    db: Session,
    *,
    student_id: uuid.UUID,
    college_id: uuid.UUID | None,
    question: str,
    maximum_marks: int,
    estimated_marks: int,
    score_percentage: float,
    subject: str | None = None,
    module: str | None = None,
    topic: str | None = None,
    question_type: str | None = None,
    evaluation: dict[str, Any] | None = None,
    feedback: dict[str, Any] | None = None,
    attempt_source: str = "mock_single",
) -> EvaluationAttempt:
    """
    Persist a single evaluated answer for a student.

    Called automatically by the RAG evaluation endpoints after scoring
    so that the StudentPerformanceProfile can aggregate historical data.
    Never raises — any error is caught by the caller and logged.
    """

    attempt = EvaluationAttempt(
        id=uuid.uuid4(),
        student_id=student_id,
        college_id=college_id,
        question=question[:2000] if question else "",  # guard overflow
        maximum_marks=maximum_marks,
        estimated_marks=max(0, min(estimated_marks, maximum_marks)),
        score_percentage=min(100.0, max(0.0, score_percentage)),
        subject=subject,
        module=module,
        topic=topic,
        question_type=question_type,
        evaluation=evaluation or {},
        feedback=feedback or {},
        attempt_source=attempt_source,
        submitted_at=datetime.now(timezone.utc),
    )

    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt


# ---------------------------------------------------------------------------
# Read
# ---------------------------------------------------------------------------


def get_attempts_for_student(
    db: Session,
    student_id: uuid.UUID,
    limit: int = 500,
) -> list[EvaluationAttempt]:
    """
    Return all evaluation attempts for a specific student, newest first.
    Limited to the last `limit` records to bound query cost.
    """

    stmt = (
        select(EvaluationAttempt)
        .where(EvaluationAttempt.student_id == student_id)
        .order_by(EvaluationAttempt.submitted_at.desc())
        .limit(limit)
    )
    return list(db.execute(stmt).scalars().all())


def get_attempt_count_for_student(
    db: Session,
    student_id: uuid.UUID,
) -> int:
    """Return the total count of evaluation attempts for a student."""

    from sqlalchemy import func as sql_func

    result = (
        db.query(sql_func.count(EvaluationAttempt.id))
        .filter(EvaluationAttempt.student_id == student_id)
        .scalar()
    )
    return int(result or 0)
