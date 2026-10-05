"""
app/api/admin/academic_router.py
---------------------------------

Phase 50 — College Administrator Academic Management REST Router.

Exposes REST endpoints for academic domain management:
  /admin/academic/departments
  /admin/academic/years
  /admin/academic/semesters
  /admin/academic/sections
  /admin/academic/subjects
  /admin/academic/offerings
  /admin/academic/enrollments
  /admin/academic/teacher-assignments

Strictly restricted to ADMIN and SUPER_ADMIN roles.
"""

from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.admin.academic_service import (
    create_academic_year,
    create_bulk_student_enrollments,
    create_class_offering,
    create_department,
    create_section,
    create_semester,
    create_student_enrollment,
    create_subject,
    create_teacher_assignment,
    list_academic_years,
    list_class_offerings,
    list_departments,
    list_sections,
    list_semesters,
    list_student_enrollments,
    list_subjects,
    list_teacher_assignments,
    update_academic_year,
    update_class_offering,
    update_department,
    update_section,
    update_semester,
    update_student_enrollment,
    update_subject,
    update_teacher_assignment,
)
from app.api.auth.dependencies import require_admin
from app.database.database import get_db
from app.database.models.user import User
from app.database.schemas.academic_structure import (
    AcademicSectionCreate,
    AcademicSectionResponse,
    AcademicSectionUpdate,
    AcademicSemesterCreate,
    AcademicSemesterResponse,
    AcademicSemesterUpdate,
    AcademicYearCreate,
    AcademicYearResponse,
    AcademicYearUpdate,
    ClassOfferingCreate,
    ClassOfferingDetailResponse,
    ClassOfferingResponse,
    ClassOfferingUpdate,
    DepartmentCreate,
    DepartmentResponse,
    DepartmentUpdate,
    StudentEnrollmentBulkCreate,
    StudentEnrollmentCreate,
    StudentEnrollmentResponse,
    StudentEnrollmentUpdate,
    SubjectCreate,
    SubjectResponse,
    SubjectUpdate,
    TeacherAssignmentCreate,
    TeacherAssignmentResponse,
    TeacherAssignmentUpdate,
)

academic_router = APIRouter(
    prefix="/academic",
    tags=["Academic Structure Administration"],
)


# ---------------------------------------------------------------------------
# 1. Departments
# ---------------------------------------------------------------------------

@academic_router.get(
    "/departments",
    response_model=List[DepartmentResponse],
    summary="List departments in caller's institution",
)
def get_departments_endpoint(
    college_id: Optional[uuid.UUID] = Query(None, description="Institution ID (Super Admin only)"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> List[DepartmentResponse]:
    return list_departments(db, current_user, college_id=college_id)


@academic_router.post(
    "/departments",
    response_model=DepartmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new academic department",
)
def create_department_endpoint(
    body: DepartmentCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> DepartmentResponse:
    return create_department(db, current_user, body)


@academic_router.patch(
    "/departments/{department_id}",
    response_model=DepartmentResponse,
    summary="Update or toggle department status",
)
def update_department_endpoint(
    department_id: uuid.UUID,
    body: DepartmentUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> DepartmentResponse:
    return update_department(db, current_user, department_id, body)


# ---------------------------------------------------------------------------
# 2. Academic Years
# ---------------------------------------------------------------------------

@academic_router.get(
    "/years",
    response_model=List[AcademicYearResponse],
    summary="List academic years in caller's institution",
)
def get_academic_years_endpoint(
    college_id: Optional[uuid.UUID] = Query(None, description="Institution ID (Super Admin only)"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> List[AcademicYearResponse]:
    return list_academic_years(db, current_user, college_id=college_id)


@academic_router.post(
    "/years",
    response_model=AcademicYearResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new academic year",
)
def create_academic_year_endpoint(
    body: AcademicYearCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AcademicYearResponse:
    return create_academic_year(db, current_user, body)


@academic_router.patch(
    "/years/{year_id}",
    response_model=AcademicYearResponse,
    summary="Update or toggle academic year status",
)
def update_academic_year_endpoint(
    year_id: uuid.UUID,
    body: AcademicYearUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AcademicYearResponse:
    return update_academic_year(db, current_user, year_id, body)


# ---------------------------------------------------------------------------
# 3. Semesters
# ---------------------------------------------------------------------------

@academic_router.get(
    "/semesters",
    response_model=List[AcademicSemesterResponse],
    summary="List academic semesters in caller's institution",
)
def get_semesters_endpoint(
    college_id: Optional[uuid.UUID] = Query(None, description="Institution ID (Super Admin only)"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> List[AcademicSemesterResponse]:
    return list_semesters(db, current_user, college_id=college_id)


@academic_router.post(
    "/semesters",
    response_model=AcademicSemesterResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new academic semester",
)
def create_semester_endpoint(
    body: AcademicSemesterCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AcademicSemesterResponse:
    return create_semester(db, current_user, body)


@academic_router.patch(
    "/semesters/{semester_id}",
    response_model=AcademicSemesterResponse,
    summary="Update or toggle semester status",
)
def update_semester_endpoint(
    semester_id: uuid.UUID,
    body: AcademicSemesterUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AcademicSemesterResponse:
    return update_semester(db, current_user, semester_id, body)


# ---------------------------------------------------------------------------
# 4. Sections
# ---------------------------------------------------------------------------

@academic_router.get(
    "/sections",
    response_model=List[AcademicSectionResponse],
    summary="List academic sections with optional department filter",
)
def get_sections_endpoint(
    department_id: Optional[uuid.UUID] = Query(None, description="Filter by department ID"),
    college_id: Optional[uuid.UUID] = Query(None, description="Institution ID (Super Admin only)"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> List[AcademicSectionResponse]:
    return list_sections(db, current_user, department_id=department_id, college_id=college_id)


@academic_router.post(
    "/sections",
    response_model=AcademicSectionResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new academic section",
)
def create_section_endpoint(
    body: AcademicSectionCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AcademicSectionResponse:
    return create_section(db, current_user, body)


@academic_router.patch(
    "/sections/{section_id}",
    response_model=AcademicSectionResponse,
    summary="Update or toggle section status",
)
def update_section_endpoint(
    section_id: uuid.UUID,
    body: AcademicSectionUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> AcademicSectionResponse:
    return update_section(db, current_user, section_id, body)


# ---------------------------------------------------------------------------
# 5. Subjects
# ---------------------------------------------------------------------------

@academic_router.get(
    "/subjects",
    response_model=List[SubjectResponse],
    summary="List subjects with optional department and semester filters",
)
def get_subjects_endpoint(
    department_id: Optional[uuid.UUID] = Query(None, description="Filter by department ID"),
    semester_number: Optional[int] = Query(None, ge=1, le=8, description="Filter by semester number"),
    college_id: Optional[uuid.UUID] = Query(None, description="Institution ID (Super Admin only)"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> List[SubjectResponse]:
    return list_subjects(
        db,
        current_user,
        department_id=department_id,
        semester_number=semester_number,
        college_id=college_id,
    )


@academic_router.post(
    "/subjects",
    response_model=SubjectResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new academic subject",
)
def create_subject_endpoint(
    body: SubjectCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> SubjectResponse:
    return create_subject(db, current_user, body)


@academic_router.patch(
    "/subjects/{subject_id}",
    response_model=SubjectResponse,
    summary="Update or toggle subject status",
)
def update_subject_endpoint(
    subject_id: uuid.UUID,
    body: SubjectUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> SubjectResponse:
    return update_subject(db, current_user, subject_id, body)


# ---------------------------------------------------------------------------
# 6. Class Offerings
# ---------------------------------------------------------------------------

@academic_router.get(
    "/offerings",
    response_model=List[ClassOfferingDetailResponse],
    summary="List class offerings with detailed relations and counts",
)
def get_offerings_endpoint(
    department_id: Optional[uuid.UUID] = Query(None, description="Filter by department ID"),
    academic_year_id: Optional[uuid.UUID] = Query(None, description="Filter by academic year ID"),
    semester_id: Optional[uuid.UUID] = Query(None, description="Filter by semester ID"),
    section_id: Optional[uuid.UUID] = Query(None, description="Filter by section ID"),
    subject_id: Optional[uuid.UUID] = Query(None, description="Filter by subject ID"),
    college_id: Optional[uuid.UUID] = Query(None, description="Institution ID (Super Admin only)"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> List[ClassOfferingDetailResponse]:
    return list_class_offerings(
        db,
        current_user,
        department_id=department_id,
        academic_year_id=academic_year_id,
        semester_id=semester_id,
        section_id=section_id,
        subject_id=subject_id,
        college_id=college_id,
    )


@academic_router.post(
    "/offerings",
    response_model=ClassOfferingResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new class offering",
)
def create_offering_endpoint(
    body: ClassOfferingCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ClassOfferingResponse:
    return create_class_offering(db, current_user, body)


@academic_router.patch(
    "/offerings/{offering_id}",
    response_model=ClassOfferingResponse,
    summary="Toggle active status of a class offering",
)
def update_offering_endpoint(
    offering_id: uuid.UUID,
    body: ClassOfferingUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> ClassOfferingResponse:
    return update_class_offering(db, current_user, offering_id, body)


# ---------------------------------------------------------------------------
# 7. Student Enrollments
# ---------------------------------------------------------------------------

@academic_router.get(
    "/enrollments",
    response_model=List[StudentEnrollmentResponse],
    summary="List student enrollments",
)
def get_enrollments_endpoint(
    offering_id: Optional[uuid.UUID] = Query(None, description="Filter by offering ID"),
    student_id: Optional[uuid.UUID] = Query(None, description="Filter by student ID"),
    college_id: Optional[uuid.UUID] = Query(None, description="Institution ID (Super Admin only)"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> List[StudentEnrollmentResponse]:
    return list_student_enrollments(
        db,
        current_user,
        offering_id=offering_id,
        student_id=student_id,
        college_id=college_id,
    )


@academic_router.post(
    "/enrollments",
    response_model=StudentEnrollmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Enroll a student in a class offering",
)
def create_enrollment_endpoint(
    body: StudentEnrollmentCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> StudentEnrollmentResponse:
    return create_student_enrollment(db, current_user, body)


@academic_router.post(
    "/enrollments/bulk",
    response_model=List[StudentEnrollmentResponse],
    status_code=status.HTTP_201_CREATED,
    summary="Bulk enroll students into a class offering",
)
def create_bulk_enrollments_endpoint(
    body: StudentEnrollmentBulkCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> List[StudentEnrollmentResponse]:
    return create_bulk_student_enrollments(db, current_user, body)


@academic_router.patch(
    "/enrollments/{enrollment_id}",
    response_model=StudentEnrollmentResponse,
    summary="Update enrollment status or toggle active flag",
)
def update_enrollment_endpoint(
    enrollment_id: uuid.UUID,
    body: StudentEnrollmentUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> StudentEnrollmentResponse:
    return update_student_enrollment(db, current_user, enrollment_id, body)


# ---------------------------------------------------------------------------
# 8. Teacher Assignments
# ---------------------------------------------------------------------------

@academic_router.get(
    "/teacher-assignments",
    response_model=List[TeacherAssignmentResponse],
    summary="List teacher class assignments",
)
def get_teacher_assignments_endpoint(
    offering_id: Optional[uuid.UUID] = Query(None, description="Filter by offering ID"),
    teacher_id: Optional[uuid.UUID] = Query(None, description="Filter by teacher user ID"),
    college_id: Optional[uuid.UUID] = Query(None, description="Institution ID (Super Admin only)"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> List[TeacherAssignmentResponse]:
    return list_teacher_assignments(
        db,
        current_user,
        offering_id=offering_id,
        teacher_id=teacher_id,
        college_id=college_id,
    )


@academic_router.post(
    "/teacher-assignments",
    response_model=TeacherAssignmentResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Assign a teacher to a class offering",
)
def create_teacher_assignment_endpoint(
    body: TeacherAssignmentCreate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> TeacherAssignmentResponse:
    return create_teacher_assignment(db, current_user, body)


@academic_router.patch(
    "/teacher-assignments/{assignment_id}",
    response_model=TeacherAssignmentResponse,
    summary="Update teacher role description or toggle active flag",
)
def update_teacher_assignment_endpoint(
    assignment_id: uuid.UUID,
    body: TeacherAssignmentUpdate,
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> TeacherAssignmentResponse:
    return update_teacher_assignment(db, current_user, assignment_id, body)


# ---------------------------------------------------------------------------
# 9. Structure Initialization / Bootstrap
# ---------------------------------------------------------------------------

@academic_router.post(
    "/initialize-defaults",
    summary="Initialize or seed default academic structure for caller's institution",
)
def initialize_academic_defaults_endpoint(
    college_id: Optional[uuid.UUID] = Query(None, description="Target institution (Super Admin only)"),
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    from app.api.admin.academic_service import _resolve_effective_college_id
    from app.database.seed_academic import seed_academic_structure_for_college
    target_college = _resolve_effective_college_id(current_user, college_id)
    summary = seed_academic_structure_for_college(db, target_college)
    return {"status": "success", "message": "Academic structure initialized successfully", "summary": summary}
