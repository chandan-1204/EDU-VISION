"""
app/api/admin/academic_service.py
----------------------------------

Phase 50 — College Administrator Academic Management Service Layer.

Provides CRUD, validation, and lifecycle operations for:
- Departments
- Academic Years
- Semesters
- Sections
- Subjects
- Class Offerings
- Student Enrollments
- Teacher Assignments

Strictly enforces multi-college tenant boundaries, RBAC, and prevents duplicate records.
"""

from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.core.roles import UserRole
from app.database.models.academic_assignment import (
    AcademicSection,
    AcademicSemester,
    AcademicYear,
    ClassOffering,
    Department,
    StudentEnrollment,
    Subject,
    TeacherAssignment,
)
from app.database.models.institution import Institution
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


def _resolve_effective_college_id(
    current_user: User,
    requested_college_id: Optional[uuid.UUID] = None,
) -> uuid.UUID:
    """
    Resolve and validate caller's effective institution ID.
    - Super Admins can operate globally or specify an institution.
    - College Admins can only operate on their affiliated institution.
    - Cross-college operations are strictly rejected with 403 Forbidden.
    """
    if current_user.role == UserRole.SUPER_ADMIN:
        if requested_college_id:
            return requested_college_id
        if current_user.college_id:
            return current_user.college_id
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Super Admin must specify a college_id for academic resource creation.",
        )

    if current_user.college_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin is not affiliated with any college/institution.",
        )

    if requested_college_id and requested_college_id != current_user.college_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: cannot manage academic resources for another institution.",
        )

    return current_user.college_id


# ---------------------------------------------------------------------------
# 1. Departments
# ---------------------------------------------------------------------------

def list_departments(
    db: Session,
    current_user: User,
    college_id: Optional[uuid.UUID] = None,
) -> List[DepartmentResponse]:
    target_college = _resolve_effective_college_id(current_user, college_id)
    stmt = (
        select(Department)
        .where(Department.college_id == target_college)
        .order_by(Department.code.asc())
    )
    rows = db.execute(stmt).scalars().all()
    return [DepartmentResponse.model_validate(r) for r in rows]


def create_department(
    db: Session,
    current_user: User,
    req: DepartmentCreate,
) -> DepartmentResponse:
    college_id = _resolve_effective_college_id(current_user, req.college_id)
    clean_code = req.code.strip().upper()
    clean_name = req.name.strip()

    # Check duplicate
    stmt = select(Department).where(
        Department.college_id == college_id,
        func.upper(Department.code) == clean_code,
    )
    if db.execute(stmt).scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Department with code '{clean_code}' already exists in this institution.",
        )

    dept = Department(
        id=uuid.uuid4(),
        college_id=college_id,
        code=clean_code,
        name=clean_name,
        is_active=True,
    )
    db.add(dept)
    db.commit()
    db.refresh(dept)
    return DepartmentResponse.model_validate(dept)


def update_department(
    db: Session,
    current_user: User,
    department_id: uuid.UUID,
    req: DepartmentUpdate,
) -> DepartmentResponse:
    dept = db.get(Department, department_id)
    if not dept:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found.")
    _resolve_effective_college_id(current_user, dept.college_id)

    if req.name is not None:
        dept.name = req.name.strip()
    if req.is_active is not None:
        dept.is_active = req.is_active

    db.commit()
    db.refresh(dept)
    return DepartmentResponse.model_validate(dept)


# ---------------------------------------------------------------------------
# 2. Academic Years
# ---------------------------------------------------------------------------

def list_academic_years(
    db: Session,
    current_user: User,
    college_id: Optional[uuid.UUID] = None,
) -> List[AcademicYearResponse]:
    target_college = _resolve_effective_college_id(current_user, college_id)
    stmt = (
        select(AcademicYear)
        .where(AcademicYear.college_id == target_college)
        .order_by(AcademicYear.name.desc())
    )
    rows = db.execute(stmt).scalars().all()
    return [AcademicYearResponse.model_validate(r) for r in rows]


def create_academic_year(
    db: Session,
    current_user: User,
    req: AcademicYearCreate,
) -> AcademicYearResponse:
    college_id = _resolve_effective_college_id(current_user, req.college_id)
    clean_name = req.name.strip()

    stmt = select(AcademicYear).where(
        AcademicYear.college_id == college_id,
        AcademicYear.name == clean_name,
    )
    if db.execute(stmt).scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Academic Year '{clean_name}' already exists in this institution.",
        )

    ay = AcademicYear(
        id=uuid.uuid4(),
        college_id=college_id,
        name=clean_name,
        start_date=req.start_date,
        end_date=req.end_date,
        is_active=True,
    )
    db.add(ay)
    db.commit()
    db.refresh(ay)
    return AcademicYearResponse.model_validate(ay)


def update_academic_year(
    db: Session,
    current_user: User,
    year_id: uuid.UUID,
    req: AcademicYearUpdate,
) -> AcademicYearResponse:
    ay = db.get(AcademicYear, year_id)
    if not ay:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Academic year not found.")
    _resolve_effective_college_id(current_user, ay.college_id)

    if req.name is not None:
        ay.name = req.name.strip()
    if req.start_date is not None:
        ay.start_date = req.start_date
    if req.end_date is not None:
        ay.end_date = req.end_date
    if req.is_active is not None:
        ay.is_active = req.is_active

    db.commit()
    db.refresh(ay)
    return AcademicYearResponse.model_validate(ay)


# ---------------------------------------------------------------------------
# 3. Semesters
# ---------------------------------------------------------------------------

def list_semesters(
    db: Session,
    current_user: User,
    college_id: Optional[uuid.UUID] = None,
) -> List[AcademicSemesterResponse]:
    target_college = _resolve_effective_college_id(current_user, college_id)
    stmt = (
        select(AcademicSemester)
        .where(AcademicSemester.college_id == target_college)
        .order_by(AcademicSemester.semester_number.asc())
    )
    rows = db.execute(stmt).scalars().all()
    return [AcademicSemesterResponse.model_validate(r) for r in rows]


def create_semester(
    db: Session,
    current_user: User,
    req: AcademicSemesterCreate,
) -> AcademicSemesterResponse:
    college_id = _resolve_effective_college_id(current_user, req.college_id)

    stmt = select(AcademicSemester).where(
        AcademicSemester.college_id == college_id,
        AcademicSemester.semester_number == req.semester_number,
    )
    if db.execute(stmt).scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Semester number {req.semester_number} already exists in this institution.",
        )

    sem = AcademicSemester(
        id=uuid.uuid4(),
        college_id=college_id,
        semester_number=req.semester_number,
        name=req.name.strip(),
        is_active=True,
    )
    db.add(sem)
    db.commit()
    db.refresh(sem)
    return AcademicSemesterResponse.model_validate(sem)


def update_semester(
    db: Session,
    current_user: User,
    semester_id: uuid.UUID,
    req: AcademicSemesterUpdate,
) -> AcademicSemesterResponse:
    sem = db.get(AcademicSemester, semester_id)
    if not sem:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Semester not found.")
    _resolve_effective_college_id(current_user, sem.college_id)

    if req.name is not None:
        sem.name = req.name.strip()
    if req.is_active is not None:
        sem.is_active = req.is_active

    db.commit()
    db.refresh(sem)
    return AcademicSemesterResponse.model_validate(sem)


# ---------------------------------------------------------------------------
# 4. Sections
# ---------------------------------------------------------------------------

def list_sections(
    db: Session,
    current_user: User,
    department_id: Optional[uuid.UUID] = None,
    college_id: Optional[uuid.UUID] = None,
) -> List[AcademicSectionResponse]:
    target_college = _resolve_effective_college_id(current_user, college_id)
    stmt = (
        select(AcademicSection)
        .where(AcademicSection.college_id == target_college)
        .order_by(AcademicSection.name.asc())
    )
    if department_id:
        stmt = stmt.where(AcademicSection.department_id == department_id)
    rows = db.execute(stmt).scalars().all()
    return [AcademicSectionResponse.model_validate(r) for r in rows]


def create_section(
    db: Session,
    current_user: User,
    req: AcademicSectionCreate,
) -> AcademicSectionResponse:
    college_id = _resolve_effective_college_id(current_user, req.college_id)
    clean_name = req.name.strip().upper()

    # Validate department ownership
    dept = db.get(Department, req.department_id)
    if not dept or dept.college_id != college_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Department not found or belongs to another institution.",
        )

    stmt = select(AcademicSection).where(
        AcademicSection.college_id == college_id,
        AcademicSection.department_id == req.department_id,
        func.upper(AcademicSection.name) == clean_name,
    )
    if db.execute(stmt).scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Section '{clean_name}' already exists in this department.",
        )

    sec = AcademicSection(
        id=uuid.uuid4(),
        college_id=college_id,
        department_id=req.department_id,
        name=clean_name,
        is_active=True,
    )
    db.add(sec)
    db.commit()
    db.refresh(sec)
    return AcademicSectionResponse.model_validate(sec)


def update_section(
    db: Session,
    current_user: User,
    section_id: uuid.UUID,
    req: AcademicSectionUpdate,
) -> AcademicSectionResponse:
    sec = db.get(AcademicSection, section_id)
    if not sec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Section not found.")
    _resolve_effective_college_id(current_user, sec.college_id)

    if req.name is not None:
        sec.name = req.name.strip().upper()
    if req.is_active is not None:
        sec.is_active = req.is_active

    db.commit()
    db.refresh(sec)
    return AcademicSectionResponse.model_validate(sec)


# ---------------------------------------------------------------------------
# 5. Subjects
# ---------------------------------------------------------------------------

def list_subjects(
    db: Session,
    current_user: User,
    department_id: Optional[uuid.UUID] = None,
    semester_number: Optional[int] = None,
    college_id: Optional[uuid.UUID] = None,
) -> List[SubjectResponse]:
    target_college = _resolve_effective_college_id(current_user, college_id)
    stmt = (
        select(Subject)
        .where(Subject.college_id == target_college)
        .order_by(Subject.code.asc())
    )
    if department_id:
        stmt = stmt.where(Subject.department_id == department_id)
    if semester_number:
        stmt = stmt.where(Subject.semester_number == semester_number)

    rows = db.execute(stmt).scalars().all()
    return [SubjectResponse.model_validate(r) for r in rows]


def create_subject(
    db: Session,
    current_user: User,
    req: SubjectCreate,
) -> SubjectResponse:
    college_id = _resolve_effective_college_id(current_user, req.college_id)
    clean_code = req.code.strip().upper()
    clean_name = req.name.strip()

    if req.department_id:
        dept = db.get(Department, req.department_id)
        if not dept or dept.college_id != college_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Department not found or belongs to another institution.",
            )

    stmt = select(Subject).where(
        Subject.college_id == college_id,
        func.upper(Subject.code) == clean_code,
    )
    if db.execute(stmt).scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Subject with code '{clean_code}' already exists in this institution.",
        )

    sub = Subject(
        id=uuid.uuid4(),
        college_id=college_id,
        department_id=req.department_id,
        code=clean_code,
        name=clean_name,
        semester_number=req.semester_number,
        is_active=True,
    )
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return SubjectResponse.model_validate(sub)


def update_subject(
    db: Session,
    current_user: User,
    subject_id: uuid.UUID,
    req: SubjectUpdate,
) -> SubjectResponse:
    sub = db.get(Subject, subject_id)
    if not sub:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Subject not found.")
    _resolve_effective_college_id(current_user, sub.college_id)

    if req.department_id is not None:
        dept = db.get(Department, req.department_id)
        if not dept or dept.college_id != sub.college_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Department not found or belongs to another institution.",
            )
        sub.department_id = req.department_id
    if req.name is not None:
        sub.name = req.name.strip()
    if req.semester_number is not None:
        sub.semester_number = req.semester_number
    if req.is_active is not None:
        sub.is_active = req.is_active

    db.commit()
    db.refresh(sub)
    return SubjectResponse.model_validate(sub)


# ---------------------------------------------------------------------------
# 6. Class Offerings
# ---------------------------------------------------------------------------

def list_class_offerings(
    db: Session,
    current_user: User,
    department_id: Optional[uuid.UUID] = None,
    academic_year_id: Optional[uuid.UUID] = None,
    semester_id: Optional[uuid.UUID] = None,
    section_id: Optional[uuid.UUID] = None,
    subject_id: Optional[uuid.UUID] = None,
    college_id: Optional[uuid.UUID] = None,
) -> List[ClassOfferingDetailResponse]:
    target_college = _resolve_effective_college_id(current_user, college_id)
    stmt = (
        select(ClassOffering)
        .options(
            joinedload(ClassOffering.department),
            joinedload(ClassOffering.academic_year),
            joinedload(ClassOffering.semester),
            joinedload(ClassOffering.section),
            joinedload(ClassOffering.subject),
        )
        .where(ClassOffering.college_id == target_college)
        .order_by(ClassOffering.created_at.desc())
    )
    if department_id:
        stmt = stmt.where(ClassOffering.department_id == department_id)
    if academic_year_id:
        stmt = stmt.where(ClassOffering.academic_year_id == academic_year_id)
    if semester_id:
        stmt = stmt.where(ClassOffering.semester_id == semester_id)
    if section_id:
        stmt = stmt.where(ClassOffering.section_id == section_id)
    if subject_id:
        stmt = stmt.where(ClassOffering.subject_id == subject_id)

    offerings = db.execute(stmt).scalars().all()

    results: List[ClassOfferingDetailResponse] = []
    for off in offerings:
        enrolled_count = db.execute(
            select(func.count(StudentEnrollment.id)).where(
                StudentEnrollment.offering_id == off.id,
                StudentEnrollment.is_active.is_(True),
            )
        ).scalar_one() or 0

        assigned_count = db.execute(
            select(func.count(TeacherAssignment.id)).where(
                TeacherAssignment.offering_id == off.id,
                TeacherAssignment.is_active.is_(True),
            )
        ).scalar_one() or 0

        results.append(
            ClassOfferingDetailResponse(
                id=off.id,
                college_id=off.college_id,
                department_id=off.department_id,
                department_code=off.department.code if off.department else "N/A",
                department_name=off.department.name if off.department else "N/A",
                academic_year_id=off.academic_year_id,
                academic_year_name=off.academic_year.name if off.academic_year else "N/A",
                semester_id=off.semester_id,
                semester_number=off.semester.semester_number if off.semester else 0,
                semester_name=off.semester.name if off.semester else "N/A",
                section_id=off.section_id,
                section_name=off.section.name if off.section else "N/A",
                subject_id=off.subject_id,
                subject_code=off.subject.code if off.subject else "N/A",
                subject_name=off.subject.name if off.subject else "N/A",
                is_active=off.is_active,
                enrolled_students_count=int(enrolled_count),
                assigned_teachers_count=int(assigned_count),
                created_at=off.created_at,
            )
        )
    return results


def create_class_offering(
    db: Session,
    current_user: User,
    req: ClassOfferingCreate,
) -> ClassOfferingResponse:
    college_id = _resolve_effective_college_id(current_user, req.college_id)

    # Validate all referenced entities belong to this college
    dept = db.get(Department, req.department_id)
    if not dept or dept.college_id != college_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid department for this institution.")

    ay = db.get(AcademicYear, req.academic_year_id)
    if not ay or ay.college_id != college_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid academic year for this institution.")

    sem = db.get(AcademicSemester, req.semester_id)
    if not sem or sem.college_id != college_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid semester for this institution.")

    sec = db.get(AcademicSection, req.section_id)
    if not sec or sec.college_id != college_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid section for this institution.")

    sub = db.get(Subject, req.subject_id)
    if not sub or sub.college_id != college_id:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid subject for this institution.")

    # Check duplicate combination
    stmt = select(ClassOffering).where(
        ClassOffering.college_id == college_id,
        ClassOffering.department_id == req.department_id,
        ClassOffering.academic_year_id == req.academic_year_id,
        ClassOffering.semester_id == req.semester_id,
        ClassOffering.section_id == req.section_id,
        ClassOffering.subject_id == req.subject_id,
    )
    if db.execute(stmt).scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A class offering with this exact department, year, semester, section, and subject already exists.",
        )

    off = ClassOffering(
        id=uuid.uuid4(),
        college_id=college_id,
        department_id=req.department_id,
        academic_year_id=req.academic_year_id,
        semester_id=req.semester_id,
        section_id=req.section_id,
        subject_id=req.subject_id,
        is_active=True,
    )
    db.add(off)
    db.commit()
    db.refresh(off)
    return ClassOfferingResponse.model_validate(off)


def update_class_offering(
    db: Session,
    current_user: User,
    offering_id: uuid.UUID,
    req: ClassOfferingUpdate,
) -> ClassOfferingResponse:
    off = db.get(ClassOffering, offering_id)
    if not off:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class offering not found.")
    _resolve_effective_college_id(current_user, off.college_id)

    if req.is_active is not None:
        off.is_active = req.is_active

    db.commit()
    db.refresh(off)
    return ClassOfferingResponse.model_validate(off)


# ---------------------------------------------------------------------------
# 7. Student Enrollments
# ---------------------------------------------------------------------------

def list_student_enrollments(
    db: Session,
    current_user: User,
    offering_id: Optional[uuid.UUID] = None,
    student_id: Optional[uuid.UUID] = None,
    college_id: Optional[uuid.UUID] = None,
) -> List[StudentEnrollmentResponse]:
    target_college = _resolve_effective_college_id(current_user, college_id)
    stmt = (
        select(StudentEnrollment)
        .options(
            joinedload(StudentEnrollment.student).joinedload(User.student_profile),
        )
        .where(StudentEnrollment.college_id == target_college)
        .order_by(StudentEnrollment.enrolled_at.desc())
    )
    if offering_id:
        stmt = stmt.where(StudentEnrollment.offering_id == offering_id)
    if student_id:
        stmt = stmt.where(StudentEnrollment.student_id == student_id)

    rows = db.execute(stmt).scalars().all()
    results = []
    for r in rows:
        sp = getattr(r.student, "student_profile", None) if r.student else None
        results.append(
            StudentEnrollmentResponse(
                id=r.id,
                college_id=r.college_id,
                student_id=r.student_id,
                student_name=r.student.full_name if r.student else None,
                student_usn=sp.usn if sp else None,
                offering_id=r.offering_id,
                enrollment_status=r.enrollment_status,
                is_active=r.is_active,
                enrolled_at=r.enrolled_at,
                created_at=r.created_at,
            )
        )
    return results


def create_student_enrollment(
    db: Session,
    current_user: User,
    req: StudentEnrollmentCreate,
) -> StudentEnrollmentResponse:
    # Validate offering
    off = db.get(ClassOffering, req.offering_id)
    if not off:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class offering not found.")
    college_id = _resolve_effective_college_id(current_user, off.college_id)

    # Validate student
    student = db.get(User, req.student_id)
    if not student or student.role != UserRole.STUDENT or student.college_id != college_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Student not found, does not have STUDENT role, or belongs to another institution.",
        )

    # Check duplicate enrollment
    stmt = select(StudentEnrollment).where(
        StudentEnrollment.student_id == req.student_id,
        StudentEnrollment.offering_id == req.offering_id,
    )
    if db.execute(stmt).scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Student is already enrolled in this class offering.",
        )

    enr = StudentEnrollment(
        id=uuid.uuid4(),
        college_id=college_id,
        student_id=req.student_id,
        offering_id=req.offering_id,
        enrollment_status=req.enrollment_status or "ACTIVE",
        is_active=True,
    )
    db.add(enr)
    db.commit()
    db.refresh(enr)

    sp = getattr(student, "student_profile", None)
    return StudentEnrollmentResponse(
        id=enr.id,
        college_id=enr.college_id,
        student_id=enr.student_id,
        student_name=student.full_name,
        student_usn=sp.usn if sp else None,
        offering_id=enr.offering_id,
        enrollment_status=enr.enrollment_status,
        is_active=enr.is_active,
        enrolled_at=enr.enrolled_at,
        created_at=enr.created_at,
    )


def create_bulk_student_enrollments(
    db: Session,
    current_user: User,
    req: StudentEnrollmentBulkCreate,
) -> List[StudentEnrollmentResponse]:
    off = db.get(ClassOffering, req.offering_id)
    if not off:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class offering not found.")
    college_id = _resolve_effective_college_id(current_user, off.college_id)

    created_list = []
    for sid in req.student_ids:
        student = db.get(User, sid)
        if not student or student.role != UserRole.STUDENT or student.college_id != college_id:
            continue

        stmt = select(StudentEnrollment).where(
            StudentEnrollment.student_id == sid,
            StudentEnrollment.offering_id == req.offering_id,
        )
        if db.execute(stmt).scalar_one_or_none():
            continue

        enr = StudentEnrollment(
            id=uuid.uuid4(),
            college_id=college_id,
            student_id=sid,
            offering_id=req.offering_id,
            enrollment_status="ACTIVE",
            is_active=True,
        )
        db.add(enr)
        created_list.append((enr, student))

    db.commit()

    results = []
    for enr, student in created_list:
        db.refresh(enr)
        sp = getattr(student, "student_profile", None)
        results.append(
            StudentEnrollmentResponse(
                id=enr.id,
                college_id=enr.college_id,
                student_id=enr.student_id,
                student_name=student.full_name,
                student_usn=sp.usn if sp else None,
                offering_id=enr.offering_id,
                enrollment_status=enr.enrollment_status,
                is_active=enr.is_active,
                enrolled_at=enr.enrolled_at,
                created_at=enr.created_at,
            )
        )
    return results


def update_student_enrollment(
    db: Session,
    current_user: User,
    enrollment_id: uuid.UUID,
    req: StudentEnrollmentUpdate,
) -> StudentEnrollmentResponse:
    enr = db.get(StudentEnrollment, enrollment_id)
    if not enr:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Enrollment not found.")
    _resolve_effective_college_id(current_user, enr.college_id)

    if req.enrollment_status is not None:
        enr.enrollment_status = req.enrollment_status
    if req.is_active is not None:
        enr.is_active = req.is_active

    db.commit()
    db.refresh(enr)
    student = db.get(User, enr.student_id)
    sp = getattr(student, "student_profile", None) if student else None

    return StudentEnrollmentResponse(
        id=enr.id,
        college_id=enr.college_id,
        student_id=enr.student_id,
        student_name=student.full_name if student else None,
        student_usn=sp.usn if sp else None,
        offering_id=enr.offering_id,
        enrollment_status=enr.enrollment_status,
        is_active=enr.is_active,
        enrolled_at=enr.enrolled_at,
        created_at=enr.created_at,
    )


# ---------------------------------------------------------------------------
# 8. Teacher Assignments
# ---------------------------------------------------------------------------

def list_teacher_assignments(
    db: Session,
    current_user: User,
    offering_id: Optional[uuid.UUID] = None,
    teacher_id: Optional[uuid.UUID] = None,
    college_id: Optional[uuid.UUID] = None,
) -> List[TeacherAssignmentResponse]:
    target_college = _resolve_effective_college_id(current_user, college_id)
    stmt = (
        select(TeacherAssignment)
        .options(joinedload(TeacherAssignment.teacher))
        .where(TeacherAssignment.college_id == target_college)
        .order_by(TeacherAssignment.assigned_at.desc())
    )
    if offering_id:
        stmt = stmt.where(TeacherAssignment.offering_id == offering_id)
    if teacher_id:
        stmt = stmt.where(TeacherAssignment.teacher_id == teacher_id)

    rows = db.execute(stmt).scalars().all()
    results = []
    for r in rows:
        results.append(
            TeacherAssignmentResponse(
                id=r.id,
                college_id=r.college_id,
                teacher_id=r.teacher_id,
                teacher_name=r.teacher.full_name if r.teacher else None,
                teacher_email=r.teacher.email if r.teacher else None,
                offering_id=r.offering_id,
                role_description=r.role_description,
                is_active=r.is_active,
                assigned_at=r.assigned_at,
                created_at=r.created_at,
            )
        )
    return results


def create_teacher_assignment(
    db: Session,
    current_user: User,
    req: TeacherAssignmentCreate,
) -> TeacherAssignmentResponse:
    # Validate offering
    off = db.get(ClassOffering, req.offering_id)
    if not off:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Class offering not found.")
    college_id = _resolve_effective_college_id(current_user, off.college_id)

    # Validate teacher
    teacher = db.get(User, req.teacher_id)
    if not teacher or teacher.role != UserRole.TEACHER or teacher.college_id != college_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Teacher not found, does not have TEACHER role, or belongs to another institution.",
        )

    # Check duplicate assignment
    stmt = select(TeacherAssignment).where(
        TeacherAssignment.teacher_id == req.teacher_id,
        TeacherAssignment.offering_id == req.offering_id,
    )
    if db.execute(stmt).scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Teacher is already assigned to this class offering.",
        )

    asgn = TeacherAssignment(
        id=uuid.uuid4(),
        college_id=college_id,
        teacher_id=req.teacher_id,
        offering_id=req.offering_id,
        role_description=req.role_description or "Primary Faculty",
        is_active=True,
    )
    db.add(asgn)
    db.commit()
    db.refresh(asgn)

    return TeacherAssignmentResponse(
        id=asgn.id,
        college_id=asgn.college_id,
        teacher_id=asgn.teacher_id,
        teacher_name=teacher.full_name,
        teacher_email=teacher.email,
        offering_id=asgn.offering_id,
        role_description=asgn.role_description,
        is_active=asgn.is_active,
        assigned_at=asgn.assigned_at,
        created_at=asgn.created_at,
    )


def update_teacher_assignment(
    db: Session,
    current_user: User,
    assignment_id: uuid.UUID,
    req: TeacherAssignmentUpdate,
) -> TeacherAssignmentResponse:
    asgn = db.get(TeacherAssignment, assignment_id)
    if not asgn:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Teacher assignment not found.")
    _resolve_effective_college_id(current_user, asgn.college_id)

    if req.role_description is not None:
        asgn.role_description = req.role_description
    if req.is_active is not None:
        asgn.is_active = req.is_active

    db.commit()
    db.refresh(asgn)
    teacher = db.get(User, asgn.teacher_id)

    return TeacherAssignmentResponse(
        id=asgn.id,
        college_id=asgn.college_id,
        teacher_id=asgn.teacher_id,
        teacher_name=teacher.full_name if teacher else None,
        teacher_email=teacher.email if teacher else None,
        offering_id=asgn.offering_id,
        role_description=asgn.role_description,
        is_active=asgn.is_active,
        assigned_at=asgn.assigned_at,
        created_at=asgn.created_at,
    )
