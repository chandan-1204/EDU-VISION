from typing import Optional
import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.admin.service import (
    get_academic_overview,
    get_admin_institution_by_id,
    get_admin_institutions,
    get_admin_students,
    get_admin_teachers,
    get_admin_user_detail,
    get_admin_users,
    get_all_users,
    get_user_by_uuid,
    provision_admin_user,
    provision_student_user,
    provision_teacher_user,
    update_admin_institution,
    update_student_status,
    update_teacher_status,
    update_user_status,
)
from app.api.admin.academic_router import academic_router
from app.api.admin.analytics_service import (
    get_academic_activity,
    get_analytics_overview,
    get_intervention_analytics,
    get_learning_needs_analytics,
    get_performance_analytics,
)
from app.api.auth.dependencies import require_admin, require_super_admin
from app.core.roles import UserRole
from app.database.database import get_db
from app.database.models.user import User
from app.database.schemas.admin_management import (
    AcademicOverviewResponse,
    AdminInstitutionItem,
    AdminStudentItem,
    AdminTeacherItem,
    AdminUserDetailResponse,
    AdminUserItem,
    UpdateInstitutionRequest,
    UpdateLifecycleStatusRequest,
)
from app.database.schemas.provisioning import (
    AdminProvisionRequest,
    StudentProvisionRequest,
    TeacherProvisionRequest,
    UpdateUserStatusRequest,
)
from app.database.schemas.user import UserResponse
from app.database.schemas.system_analytics import (
    AcademicActivityResponse,
    AnalyticsOverviewResponse,
    InterventionAnalyticsResponse,
    LearningNeedsAnalyticsResponse,
    PerformanceAnalyticsResponse,
)


router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
)

# Phase 50 — Normalized Academic Structure & Assignment Router
router.include_router(academic_router)


# ---------------------------------------------------------------------------
# 1. Institution Management
# ---------------------------------------------------------------------------

@router.get(
    "/institutions",
    response_model=list[AdminInstitutionItem],
    summary="List institutions with counts",
)
def list_institutions_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Return institutions.
    Super Admins can view all institutions globally.
    College Admins can view only their own institution.
    """
    return get_admin_institutions(db=db, current_user=current_user)


@router.get(
    "/institutions/{institution_id}",
    response_model=AdminInstitutionItem,
    summary="Get institution by ID with student/teacher counts",
)
def get_institution_endpoint(
    institution_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Return a single institution's details.
    Enforces that College Admins can only access their own institution.
    """
    return get_admin_institution_by_id(
        db=db,
        current_user=current_user,
        institution_id=institution_id,
    )


@router.patch(
    "/institutions/{institution_id}",
    response_model=AdminInstitutionItem,
    summary="Update institution details",
)
def update_institution_endpoint(
    institution_id: uuid.UUID,
    payload: UpdateInstitutionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Update institution details (name, active status).
    Prevent cross-institution modification.
    """
    return update_admin_institution(
        db=db,
        current_user=current_user,
        institution_id=institution_id,
        payload=payload,
    )


# ---------------------------------------------------------------------------
# 2. User Management
# ---------------------------------------------------------------------------

@router.get(
    "/users",
    response_model=list[AdminUserItem],
    summary="List users with academic metadata and filters",
)
def list_users_endpoint(
    role: Optional[str] = Query(None, description="Filter by user role (student, teacher, admin)."),
    status: Optional[str] = Query(None, description="Filter by account lifecycle status."),
    branch: Optional[str] = Query(None, description="Filter by branch or department."),
    semester: Optional[int] = Query(None, description="Filter by semester."),
    section: Optional[str] = Query(None, description="Filter by section."),
    search: Optional[str] = Query(None, description="Search by name, email, USN, or teacher ID."),
    limit: int = Query(default=100, ge=1, le=500, description="Maximum number of users to return."),
    offset: int = Query(default=0, ge=0, description="Offset for pagination."),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Return registered users within the admin's college scope.
    Strictly institution-scoped for College Admins.
    """
    return get_admin_users(
        db=db,
        current_user=current_user,
        role=role,
        status_filter=status,
        branch=branch,
        semester=semester,
        section=section,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/users/{user_id}",
    response_model=AdminUserDetailResponse,
    summary="Get user detailed profile with academic data",
)
def get_user_detail_endpoint(
    user_id: uuid.UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Return single user detail with academic profile and institution.
    Guaranteed zero credential leakage.
    """
    return get_admin_user_detail(
        db=db,
        current_user=current_user,
        user_id=user_id,
    )


# ---------------------------------------------------------------------------
# 3. Student Management
# ---------------------------------------------------------------------------

@router.get(
    "/students",
    response_model=list[AdminStudentItem],
    summary="List students with academic filters",
)
def list_students_endpoint(
    branch: Optional[str] = Query(None, description="Filter by branch."),
    semester: Optional[int] = Query(None, description="Filter by semester."),
    section: Optional[str] = Query(None, description="Filter by section."),
    academic_year: Optional[str] = Query(None, description="Filter by academic year."),
    status: Optional[str] = Query(None, description="Filter by account lifecycle status."),
    search: Optional[str] = Query(None, description="Search by name or USN."),
    limit: int = Query(default=100, ge=1, le=500, description="Maximum number of students to return."),
    offset: int = Query(default=0, ge=0, description="Offset for pagination."),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Return students within the administrator's college.
    """
    return get_admin_students(
        db=db,
        current_user=current_user,
        branch=branch,
        semester=semester,
        section=section,
        academic_year=academic_year,
        status_filter=status,
        search=search,
        limit=limit,
        offset=offset,
    )


@router.patch(
    "/students/{student_id}/status",
    response_model=AdminStudentItem,
    summary="Update student account status",
)
def update_student_status_endpoint(
    student_id: uuid.UUID,
    payload: UpdateLifecycleStatusRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Update student account lifecycle status.
    Prevents cross-institution changes and role alteration.
    """
    return update_student_status(
        db=db,
        current_user=current_user,
        student_id=student_id,
        payload=payload,
    )


# ---------------------------------------------------------------------------
# 4. Teacher Management
# ---------------------------------------------------------------------------

@router.get(
    "/teachers",
    response_model=list[AdminTeacherItem],
    summary="List teachers with departmental filters",
)
def list_teachers_endpoint(
    status: Optional[str] = Query(None, description="Filter by account lifecycle status."),
    search: Optional[str] = Query(None, description="Search by name, email, or teacher ID."),
    branch: Optional[str] = Query(None, description="Filter by department/branch."),
    limit: int = Query(default=100, ge=1, le=500, description="Maximum number of teachers to return."),
    offset: int = Query(default=0, ge=0, description="Offset for pagination."),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Return teachers within the administrator's college.
    """
    return get_admin_teachers(
        db=db,
        current_user=current_user,
        status_filter=status,
        search=search,
        branch=branch,
        limit=limit,
        offset=offset,
    )


@router.patch(
    "/teachers/{teacher_id}/status",
    response_model=AdminTeacherItem,
    summary="Update teacher account status",
)
def update_teacher_status_endpoint(
    teacher_id: uuid.UUID,
    payload: UpdateLifecycleStatusRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Update teacher account lifecycle status.
    College Admins cannot modify Super Admins or peer College Admins.
    """
    return update_teacher_status(
        db=db,
        current_user=current_user,
        teacher_id=teacher_id,
        payload=payload,
    )


# ---------------------------------------------------------------------------
# 5. Academic Overview
# ---------------------------------------------------------------------------

@router.get(
    "/academic-overview",
    response_model=AcademicOverviewResponse,
    summary="Get dynamically derived institution academic structure",
)
def get_academic_overview_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Return branches, semesters, sections, academic years, and student/teacher counts.
    Strictly institution-scoped.
    """
    return get_academic_overview(
        db=db,
        current_user=current_user,
    )


@router.post(
    "/provision/student",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Provision student account",
)
def provision_student(
    payload: StudentProvisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Provision a student account with INVITED status within the administrator's college.
    """
    user = provision_student_user(
        db=db,
        current_user=current_user,
        payload=payload,
    )
    return UserResponse.from_user(user)


@router.post(
    "/provision/teacher",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Provision teacher account",
)
def provision_teacher(
    payload: TeacherProvisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Provision a teacher account with INVITED status within the administrator's college.
    """
    user = provision_teacher_user(
        db=db,
        current_user=current_user,
        payload=payload,
    )
    return UserResponse.from_user(user)


@router.post(
    "/provision/admin",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Provision college admin (Super Admin only)",
)
def provision_admin(
    payload: AdminProvisionRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_super_admin),
):
    """
    Provision an administrator for a college. Restricted to Super Admin.
    """
    user = provision_admin_user(
        db=db,
        current_user=current_user,
        payload=payload,
    )
    return UserResponse.from_user(user)


@router.patch(
    "/users/{user_id}/status",
    response_model=UserResponse,
    summary="Update user lifecycle status",
)
def update_status(
    user_id: uuid.UUID,
    payload: UpdateUserStatusRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    """
    Update a user's account lifecycle status (ACTIVE, SUSPENDED, DEACTIVATED, etc.).
    """
    user = update_user_status(
        db=db,
        current_user=current_user,
        user_id=user_id,
        payload=payload,
    )
    return UserResponse.from_user(user)


# ---------------------------------------------------------------------------
# 6. System-Wide Analytics (Phase 43)
# ---------------------------------------------------------------------------

@router.get(
    "/analytics/overview",
    response_model=AnalyticsOverviewResponse,
    summary="Institution-scoped academic analytics overview",
)
def get_analytics_overview_endpoint(
    branch: Optional[str] = Query(None, description="Filter by academic branch."),
    semester: Optional[int] = Query(None, description="Filter by semester."),
    section: Optional[str] = Query(None, description="Filter by section."),
    academic_year: Optional[str] = Query(None, description="Filter by academic year."),
    from_date: Optional[str] = Query(None, description="ISO-8601 start date."),
    to_date: Optional[str] = Query(None, description="ISO-8601 end date."),
    college_id: Optional[uuid.UUID] = Query(None, description="Target institution ID (Super Admin only)."),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> AnalyticsOverviewResponse:
    """
    Retrieve comprehensive academic intelligence summary for the institution.
    Strictly institution scoped.
    """
    return get_analytics_overview(
        db=db,
        current_user=current_user,
        branch=branch,
        semester=semester,
        section=section,
        academic_year=academic_year,
        from_date=from_date,
        to_date=to_date,
        college_id_override=college_id,
    )


@router.get(
    "/analytics/performance",
    response_model=PerformanceAnalyticsResponse,
    summary="Institution-scoped performance distributions and topic mastery",
)
def get_performance_analytics_endpoint(
    branch: Optional[str] = Query(None, description="Filter by academic branch."),
    semester: Optional[int] = Query(None, description="Filter by semester."),
    section: Optional[str] = Query(None, description="Filter by section."),
    academic_year: Optional[str] = Query(None, description="Filter by academic year."),
    from_date: Optional[str] = Query(None, description="ISO-8601 start date."),
    to_date: Optional[str] = Query(None, description="ISO-8601 end date."),
    college_id: Optional[uuid.UUID] = Query(None, description="Target institution ID (Super Admin only)."),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> PerformanceAnalyticsResponse:
    """
    Retrieve performance score bands, recent vs overall trajectory, and department breakdowns.
    """
    return get_performance_analytics(
        db=db,
        current_user=current_user,
        branch=branch,
        semester=semester,
        section=section,
        academic_year=academic_year,
        from_date=from_date,
        to_date=to_date,
        college_id_override=college_id,
    )


@router.get(
    "/analytics/learning-needs",
    response_model=LearningNeedsAnalyticsResponse,
    summary="Institution-scoped learning gap frequencies and severity",
)
def get_learning_needs_analytics_endpoint(
    branch: Optional[str] = Query(None, description="Filter by academic branch."),
    semester: Optional[int] = Query(None, description="Filter by semester."),
    section: Optional[str] = Query(None, description="Filter by section."),
    academic_year: Optional[str] = Query(None, description="Filter by academic year."),
    from_date: Optional[str] = Query(None, description="ISO-8601 start date."),
    to_date: Optional[str] = Query(None, description="ISO-8601 end date."),
    college_id: Optional[uuid.UUID] = Query(None, description="Target institution ID (Super Admin only)."),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> LearningNeedsAnalyticsResponse:
    """
    Retrieve learning needs categorized across Concept, Answer Writing, Scheme, Application, Revision, and Consistency.
    """
    return get_learning_needs_analytics(
        db=db,
        current_user=current_user,
        branch=branch,
        semester=semester,
        section=section,
        academic_year=academic_year,
        from_date=from_date,
        to_date=to_date,
        college_id_override=college_id,
    )


@router.get(
    "/analytics/interventions",
    response_model=InterventionAnalyticsResponse,
    summary="Institution-scoped faculty intervention statistics and outcomes",
)
def get_intervention_analytics_endpoint(
    branch: Optional[str] = Query(None, description="Filter by academic branch."),
    semester: Optional[int] = Query(None, description="Filter by semester."),
    section: Optional[str] = Query(None, description="Filter by section."),
    academic_year: Optional[str] = Query(None, description="Filter by academic year."),
    from_date: Optional[str] = Query(None, description="ISO-8601 start date."),
    to_date: Optional[str] = Query(None, description="ISO-8601 end date."),
    college_id: Optional[uuid.UUID] = Query(None, description="Target institution ID (Super Admin only)."),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> InterventionAnalyticsResponse:
    """
    Retrieve intervention lifecycles and non-causal outcome observations.
    """
    return get_intervention_analytics(
        db=db,
        current_user=current_user,
        branch=branch,
        semester=semester,
        section=section,
        academic_year=academic_year,
        from_date=from_date,
        to_date=to_date,
        college_id_override=college_id,
    )


@router.get(
    "/analytics/activity",
    response_model=AcademicActivityResponse,
    summary="Institution-scoped academic activity volume",
)
def get_academic_activity_endpoint(
    from_date: Optional[str] = Query(None, description="ISO-8601 start date."),
    to_date: Optional[str] = Query(None, description="ISO-8601 end date."),
    college_id: Optional[uuid.UUID] = Query(None, description="Target institution ID (Super Admin only)."),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
) -> AcademicActivityResponse:
    """
    Retrieve aggregate operational volume of evaluations, interventions, recommendations, and notifications.
    """
    return get_academic_activity(
        db=db,
        current_user=current_user,
        from_date=from_date,
        to_date=to_date,
        college_id_override=college_id,
    )