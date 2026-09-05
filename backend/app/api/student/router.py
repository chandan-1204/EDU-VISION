"""
app/api/student/router.py
-------------------------

Student API endpoints with strict college isolation and IDOR protection.
"""

from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.auth.dependencies import (
    get_current_active_user,
    require_teacher,
    verify_student_access,
)
from app.api.student.services import (
    get_student_by_user_id,
    list_students_by_college,
)
from app.core.roles import UserRole
from app.database.database import get_db
from app.database.models.user import User
from app.database.schemas.user import UserResponse

router = APIRouter(
    prefix="/students",
    tags=["Students"],
)


@router.get(
    "/me",
    response_model=UserResponse,
    summary="Get current student profile",
)
def get_current_student_profile(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    """
    Return the authenticated student's full identity, college, and academic profile.
    """
    user = get_student_by_user_id(db, current_user.id)
    if user is None:
        # Fallback to current_user if profile record isn't initialized yet
        return UserResponse.from_user(current_user)
    return UserResponse.from_user(user)


@router.get(
    "",
    response_model=List[UserResponse],
    summary="List students in teacher/admin's college",
)
def list_college_students(
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> List[UserResponse]:
    """
    Return all students within the caller's college.
    Super Admin receives all students if not scoped to a college.
    Teachers and College Admins ONLY receive students from their own college.
    """
    if current_user.role == UserRole.SUPER_ADMIN and current_user.college_id is None:
        # Super admin global view
        from sqlalchemy import select
        stmt = (
            select(User)
            .where(User.role == UserRole.STUDENT)
            .order_by(User.created_at.desc())
        )
        users = list(db.execute(stmt).scalars().all())
    else:
        users = list_students_by_college(db, current_user.college_id)

    return [UserResponse.from_user(u) for u in users]


@router.get(
    "/{student_id}",
    response_model=UserResponse,
    summary="Get student by ID with institution isolation",
)
def get_student_by_id(
    student_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> UserResponse:
    """
    Return a student's profile by ID.
    Enforces authorization rules:
    - A student may ONLY access their own profile.
    - Teachers and Admins may ONLY access students from their SAME college.
    - Super Admins may access any student.
    - Cross-college access is blocked with 403 Forbidden.
    """
    target_user = get_student_by_user_id(db, student_id)
    if target_user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found.",
        )

    # Enforce IDOR and institution boundary
    verify_student_access(
        current_user=current_user,
        target_student_user_id=target_user.id,
        target_student_college_id=target_user.college_id,
    )

    return UserResponse.from_user(target_user)
