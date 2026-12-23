"""
app/api/academic/assignment_service.py
---------------------------------------

Phase 50 — Granular Academic Authorization & Assignment Service.

Enforces strict teacher-class-subject assignment scoping:
- Super Admin: global access
- College Admin: institution-scoped access
- Student: self-only access
- Teacher: assignment-scoped access (only students enrolled in class offerings
  assigned to this teacher)
"""

from __future__ import annotations

import uuid
from typing import List, Optional, Set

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
from app.database.models.user import User
from app.database.schemas.academic_structure import (
    TeacherAssignedOfferingItem,
    TeacherAssignedOfferingsResponse,
)


def get_teacher_assigned_offering_ids(
    db: Session,
    teacher_user: User,
) -> Set[uuid.UUID]:
    """
    Return set of active ClassOffering IDs assigned to the teacher.
    Optimized single indexed query scoped to the teacher's college.
    """
    if teacher_user.role == UserRole.SUPER_ADMIN:
        # Super admin has global scope over all active offerings
        stmt = select(ClassOffering.id).where(ClassOffering.is_active.is_(True))
        return set(db.execute(stmt).scalars().all())

    if teacher_user.role == UserRole.ADMIN:
        # Admin has college-wide scope
        stmt = select(ClassOffering.id).where(
            ClassOffering.college_id == teacher_user.college_id,
            ClassOffering.is_active.is_(True),
        )
        return set(db.execute(stmt).scalars().all())

    if teacher_user.college_id is None:
        return set()

    stmt = select(TeacherAssignment.offering_id).where(
        TeacherAssignment.teacher_id == teacher_user.id,
        TeacherAssignment.college_id == teacher_user.college_id,
        TeacherAssignment.is_active.is_(True),
    )
    return set(db.execute(stmt).scalars().all())


def get_teacher_assigned_student_ids(
    db: Session,
    teacher_user: User,
) -> Set[uuid.UUID]:
    """
    Return set of student User IDs enrolled in class offerings assigned to the teacher.
    Single indexed join query — eliminates N+1 queries.
    """
    if teacher_user.role == UserRole.SUPER_ADMIN:
        # Super admin has global visibility
        stmt = select(User.id).where(User.role == UserRole.STUDENT)
        return set(db.execute(stmt).scalars().all())

    if teacher_user.role == UserRole.ADMIN:
        # College admin has institution-wide visibility
        stmt = select(User.id).where(
            User.role == UserRole.STUDENT,
            User.college_id == teacher_user.college_id,
        )
        return set(db.execute(stmt).scalars().all())

    if teacher_user.college_id is None:
        return set()

    stmt = (
        select(StudentEnrollment.student_id)
        .join(ClassOffering, StudentEnrollment.offering_id == ClassOffering.id)
        .join(TeacherAssignment, TeacherAssignment.offering_id == ClassOffering.id)
        .where(
            TeacherAssignment.teacher_id == teacher_user.id,
            TeacherAssignment.college_id == teacher_user.college_id,
            TeacherAssignment.is_active.is_(True),
            StudentEnrollment.is_active.is_(True),
            ClassOffering.is_active.is_(True),
            ClassOffering.college_id == teacher_user.college_id,
        )
    )
    return set(db.execute(stmt).scalars().all())


def verify_teacher_student_access(
    db: Session,
    current_user: User,
    student_user_id: uuid.UUID,
    student_college_id: Optional[uuid.UUID],
) -> None:
    """
    Enforce granular academic access control:
    1. Super Admin: global access
    2. Student: self-only access
    3. Admin: own institution only
    4. Teacher: own institution AND must be assigned to a class offering
       where the student is actively enrolled.
    """
    # 1. Super Admin
    if current_user.role == UserRole.SUPER_ADMIN:
        return

    # 2. Student self-access
    if current_user.id == student_user_id:
        return

    if current_user.role == UserRole.STUDENT:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: students cannot access other students' private records.",
        )

    # Cross-institution check
    if (
        student_college_id is None
        or current_user.college_id is None
        or current_user.college_id != student_college_id
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: resource belongs to another institution.",
        )

    # 3. Admin: own institution access granted
    if current_user.role == UserRole.ADMIN:
        return

    # 4. Teacher: verify active assignment to at least one offering with this student
    if current_user.role == UserRole.TEACHER:
        stmt = (
            select(StudentEnrollment.id)
            .join(ClassOffering, StudentEnrollment.offering_id == ClassOffering.id)
            .join(TeacherAssignment, TeacherAssignment.offering_id == ClassOffering.id)
            .where(
                TeacherAssignment.teacher_id == current_user.id,
                TeacherAssignment.college_id == current_user.college_id,
                TeacherAssignment.is_active.is_(True),
                StudentEnrollment.student_id == student_user_id,
                StudentEnrollment.is_active.is_(True),
                ClassOffering.is_active.is_(True),
                ClassOffering.college_id == current_user.college_id,
            )
            .limit(1)
        )
        is_enrolled = db.execute(stmt).scalar_one_or_none() is not None
        if not is_enrolled:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: student is not enrolled in any of your assigned classes.",
            )
        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You don't have permission to access this student's records.",
    )


def verify_teacher_offering_access(
    db: Session,
    current_user: User,
    offering_id: uuid.UUID,
) -> None:
    """
    Verify that current_user has access to a specific class offering.
    """
    if current_user.role == UserRole.SUPER_ADMIN:
        return

    offering = db.get(ClassOffering, offering_id)
    if not offering:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Class offering '{offering_id}' not found.",
        )

    if current_user.college_id != offering.college_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: offering belongs to another institution.",
        )

    if current_user.role == UserRole.ADMIN:
        return

    if current_user.role == UserRole.TEACHER:
        stmt = select(TeacherAssignment.id).where(
            TeacherAssignment.teacher_id == current_user.id,
            TeacherAssignment.offering_id == offering_id,
            TeacherAssignment.is_active.is_(True),
        ).limit(1)
        has_assignment = db.execute(stmt).scalar_one_or_none() is not None
        if not has_assignment:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: you are not assigned to this class offering.",
            )
        return

    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Permission denied.",
    )


def get_teacher_assigned_offerings_details(
    db: Session,
    teacher_user: User,
) -> TeacherAssignedOfferingsResponse:
    """
    Fetch comprehensive assignment items for a teacher's dashboard.
    Includes department, subject, section, semester, year, and enrolled student counts.
    """
    if teacher_user.college_id is None and teacher_user.role != UserRole.SUPER_ADMIN:
        return TeacherAssignedOfferingsResponse(
            teacher_id=teacher_user.id,
            total_assignments=0,
            assignments=[],
        )

    query = (
        select(TeacherAssignment)
        .options(
            joinedload(TeacherAssignment.offering).joinedload(ClassOffering.department),
            joinedload(TeacherAssignment.offering).joinedload(ClassOffering.academic_year),
            joinedload(TeacherAssignment.offering).joinedload(ClassOffering.semester),
            joinedload(TeacherAssignment.offering).joinedload(ClassOffering.section),
            joinedload(TeacherAssignment.offering).joinedload(ClassOffering.subject),
        )
        .where(
            TeacherAssignment.teacher_id == teacher_user.id,
            TeacherAssignment.is_active.is_(True),
        )
        .order_by(TeacherAssignment.assigned_at.desc())
    )
    if teacher_user.role != UserRole.SUPER_ADMIN and teacher_user.college_id is not None:
        query = query.where(TeacherAssignment.college_id == teacher_user.college_id)

    assignments = db.execute(query).scalars().all()
    active_assignments = [a for a in assignments if a.offering and a.offering.is_active]
    offering_ids = [a.offering.id for a in active_assignments]

    # Single batched GROUP BY query eliminates N+1 per-offering count queries
    counts_by_offering: dict[uuid.UUID, int] = {}
    if offering_ids:
        count_rows = db.execute(
            select(StudentEnrollment.offering_id, func.count(StudentEnrollment.id))
            .where(
                StudentEnrollment.offering_id.in_(offering_ids),
                StudentEnrollment.is_active.is_(True),
            )
            .group_by(StudentEnrollment.offering_id)
        ).all()
        counts_by_offering = {oid: int(cnt or 0) for oid, cnt in count_rows}

    items: List[TeacherAssignedOfferingItem] = []
    for a in active_assignments:
        off = a.offering
        enrollment_count = counts_by_offering.get(off.id, 0)

        items.append(
            TeacherAssignedOfferingItem(
                assignment_id=a.id,
                offering_id=off.id,
                department_code=off.department.code if off.department else "N/A",
                department_name=off.department.name if off.department else "N/A",
                academic_year=off.academic_year.name if off.academic_year else "N/A",
                semester_number=off.semester.semester_number if off.semester else 0,
                semester_name=off.semester.name if off.semester else "N/A",
                section_name=off.section.name if off.section else "N/A",
                subject_code=off.subject.code if off.subject else "N/A",
                subject_name=off.subject.name if off.subject else "N/A",
                role_description=a.role_description,
                enrolled_students_count=int(enrollment_count),
                assigned_at=a.assigned_at,
            )
        )

    return TeacherAssignedOfferingsResponse(
        teacher_id=teacher_user.id,
        total_assignments=len(items),
        assignments=items,
    )
