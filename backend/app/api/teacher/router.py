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

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.academic.assignment_service import (
    get_teacher_assigned_offerings_details,
)
from app.api.auth.dependencies import require_teacher
from app.api.teacher.intervention_service import (
    get_cohort_interventions,
    get_student_interventions_dossier,
)
from app.api.teacher.report_service import (
    export_cohort_academic_report,
    export_cohort_academic_report_pdf,
    export_student_academic_report,
    export_student_academic_report_pdf,
    generate_cohort_academic_report,
    generate_student_academic_report,
)
from app.api.teacher.service import (
    get_teacher_dashboard_summary,
    get_teacher_student_detail,
    list_teacher_students,
)
from app.api.teacher.tracking_service import (
    calculate_student_intervention_outcomes,
    create_faculty_intervention,
    get_faculty_tracking_kpis,
    get_institution_intervention_history,
    get_student_intervention_history,
    update_faculty_intervention,
)
from app.database.database import get_db
from app.database.models.user import User
from app.database.schemas.academic_report import (
    CohortAcademicReportResponse,
    StudentAcademicReportResponse,
)
from app.database.schemas.faculty_intervention import (
    CohortInterventionsResponse,
    CreateInterventionRequest,
    FacultyTrackingKpisResponse,
    InstitutionInterventionHistoryResponse,
    StudentInterventionHistoryResponse,
    StudentInterventionOutcomesResponse,
    StudentInterventionsResponse,
    TrackedInterventionItem,
    UpdateInterventionRequest,
)
from app.database.schemas.academic_structure import (
    TeacherAssignedOfferingsResponse,
)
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
    "/assignments",
    response_model=TeacherAssignedOfferingsResponse,
    summary="Get active teaching assignments for the authenticated teacher",
)
def get_teacher_assignments_endpoint(
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> TeacherAssignedOfferingsResponse:
    """
    Retrieve active class offerings, subjects, sections, semesters, and years assigned
    to the authenticated teacher with enrolled student counts.
    """
    return get_teacher_assigned_offerings_details(db, current_user)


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
    offering_id: Optional[uuid.UUID] = Query(None, description="Filter by specific class offering"),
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
    For TEACHER role, automatically constrained to assigned class offerings.
    """
    return list_teacher_students(
        db,
        current_user,
        branch=branch,
        semester=semester,
        section=section,
        offering_id=offering_id,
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


# ---------------------------------------------------------------------------
# Phase 38: Academic Interventions & Faculty Action Center Endpoints
# ---------------------------------------------------------------------------

@router.get(
    "/students/{student_id}/interventions",
    response_model=StudentInterventionsResponse,
    summary="Get institution-scoped faculty interventions for an individual student",
)
def get_student_interventions(
    student_id: uuid.UUID,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> StudentInterventionsResponse:
    """
    Retrieve prioritized faculty intervention directives for an individual student:
    - Evidence-grounded intervention types (CONCEPT_SUPPORT, ANSWER_WRITING_SUPPORT, etc.)
    - Urgency severity and priority ranking
    - Recommended faculty actions and pedagogical strategies
    - Associated learning gaps and student recommendations
    - Measurable target learning outcomes

    Enforces strict institution boundaries: cross-college access returns 403 Forbidden.
    """
    return get_student_interventions_dossier(db, current_user, student_id)


@router.get(
    "/interventions",
    response_model=CohortInterventionsResponse,
    summary="Get prioritized cohort interventions for faculty action center",
)
def get_interventions_action_center(
    branch: Optional[str] = Query(None, description="Filter by engineering branch"),
    semester: Optional[int] = Query(None, description="Filter by semester (1-8)"),
    section: Optional[str] = Query(None, description="Filter by class section"),
    intervention_type: Optional[str] = Query(None, description="Filter by intervention type"),
    severity: Optional[str] = Query(None, description="Filter by severity (CRITICAL, HIGH, MODERATE, LOW)"),
    priority: Optional[int] = Query(None, description="Filter by priority rank (1, 2, 3)"),
    learner_classification: Optional[str] = Query(None, description="Filter by learner classification"),
    search: Optional[str] = Query(None, description="Search by student name or USN"),
    limit: int = Query(100, ge=1, le=200, description="Page size"),
    offset: int = Query(0, ge=0, description="Offset"),
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> CohortInterventionsResponse:
    """
    Retrieve institution-scoped, prioritized cohort intervention directives for faculty.
    Includes cohort-level intervention summary (immediate attention, monitoring, enrichment).
    All search and academic filters are strictly institution-bound.
    """
    return get_cohort_interventions(
        db=db,
        current_user=current_user,
        branch=branch,
        semester=semester,
        section=section,
        intervention_type=intervention_type,
        severity=severity,
        priority=priority,
        learner_classification=learner_classification,
        search=search,
        limit=limit,
        offset=offset,
    )


# ---------------------------------------------------------------------------
# Phase 39: Faculty Intervention Tracking & Student Progress Loop Endpoints
# ---------------------------------------------------------------------------

@router.get(
    "/students/{student_id}/interventions/history",
    response_model=StudentInterventionHistoryResponse,
    summary="Get persistent intervention history for an individual student",
)
def get_student_interventions_history_endpoint(
    student_id: uuid.UUID,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> StudentInterventionHistoryResponse:
    """
    Retrieve persistent history of all interventions recorded for this student.
    Enforces strict institution boundaries: cross-college access returns 403 Forbidden.
    """
    return get_student_intervention_history(db, current_user, student_id)


@router.post(
    "/students/{student_id}/interventions",
    response_model=TrackedInterventionItem,
    status_code=status.HTTP_201_CREATED,
    summary="Create or record a faculty intervention for a student",
)
def create_student_intervention_endpoint(
    student_id: uuid.UUID,
    body: CreateInterventionRequest,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> TrackedInterventionItem:
    """
    Record an academic intervention for a student based on recommendation or faculty action.
    Prevents duplicate active interventions for the same student, type, and topic.
    Enforces strict institution boundaries: cross-college access returns 403 Forbidden.
    """
    return create_faculty_intervention(db, current_user, student_id, body)


@router.patch(
    "/interventions/{intervention_id}",
    response_model=TrackedInterventionItem,
    summary="Update lifecycle status or faculty notes on an intervention",
)
def update_intervention_endpoint(
    intervention_id: uuid.UUID,
    body: UpdateInterventionRequest,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> TrackedInterventionItem:
    """
    Transition intervention status (RECOMMENDED -> ACKNOWLEDGED -> IN_PROGRESS -> COMPLETED/DISMISSED)
    and/or record faculty academic notes.
    Rejects invalid state transitions with 400 Bad Request.
    Enforces strict institution boundaries: cross-college access returns 403 Forbidden.
    """
    return update_faculty_intervention(db, current_user, intervention_id, body)


@router.get(
    "/interventions/history",
    response_model=InstitutionInterventionHistoryResponse,
    summary="Get filterable institution-scoped intervention history",
)
def get_institution_interventions_history_endpoint(
    status_filter: Optional[str] = Query(None, alias="status", description="Filter by status"),
    intervention_type: Optional[str] = Query(None, description="Filter by intervention type"),
    severity: Optional[str] = Query(None, description="Filter by severity"),
    branch: Optional[str] = Query(None, description="Filter by branch"),
    semester: Optional[int] = Query(None, description="Filter by semester"),
    start_date: Optional[str] = Query(None, description="Start date (ISO)"),
    end_date: Optional[str] = Query(None, description="End date (ISO)"),
    search: Optional[str] = Query(None, description="Search student name, USN, topic"),
    limit: int = Query(100, ge=1, le=500, description="Page limit"),
    offset: int = Query(0, ge=0, description="Page offset"),
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> InstitutionInterventionHistoryResponse:
    """
    Retrieve filterable history of faculty interventions recorded across the teacher's institution.
    """
    return get_institution_intervention_history(
        db=db,
        current_user=current_user,
        status=status_filter,
        intervention_type=intervention_type,
        severity=severity,
        branch=branch,
        semester=semester,
        start_date=start_date,
        end_date=end_date,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/students/{student_id}/intervention-outcomes",
    response_model=StudentInterventionOutcomesResponse,
    summary="Evaluate academic progress and performance shifts following completed interventions",
)
def get_student_intervention_outcomes_endpoint(
    student_id: uuid.UUID,
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> StudentInterventionOutcomesResponse:
    """
    Compare empirical evaluation performance before vs after completed interventions.
    Computes before/after scores, delta, trajectory change, and topic proficiency shifts.
    Uses non-causal language and safely handles insufficient data without artificial zeros.
    Enforces strict institution boundaries: cross-college access returns 403 Forbidden.
    """
    return calculate_student_intervention_outcomes(db, current_user, student_id)


@router.get(
    "/interventions/tracking-kpis",
    response_model=FacultyTrackingKpisResponse,
    summary="Get cohort-wide intervention tracking KPIs",
)
def get_tracking_kpis_endpoint(
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> FacultyTrackingKpisResponse:
    """
    Retrieve cohort KPIs on active, completed, improved, and follow-up intervention counts.
    """
    return get_faculty_tracking_kpis(db, current_user)


# ---------------------------------------------------------------------------
# Phase 40: Academic Reporting & Intelligence Export
# ---------------------------------------------------------------------------

@router.get(
    "/students/{student_id}/academic-report",
    response_model=StudentAcademicReportResponse,
    summary="Generate comprehensive 360° student academic report",
)
def get_student_academic_report_endpoint(
    student_id: uuid.UUID,
    from_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    to_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> StudentAcademicReportResponse:
    """
    Generate an institution-scoped 360° student academic report combining
    Phases 33–39 (performance, classification, gaps, recommendations, interventions, outcomes).
    """
    return generate_student_academic_report(
        db=db,
        current_user=current_user,
        student_id=student_id,
        from_date=from_date,
        to_date=to_date,
    )


@router.get(
    "/reports/cohort",
    response_model=CohortAcademicReportResponse,
    summary="Generate institution-scoped cohort academic report",
)
def get_cohort_academic_report_endpoint(
    branch: Optional[str] = Query(None, description="Filter by branch (e.g. CSE)"),
    semester: Optional[int] = Query(None, ge=1, le=8, description="Filter by semester"),
    section: Optional[str] = Query(None, description="Filter by section (e.g. A)"),
    classification: Optional[str] = Query(None, description="Filter by learner classification"),
    from_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    to_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> CohortAcademicReportResponse:
    """
    Generate an institution-scoped cohort intelligence report aggregating
    Phases 33–39 (distribution, gap prevalence, trends, attention & enrichment cohorts, intervention stats).
    """
    return generate_cohort_academic_report(
        db=db,
        current_user=current_user,
        branch=branch,
        semester=semester,
        section=section,
        classification=classification,
        from_date=from_date,
        to_date=to_date,
    )


@router.get(
    "/students/{student_id}/academic-report/export",
    summary="Export student 360° academic report as downloadable JSON",
)
def export_student_academic_report_endpoint(
    student_id: uuid.UUID,
    from_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    to_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> Response:
    """
    Generate downloadable formatted JSON for student 360° academic report with safe filename.
    """
    report = generate_student_academic_report(
        db=db,
        current_user=current_user,
        student_id=student_id,
        from_date=from_date,
        to_date=to_date,
    )
    return export_student_academic_report(report)


@router.get(
    "/reports/cohort/export",
    summary="Export institution cohort academic report as downloadable JSON",
)
def export_cohort_academic_report_endpoint(
    branch: Optional[str] = Query(None, description="Filter by branch (e.g. CSE)"),
    semester: Optional[int] = Query(None, ge=1, le=8, description="Filter by semester"),
    section: Optional[str] = Query(None, description="Filter by section (e.g. A)"),
    classification: Optional[str] = Query(None, description="Filter by learner classification"),
    from_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    to_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> Response:
    """
    Generate downloadable formatted JSON for institution cohort academic report with safe filename.
    """
    report = generate_cohort_academic_report(
        db=db,
        current_user=current_user,
        branch=branch,
        semester=semester,
        section=section,
        classification=classification,
        from_date=from_date,
        to_date=to_date,
    )
    return export_cohort_academic_report(report)


@router.get(
    "/students/{student_id}/academic-report/pdf",
    summary="Download student 360° academic report as styled PDF",
    response_class=Response,
    responses={
        200: {
            "content": {"application/pdf": {}},
            "description": "Styled PDF binary for individual student 360° academic report",
        }
    },
)
def export_student_academic_report_pdf_endpoint(
    student_id: uuid.UUID,
    from_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    to_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> Response:
    """
    Generate downloadable formatted PDF for student 360° academic report with safe filename.
    Strictly preserves institution isolation, teacher authorization, and non-causal disclosures.
    """
    report = generate_student_academic_report(
        db=db,
        current_user=current_user,
        student_id=student_id,
        from_date=from_date,
        to_date=to_date,
    )
    return export_student_academic_report_pdf(report)


@router.get(
    "/reports/cohort/pdf",
    summary="Download institution cohort academic report as styled PDF",
    response_class=Response,
    responses={
        200: {
            "content": {"application/pdf": {}},
            "description": "Styled PDF binary for institution cohort academic report",
        }
    },
)
def export_cohort_academic_report_pdf_endpoint(
    branch: Optional[str] = Query(None, description="Filter by branch (e.g. CSE)"),
    semester: Optional[int] = Query(None, ge=1, le=8, description="Filter by semester"),
    section: Optional[str] = Query(None, description="Filter by section (e.g. A)"),
    classification: Optional[str] = Query(None, description="Filter by learner classification"),
    from_date: Optional[str] = Query(None, description="Start date filter (YYYY-MM-DD)"),
    to_date: Optional[str] = Query(None, description="End date filter (YYYY-MM-DD)"),
    current_user: User = Depends(require_teacher),
    db: Session = Depends(get_db),
) -> Response:
    """
    Generate downloadable formatted PDF for institution cohort academic report with safe filename.
    Strictly preserves institution isolation, teacher authorization, and non-causal disclosures.
    """
    report = generate_cohort_academic_report(
        db=db,
        current_user=current_user,
        branch=branch,
        semester=semester,
        section=section,
        classification=classification,
        from_date=from_date,
        to_date=to_date,
    )
    return export_cohort_academic_report_pdf(report)




