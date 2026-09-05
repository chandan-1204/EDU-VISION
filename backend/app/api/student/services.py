"""
app/api/student/services.py
---------------------------

Service layer for Student operations with multi-college isolation.
"""

from __future__ import annotations

import uuid
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.roles import UserRole
from app.database.models.user import User


def get_student_by_user_id(
    db: Session,
    user_id: uuid.UUID,
) -> Optional[User]:
    """
    Fetch a student by user ID with institution and student_profile preloaded.
    Returns None if user does not exist or is not a student.
    """
    stmt = (
        select(User)
        .options(
            joinedload(User.student_profile),
            joinedload(User.institution),
        )
        .where(
            User.id == user_id,
            User.role == UserRole.STUDENT,
        )
    )
    return db.execute(stmt).scalar_one_or_none()


def list_students_by_college(
    db: Session,
    college_id: Optional[uuid.UUID],
) -> List[User]:
    """
    List all students belonging to a specific college.
    If college_id is None, returns an empty list (to avoid leaking data across colleges).
    """
    if college_id is None:
        return []

    stmt = (
        select(User)
        .options(
            joinedload(User.student_profile),
            joinedload(User.institution),
        )
        .where(
            User.role == UserRole.STUDENT,
            User.college_id == college_id,
        )
        .order_by(User.created_at.desc())
    )
    return list(db.execute(stmt).scalars().all())
