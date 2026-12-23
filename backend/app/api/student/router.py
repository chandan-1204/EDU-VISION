"""
app/api/student/router.py
-------------------------

Student API endpoints with strict college isolation and IDOR protection.

Phase 33: Added GET /students/me/performance-profile and
          GET /students/{student_id}/performance-profile.
"""

from __future__ import annotations

import uuid
from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from datetime import datetime
from pydantic import BaseModel

from app.api.academic.assignment_service import (
    get_teacher_assigned_student_ids,
    verify_teacher_student_access,
)
from app.api.auth.dependencies import (
    get_current_active_user,
    require_teacher,
    verify_student_access,
)
from app.api.student.services import (
    get_student_by_user_id,
    list_students_by_college,
)
from app.api.students.classification_service import classify_learner
from app.api.students.gap_service import detect_learning_gaps
from app.api.students.performance_service import build_performance_profile
from app.api.students.recommendation_service import (
    generate_recommendations,
    get_recommendation_by_id,
)
from app.core.roles import UserRole
from app.database.database import get_db
from app.database.models.user import User
from app.database.repositories.evaluation_attempt_repository import get_attempts_for_student
from app.database.schemas.learner_profile import LearnerProfileResponse
from app.database.schemas.learning_gaps import StudentLearningGapsResponse
from app.database.schemas.performance_profile import StudentPerformanceProfile
from app.database.schemas.recommendations import (
    RecommendationItem,
    StudentRecommendationsResponse,
)
from app.database.schemas.user import UserResponse


class StudentActivityItem(BaseModel):
    """Represents a recent learning or assessment activity for the student."""
    id: str
    title: str
    activity_type: str
    score_percentage: float | None = None
    submitted_at: datetime
    status: str = "completed"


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
    "/me/performance-profile",
    response_model=StudentPerformanceProfile,
    summary="Get my Performance Intelligence Profile",
)
def get_my_performance_profile(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> StudentPerformanceProfile:
    """
    Return the authenticated student's Performance Intelligence Profile.

    Aggregates all persisted evaluation attempts for this student into
    explainable metrics: overall score, recent score, improvement trend,
    topic breakdowns, and scheme alignment.

    All metrics are null-safe - null = no data, not zero.
    Requires role = STUDENT.
    """
    if current_user.role != UserRole.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Performance profile endpoint is only available to students.",
        )

    # Load student with institution and profile relationship eagerly
    student = get_student_by_user_id(db, current_user.id)
    if student is None:
        student = current_user

    return build_performance_profile(db=db, student_user=student)


@router.get(
    "/me/learner-profile",
    response_model=LearnerProfileResponse,
    summary="Get my explainable Learner Profile",
)
def get_my_learner_profile(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> LearnerProfileResponse:
    """
    Return the authenticated student's explainable Learner Profile.

    Classifies current demonstrated academic performance state:
    - NEEDS_IMPROVEMENT
    - DEVELOPING
    - GOOD
    - HIGH_PERFORMING
    - INSUFFICIENT_DATA

    Includes confidence level, data sufficiency, strengths, areas needing
    attention, and objective human-readable explanation sentences.
    Requires role = STUDENT.
    """
    if current_user.role != UserRole.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Learner profile endpoint is only available to students.",
        )

    student = get_student_by_user_id(db, current_user.id)
    if student is None:
        student = current_user

    perf_profile = build_performance_profile(db=db, student_user=student)
    return classify_learner(perf_profile)


@router.get(
    "/me/learning-gaps",
    response_model=StudentLearningGapsResponse,
    summary="Get my prioritized Learning Gaps",
)
def get_my_learning_gaps(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> StudentLearningGapsResponse:
    """
    Return the authenticated student's diagnosed learning gaps.

    Identifies WHAT needs improvement and WHY:
    - Concept Gaps
    - Answer Writing Gaps
    - Scheme Alignment Gaps
    - Application Gaps
    - Revision Gaps
    - Consistency Gaps

    Results are deterministically prioritized by severity, confidence,
    and deficit score. Requires role = STUDENT.
    """
    if current_user.role != UserRole.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Learning gaps endpoint is only available to students.",
        )

    student = get_student_by_user_id(db, current_user.id)
    if student is None:
        student = current_user

    return detect_learning_gaps(db=db, student_user=student)


@router.get(
    "/me/recommendations",
    response_model=StudentRecommendationsResponse,
    summary="Get my personalized learning recommendations",
)
def get_my_recommendations(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> StudentRecommendationsResponse:
    """
    Return deterministic, personalized learning recommendations for the authenticated student.

    Converts diagnosed learning gaps, learner classification, and verified performance data
    into actionable study steps, authorized textbook references, learning aids, and practice questions.
    Enforces role = STUDENT and institutional resource isolation.
    """
    if current_user.role != UserRole.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Recommendations endpoint is only available to students.",
        )

    student = get_student_by_user_id(db, current_user.id)
    if student is None:
        student = current_user

    return generate_recommendations(db=db, student_user=student)


@router.get(
    "/me/recommendations/{recommendation_id}",
    response_model=RecommendationItem,
    summary="Get my specific recommendation detail",
)
def get_my_recommendation_detail(
    recommendation_id: str,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> RecommendationItem:
    """
    Return a specific personalized learning recommendation by ID.
    Guarantees IDOR protection: only returns the recommendation if it belongs
    to the authenticated student.
    """
    if current_user.role != UserRole.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Recommendations endpoint is only available to students.",
        )

    student = get_student_by_user_id(db, current_user.id)
    if student is None:
        student = current_user

    rec = get_recommendation_by_id(db=db, student_user=student, recommendation_id=recommendation_id)
    if rec is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recommendation not found.",
        )
    return rec


@router.get(
    "/me/activities",
    response_model=List[StudentActivityItem],
    summary="Get authenticated student's recent activities",
)
def get_my_recent_activities(
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> List[StudentActivityItem]:
    """
    Return the authenticated student's recent learning and assessment activities.
    Returns an empty list if no activities have occurred yet.
    """
    if current_user.role != UserRole.STUDENT:
        return []

    attempts = get_attempts_for_student(db, current_user.id, limit=10)
    activities: List[StudentActivityItem] = []
    for att in attempts:
        topic_name = getattr(att, "topic", None) or "Curriculum Assessment"
        score = getattr(att, "score_percentage", None)
        activities.append(
            StudentActivityItem(
                id=str(att.id),
                title=f"Completed {topic_name}",
                activity_type="assessment",
                score_percentage=round(score, 1) if score is not None else None,
                submitted_at=att.submitted_at,
                status="completed",
            )
        )
    return activities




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
        from sqlalchemy import select
        stmt = (
            select(User)
            .where(User.role == UserRole.STUDENT)
            .order_by(User.created_at.desc())
        )
        users = list(db.execute(stmt).scalars().all())
    elif current_user.role == UserRole.TEACHER:
        assigned_ids = get_teacher_assigned_student_ids(db, current_user)
        if not assigned_ids:
            users = []
        else:
            from sqlalchemy import select
            from sqlalchemy.orm import joinedload
            stmt = (
                select(User)
                .options(joinedload(User.student_profile), joinedload(User.institution))
                .where(
                    User.role == UserRole.STUDENT,
                    User.college_id == current_user.college_id,
                    User.id.in_(assigned_ids),
                )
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

    # Enforce IDOR, institution boundary, and Phase 50 teacher assignment scope
    verify_teacher_student_access(
        db=db,
        current_user=current_user,
        student_user_id=target_user.id,
        student_college_id=target_user.college_id,
    )

    return UserResponse.from_user(target_user)


@router.get(
    "/{student_id}/performance-profile",
    response_model=StudentPerformanceProfile,
    summary="Get student Performance Intelligence Profile (teacher/admin)",
)
def get_student_performance_profile(
    student_id: uuid.UUID,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> StudentPerformanceProfile:
    """
    Return a student's Performance Intelligence Profile.

    Authorization:
    - Teachers and Admins may only access students in their OWN institution.
    - Super Admins may access any student.
    - Cross-college access returns 403 Forbidden.
    - Students cannot access this endpoint (use /me/performance-profile).
    """
    target_student = get_student_by_user_id(db, student_id)
    if target_student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found.",
        )

    # Enforce institution boundary, IDOR, and Phase 50 teacher assignment scope
    verify_teacher_student_access(
        db=db,
        current_user=current_user,
        student_user_id=target_student.id,
        student_college_id=target_student.college_id,
    )

    return build_performance_profile(db=db, student_user=target_student)


@router.get(
    "/{student_id}/learner-profile",
    response_model=LearnerProfileResponse,
    summary="Get student explainable Learner Profile (teacher/admin)",
)
def get_student_learner_profile(
    student_id: uuid.UUID,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> LearnerProfileResponse:
    """
    Return a student's explainable Learner Profile.

    Authorization:
    - Teachers and Admins may only access students in their OWN institution.
    - Super Admins may access any student.
    - Cross-college access returns 403 Forbidden.
    - Students cannot access this endpoint (use /me/learner-profile).
    """
    target_student = get_student_by_user_id(db, student_id)
    if target_student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found.",
        )

    # Enforce institution boundary, IDOR, and Phase 50 teacher assignment scope
    verify_teacher_student_access(
        db=db,
        current_user=current_user,
        student_user_id=target_student.id,
        student_college_id=target_student.college_id,
    )

    perf_profile = build_performance_profile(db=db, student_user=target_student)
    return classify_learner(perf_profile)


@router.get(
    "/{student_id}/learning-gaps",
    response_model=StudentLearningGapsResponse,
    summary="Get student Learning Gaps (teacher/admin)",
)
def get_student_learning_gaps(
    student_id: uuid.UUID,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> StudentLearningGapsResponse:
    """
    Return a student's diagnosed learning gaps.

    Authorization:
    - Teachers and Admins may only access students in their OWN institution.
    - Super Admins may access any student.
    - Cross-college access returns 403 Forbidden.
    - Students cannot access this endpoint (use /me/learning-gaps).
    """
    target_student = get_student_by_user_id(db, student_id)
    if target_student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found.",
        )

    # Enforce institution boundary, IDOR, and Phase 50 teacher assignment scope
    verify_teacher_student_access(
        db=db,
        current_user=current_user,
        student_user_id=target_student.id,
        student_college_id=target_student.college_id,
    )

    return detect_learning_gaps(db=db, student_user=target_student)


@router.get(
    "/{student_id}/recommendations",
    response_model=StudentRecommendationsResponse,
    summary="Get student recommendations (teacher/admin)",
)
def get_student_recommendations(
    student_id: uuid.UUID,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> StudentRecommendationsResponse:
    """
    Return a student's personalized learning recommendations.

    Authorization:
    - Teachers and Admins may only access students in their OWN institution.
    - Super Admins may access any student.
    - Cross-college access returns 403 Forbidden.
    - Students cannot access this endpoint (use /me/recommendations).
    """
    target_student = get_student_by_user_id(db, student_id)
    if target_student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found.",
        )

    # Enforce institution boundary, IDOR, and Phase 50 teacher assignment scope
    verify_teacher_student_access(
        db=db,
        current_user=current_user,
        student_user_id=target_student.id,
        student_college_id=target_student.college_id,
    )

    return generate_recommendations(db=db, student_user=target_student)



