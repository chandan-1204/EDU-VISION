"""
backend/app/database/seed_academic.py
-------------------------------------
Seeds or initializes default academic structure for an institution:
- Semesters (1 through 8)
- Academic Years (2024-2025, 2025-2026)
- Departments (CSE, ISE, ECE)
- Sections (A, B)
- Subjects (Algorithms, DBMS, AI & ML, Networks, Cloud)
- Class Offerings
- Teacher Assignments
- Student Enrollments
Idempotent and safe to run multiple times.
"""

from __future__ import annotations

import logging
import uuid
from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.orm import Session, joinedload

from app.database.database import SessionLocal
from app.database.models.institution import Institution
from app.database.models.user import User
from app.database.models.student_profile import StudentProfile
from app.database.models.teacher_profile import TeacherProfile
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

logger = logging.getLogger(__name__)


def seed_academic_structure_for_college(db: Session, college_id: uuid.UUID) -> dict:
    """
    Ensure standard academic structure exists for the given college.
    Returns summary of initialized / existing records.
    """
    inst = db.execute(select(Institution).where(Institution.id == college_id)).scalar_one_or_none()
    if not inst:
        logger.warning(f"Institution {college_id} not found; skipping academic seed.")
        return {}

    # 1. Semesters (1 to 8)
    semesters = {}
    for sem_num in range(1, 9):
        stmt = select(AcademicSemester).where(
            AcademicSemester.college_id == college_id,
            AcademicSemester.semester_number == sem_num,
        )
        sem = db.execute(stmt).scalar_one_or_none()
        if not sem:
            sem = AcademicSemester(
                id=uuid.uuid4(),
                college_id=college_id,
                semester_number=sem_num,
                name=f"Semester {sem_num}",
                is_active=True,
            )
            db.add(sem)
            db.flush()
        semesters[sem_num] = sem

    # 2. Academic Years
    years_data = [
        ("2024-2025", True),
        ("2025-2026", True),
    ]
    academic_years = {}
    for y_name, is_act in years_data:
        stmt = select(AcademicYear).where(
            AcademicYear.college_id == college_id,
            AcademicYear.name == y_name,
        )
        ay = db.execute(stmt).scalar_one_or_none()
        if not ay:
            ay = AcademicYear(
                id=uuid.uuid4(),
                college_id=college_id,
                name=y_name,
                is_active=is_act,
            )
            db.add(ay)
            db.flush()
        academic_years[y_name] = ay

    # 3. Departments
    depts_data = [
        ("CSE", "Computer Science & Engineering"),
        ("ISE", "Information Science & Engineering"),
        ("ECE", "Electronics & Communication Engineering"),
    ]
    departments = {}
    for code, name in depts_data:
        stmt = select(Department).where(
            Department.college_id == college_id,
            func.upper(Department.code) == code.upper(),
        )
        dept = db.execute(stmt).scalar_one_or_none()
        if not dept:
            dept = Department(
                id=uuid.uuid4(),
                college_id=college_id,
                code=code,
                name=name,
                is_active=True,
            )
            db.add(dept)
            db.flush()
        departments[code] = dept

    # 4. Sections across all departments
    sections = {}
    for d_code, dept_obj in departments.items():
        for sec_name in ["A", "B"]:
            stmt = select(AcademicSection).where(
                AcademicSection.department_id == dept_obj.id,
                AcademicSection.name == sec_name,
            )
            sec = db.execute(stmt).scalar_one_or_none()
            if not sec:
                sec = AcademicSection(
                    id=uuid.uuid4(),
                    college_id=college_id,
                    department_id=dept_obj.id,
                    name=sec_name,
                    is_active=True,
                )
                db.add(sec)
                db.flush()
            if d_code == "CSE":
                sections[sec_name] = sec

    # 5. Core Subjects for Departments
    dept_subjects_data = {
        "CSE": [
            ("CS401", "Design and Analysis of Algorithms", 4),
            ("CS402", "Microcontrollers & Embedded Systems", 4),
            ("CS501", "Database Management Systems", 5),
            ("CS502", "Computer Networks", 5),
            ("CS701", "Artificial Intelligence & Machine Learning", 7),
            ("CS702", "Cloud Computing & Distributed Systems", 7),
        ],
        "ISE": [
            ("IS401", "Web Application Technologies", 4),
            ("IS501", "Database Systems & Design", 5),
            ("IS701", "Big Data Analytics & Intelligence", 7),
        ],
        "ECE": [
            ("EC401", "Signals and Systems", 4),
            ("EC501", "VLSI Design & Architecture", 5),
            ("EC701", "Wireless & Mobile Communication", 7),
        ],
    }
    subjects = {}
    for d_code, sub_list in dept_subjects_data.items():
        d_obj = departments.get(d_code)
        if not d_obj:
            continue
        for sub_code, sub_name, sem_num in sub_list:
            stmt = select(Subject).where(
                Subject.department_id == d_obj.id,
                func.upper(Subject.code) == sub_code.upper(),
            )
            sub = db.execute(stmt).scalar_one_or_none()
            if not sub:
                sub = Subject(
                    id=uuid.uuid4(),
                    college_id=college_id,
                    department_id=d_obj.id,
                    code=sub_code,
                    name=sub_name,
                    semester_number=sem_num,
                    is_active=True,
                )
                db.add(sub)
                db.flush()
            subjects[sub_code] = sub

    # 6. Class Offerings
    # Offering 1: CSE, 2024-2025, Sem 7, Section A, CS701 (AI & ML)
    # Offering 2: CSE, 2024-2025, Sem 4, Section A, CS401 (Algorithms)
    offerings = []
    cse_dept = departments.get("CSE")
    ay_current = academic_years.get("2024-2025")
    sec_a = sections.get("A")

    if cse_dept and ay_current and sec_a:
        # Sem 7 Offering
        sub_701 = subjects.get("CS701")
        sem_7 = semesters.get(7)
        if sub_701 and sem_7:
            stmt = select(ClassOffering).where(
                ClassOffering.college_id == college_id,
                ClassOffering.department_id == cse_dept.id,
                ClassOffering.academic_year_id == ay_current.id,
                ClassOffering.semester_id == sem_7.id,
                ClassOffering.section_id == sec_a.id,
                ClassOffering.subject_id == sub_701.id,
            )
            off_7 = db.execute(stmt).scalar_one_or_none()
            if not off_7:
                off_7 = ClassOffering(
                    id=uuid.uuid4(),
                    college_id=college_id,
                    department_id=cse_dept.id,
                    academic_year_id=ay_current.id,
                    semester_id=sem_7.id,
                    section_id=sec_a.id,
                    subject_id=sub_701.id,
                    is_active=True,
                )
                db.add(off_7)
                db.flush()
            offerings.append((off_7, 7, sub_701))

        # Sem 4 Offering
        sub_401 = subjects.get("CS401")
        sem_4 = semesters.get(4)
        if sub_401 and sem_4:
            stmt = select(ClassOffering).where(
                ClassOffering.college_id == college_id,
                ClassOffering.department_id == cse_dept.id,
                ClassOffering.academic_year_id == ay_current.id,
                ClassOffering.semester_id == sem_4.id,
                ClassOffering.section_id == sec_a.id,
                ClassOffering.subject_id == sub_401.id,
            )
            off_4 = db.execute(stmt).scalar_one_or_none()
            if not off_4:
                off_4 = ClassOffering(
                    id=uuid.uuid4(),
                    college_id=college_id,
                    department_id=cse_dept.id,
                    academic_year_id=ay_current.id,
                    semester_id=sem_4.id,
                    section_id=sec_a.id,
                    subject_id=sub_401.id,
                    is_active=True,
                )
                db.add(off_4)
                db.flush()
            offerings.append((off_4, 4, sub_401))

    # 7. Teacher Assignments
    # Ensure college teachers have assignments
    teachers = db.execute(
        select(User).where(User.role == UserRole.TEACHER, User.college_id == college_id)
    ).scalars().all()

    for off, _, _ in offerings:
        for t in teachers:
            stmt = select(TeacherAssignment).where(
                TeacherAssignment.offering_id == off.id,
                TeacherAssignment.teacher_id == t.id,
            )
            ta = db.execute(stmt).scalar_one_or_none()
            if not ta:
                ta = TeacherAssignment(
                    id=uuid.uuid4(),
                    college_id=college_id,
                    offering_id=off.id,
                    teacher_id=t.id,
                    role_description="Primary Faculty",
                    is_active=True,
                )
                db.add(ta)
                db.flush()

    # 8. Student Enrollments
    # Enroll students matching semester into corresponding offering
    students = db.execute(
        select(User)
        .options(joinedload(User.student_profile))
        .where(User.role == UserRole.STUDENT, User.college_id == college_id)
    ).scalars().unique().all()

    for s in students:
        sp = s.student_profile
        s_sem = sp.semester if sp else None
        for off, off_sem, _ in offerings:
            # If student is in this semester, or fallback if only 1 offering
            if s_sem == off_sem:
                stmt = select(StudentEnrollment).where(
                    StudentEnrollment.offering_id == off.id,
                    StudentEnrollment.student_id == s.id,
                )
                se = db.execute(stmt).scalar_one_or_none()
                if not se:
                    se = StudentEnrollment(
                        id=uuid.uuid4(),
                        college_id=college_id,
                        offering_id=off.id,
                        student_id=s.id,
                        is_active=True,
                    )
                    db.add(se)
                    db.flush()

    db.commit()
    logger.info(f"Academic structure seeded successfully for institution '{inst.name}' ({inst.code}).")
    return {
        "institution": inst.name,
        "code": inst.code,
        "semesters_count": len(semesters),
        "years_count": len(academic_years),
        "departments_count": len(departments),
        "sections_count": len(sections),
        "subjects_count": len(subjects),
        "offerings_count": len(offerings),
    }


def seed_academic_structure():
    """Seed structure for default institution SZ and any active institution lacking structure."""
    with SessionLocal() as db:
        sz_inst = db.execute(select(Institution).where(Institution.code == "SZ")).scalar_one_or_none()
        if sz_inst:
            seed_academic_structure_for_college(db, sz_inst.id)


if __name__ == "__main__":
    seed_academic_structure()
