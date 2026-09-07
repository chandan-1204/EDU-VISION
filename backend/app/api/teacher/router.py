"""
app/api/teacher/router.py
---------------------------

Phase 37 — Teacher Intelligence Dashboard Router.

Endpoints for institution-scoped cohort intelligence, student lists,
and individual student intelligence drill-down.
"""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.auth.dependencies import require_teacher
from app.api.teacher.service import (
    get_teacher_dashboard_summary,
    get_teacher_student_detail,
    list_teacher_students,
)
from app.database.database import get_db
from app.database.models.user import User
from app.database.schemas.teacher_dashboard import (
    TeacherDashboardSummaryResponse,
    TeacherStudentDetailResponse,
    TeacherStudentListResponse,
)

router = APIRouter(
    prefix="/teacher",
    tags=["Teacher Intelligence"],
)


@router.get(
    "/dashboard/summary",
    response_model=TeacherDashboardSummaryResponse,
    summary="Get institution-scoped teacher dashboard summary",
)
def get_dashboard_summary(
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> TeacherDashboardSummaryResponse:
    """
    Return institution-scoped academic intelligence overview:
    - Learner classification distribution
    - Diagnosed learning gap counts
    - Performance trend breakdown
    - Students needing attention (with supportive evidence-based reasons)
    - High-performing students (for advanced enrichment)
    """
    return get_teacher_dashboard_summary(db, current_user)


@router.get(
    "/students",
    response_model=TeacherStudentListResponse,
    summary="List and filter students in the teacher's institution",
)
def get_institution_students(
    branch: Optional[str] = Query(None, description="Filter by branch (e.g. CSE)"),
    semester: Optional[int] = Query(None, ge=1, le=8, description="Filter by semester (1-8)"),
    section: Optional[str] = Query(None, description="Filter by section (e.g. A, B)"),
    classification: Optional[str] = Query(None, description="Filter by learner classification"),
    min_score: Optional[float] = Query(None, ge=0.0, le=100.0, description="Minimum overall score"),
    max_score: Optional[float] = Query(None, ge=0.0, le=100.0, description="Maximum overall score"),
    has_gaps: Optional[bool] = Query(None, description="Filter by presence of learning gaps"),
    search: Optional[str] = Query(None, description="Search by student name or USN"),
    limit: int = Query(100, ge=1, le=500, description="Page limit"),
    offset: int = Query(0, ge=0, description="Page offset"),
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> TeacherStudentListResponse:
    """
    Query students within the teacher's institution with optional academic filters
    and institution-scoped text search.
    """
    return list_teacher_students(
        db,
        current_user,
        branch=branch,
        semester=semester,
        section=section,
        classification=classification,
        min_score=min_score,
        max_score=max_score,
        has_gaps=has_gaps,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/students/{student_id}",
    response_model=TeacherStudentDetailResponse,
    summary="Get 360° academic intelligence for an individual student",
)
def get_student_intelligence(
    student_id: uuid.UUID,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> TeacherStudentDetailResponse:
    """
    Retrieve comprehensive academic intelligence for an individual student:
    - Academic profile
    - Phase 33 Performance Profile
    - Phase 34 Learner Profile & Classification
    - Phase 35 Diagnosed Learning Gaps & Evidence
    - Phase 36 Personalized Recommendations & Roadmap
    - Longitudinal progress metrics

    Enforces strict institution boundaries: cross-college access returns 403 Forbidden.
    """
    return get_teacher_student_detail(db, current_user, student_id)
