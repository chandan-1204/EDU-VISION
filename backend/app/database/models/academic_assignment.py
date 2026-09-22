"""
app/database/models/academic_assignment.py
-------------------------------------------

Phase 50 — Normalized Academic Domain & Teacher-Class-Subject Assignment Models.

Hierarchy:
  Institution
    └── Department
         └── Academic Year
              └── Semester
                   └── Section
                        ├── Subject
                        └── Class Offering
                             ├── Student Enrollment
                             └── Teacher Assignment

Every academic entity is strictly institution-scoped via `college_id`.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import TYPE_CHECKING, List, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base

if TYPE_CHECKING:
    from app.database.models.institution import Institution
    from app.database.models.user import User


class Department(Base):
    """
    Department / Branch entity (e.g., Computer Science & Engineering - CSE).
    Strictly scoped to an institution.
    """

    __tablename__ = "departments"

    __table_args__ = (
        UniqueConstraint("college_id", "code", name="uq_departments_college_code"),
        {"extend_existing": True},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for department.",
    )

    college_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Institution to which this department belongs.",
    )

    code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Unique department / branch code within college (e.g., 'CSE').",
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Official department name (e.g., 'Computer Science & Engineering').",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        server_default="true",
        comment="Lifecycle status flag.",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    institution: Mapped["Institution"] = relationship(
        "Institution",
        back_populates="departments",
    )

    sections: Mapped[List["AcademicSection"]] = relationship(
        "AcademicSection",
        back_populates="department",
        cascade="all, delete-orphan",
    )

    subjects: Mapped[List["Subject"]] = relationship(
        "Subject",
        back_populates="department",
    )

    offerings: Mapped[List["ClassOffering"]] = relationship(
        "ClassOffering",
        back_populates="department",
        cascade="all, delete-orphan",
    )


class AcademicYear(Base):
    """
    Academic Year entity (e.g., '2025-2026', '2026-2027').
    Scoped to an institution.
    """

    __tablename__ = "academic_years"

    __table_args__ = (
        UniqueConstraint("college_id", "name", name="uq_academic_years_college_name"),
        {"extend_existing": True},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for academic year.",
    )

    college_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Institution to which this academic year belongs.",
    )

    name: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Academic year label (e.g., '2025-2026').",
    )

    start_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Academic year start date.",
    )

    end_date: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
        comment="Academic year end date.",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        server_default="true",
        comment="Lifecycle status flag.",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    institution: Mapped["Institution"] = relationship(
        "Institution",
        back_populates="academic_years",
    )

    offerings: Mapped[List["ClassOffering"]] = relationship(
        "ClassOffering",
        back_populates="academic_year",
        cascade="all, delete-orphan",
    )


class AcademicSemester(Base):
    """
    Academic Semester entity (1 through 8).
    Scoped to an institution.
    """

    __tablename__ = "academic_semesters"

    __table_args__ = (
        UniqueConstraint("college_id", "semester_number", name="uq_academic_semesters_college_num"),
        {"extend_existing": True},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for semester.",
    )

    college_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Institution to which this semester belongs.",
    )

    semester_number: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="Semester number (1-8).",
    )

    name: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Semester display name (e.g., 'Semester 5').",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        server_default="true",
        comment="Lifecycle status flag.",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    institution: Mapped["Institution"] = relationship(
        "Institution",
        back_populates="academic_semesters",
    )

    offerings: Mapped[List["ClassOffering"]] = relationship(
        "ClassOffering",
        back_populates="semester",
        cascade="all, delete-orphan",
    )


class AcademicSection(Base):
    """
    Academic Section entity (e.g., Section 'A', 'B', 'C').
    Scoped to an institution and department.
    """

    __tablename__ = "academic_sections"

    __table_args__ = (
        UniqueConstraint("college_id", "department_id", "name", name="uq_academic_sections_college_dept_name"),
        {"extend_existing": True},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for section.",
    )

    college_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Institution to which this section belongs.",
    )

    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Department offering this section.",
    )

    name: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        comment="Section designation (e.g., 'A', 'B', 'C').",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        server_default="true",
        comment="Lifecycle status flag.",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    institution: Mapped["Institution"] = relationship(
        "Institution",
        back_populates="academic_sections",
    )

    department: Mapped["Department"] = relationship(
        "Department",
        back_populates="sections",
    )

    offerings: Mapped[List["ClassOffering"]] = relationship(
        "ClassOffering",
        back_populates="section",
        cascade="all, delete-orphan",
    )


class Subject(Base):
    """
    Subject / Course entity (e.g., '21CS51' - 'Database Management Systems').
    Scoped to an institution.
    """

    __tablename__ = "academic_subjects"

    __table_args__ = (
        UniqueConstraint("college_id", "code", name="uq_academic_subjects_college_code"),
        {"extend_existing": True},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for subject.",
    )

    college_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Institution offering this subject.",
    )

    department_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departments.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="Department to which subject primarily belongs.",
    )

    code: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="Subject course code (e.g., '21CS51', 'CS501').",
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Subject title (e.g., 'Database Management Systems').",
    )

    semester_number: Mapped[Optional[int]] = mapped_column(
        Integer,
        nullable=True,
        comment="Standard semester in which subject is taught (e.g., 5).",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        server_default="true",
        comment="Lifecycle status flag.",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    institution: Mapped["Institution"] = relationship(
        "Institution",
        back_populates="academic_subjects",
    )

    department: Mapped[Optional["Department"]] = relationship(
        "Department",
        back_populates="subjects",
    )

    offerings: Mapped[List["ClassOffering"]] = relationship(
        "ClassOffering",
        back_populates="subject",
        cascade="all, delete-orphan",
    )


class ClassOffering(Base):
    """
    Class / Course Offering entity.
    Unites Department + Academic Year + Semester + Section + Subject under an Institution.
    This is the granular academic offering to which teachers are assigned and students are enrolled.
    """

    __tablename__ = "class_offerings"

    __table_args__ = (
        UniqueConstraint(
            "college_id",
            "department_id",
            "academic_year_id",
            "semester_id",
            "section_id",
            "subject_id",
            name="uq_class_offerings_combo",
        ),
        Index("idx_class_offerings_college_active", "college_id", "is_active"),
        Index("idx_class_offerings_dept_subject", "department_id", "subject_id"),
        {"extend_existing": True},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for class offering.",
    )

    college_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Institution to which this class offering belongs.",
    )

    department_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("departments.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Department offering this class.",
    )

    academic_year_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_years.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Academic year for this offering.",
    )

    semester_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_semesters.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Semester for this offering.",
    )

    section_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_sections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Section for this offering.",
    )

    subject_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("academic_subjects.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Subject taught in this offering.",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        server_default="true",
        comment="Lifecycle status flag.",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    institution: Mapped["Institution"] = relationship(
        "Institution",
        back_populates="class_offerings",
    )

    department: Mapped["Department"] = relationship(
        "Department",
        back_populates="offerings",
    )

    academic_year: Mapped["AcademicYear"] = relationship(
        "AcademicYear",
        back_populates="offerings",
    )

    semester: Mapped["AcademicSemester"] = relationship(
        "AcademicSemester",
        back_populates="offerings",
    )

    section: Mapped["AcademicSection"] = relationship(
        "AcademicSection",
        back_populates="offerings",
    )

    subject: Mapped["Subject"] = relationship(
        "Subject",
        back_populates="offerings",
    )

    enrollments: Mapped[List["StudentEnrollment"]] = relationship(
        "StudentEnrollment",
        back_populates="offering",
        cascade="all, delete-orphan",
    )

    teacher_assignments: Mapped[List["TeacherAssignment"]] = relationship(
        "TeacherAssignment",
        back_populates="offering",
        cascade="all, delete-orphan",
    )


class StudentEnrollment(Base):
    """
    Student Enrollment entity.
    Links a student (`User` with role STUDENT) to a `ClassOffering`.
    A student cannot be enrolled twice in the same class offering.
    """

    __tablename__ = "student_enrollments"

    __table_args__ = (
        UniqueConstraint("student_id", "offering_id", name="uq_student_enrollments_student_offering"),
        Index("idx_student_enrollments_lookup", "student_id", "is_active"),
        Index("idx_student_enrollments_offering_active", "offering_id", "is_active"),
        {"extend_existing": True},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for student enrollment.",
    )

    college_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Institution to which this enrollment belongs.",
    )

    student_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Student user ID enrolled in the offering.",
    )

    offering_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("class_offerings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Class offering in which the student is enrolled.",
    )

    enrollment_status: Mapped[str] = mapped_column(
        String(20),
        default="ACTIVE",
        server_default="ACTIVE",
        nullable=False,
        comment="Status: ACTIVE, DROPPED, COMPLETED.",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        server_default="true",
        comment="Lifecycle status flag.",
    )

    enrolled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    student: Mapped["User"] = relationship(
        "User",
        back_populates="student_enrollments",
    )

    offering: Mapped["ClassOffering"] = relationship(
        "ClassOffering",
        back_populates="enrollments",
    )


class TeacherAssignment(Base):
    """
    Teacher Assignment entity.
    Links a teacher (`User` with role TEACHER) to a `ClassOffering`.
    A teacher cannot be assigned twice to the same class offering.
    """

    __tablename__ = "teacher_assignments"

    __table_args__ = (
        UniqueConstraint("teacher_id", "offering_id", name="uq_teacher_assignments_teacher_offering"),
        Index("idx_teacher_assignments_lookup", "teacher_id", "is_active"),
        Index("idx_teacher_assignments_offering_active", "offering_id", "is_active"),
        {"extend_existing": True},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for teacher assignment.",
    )

    college_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Institution to which this assignment belongs.",
    )

    teacher_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Teacher user ID assigned to the offering.",
    )

    offering_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("class_offerings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Class offering to which teacher is assigned.",
    )

    role_description: Mapped[Optional[str]] = mapped_column(
        String(100),
        nullable=True,
        default="Primary Faculty",
        comment="Teaching role (e.g., 'Primary Faculty', 'Lab Instructor').",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        server_default="true",
        comment="Lifecycle status flag.",
    )

    assigned_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # Relationships
    teacher: Mapped["User"] = relationship(
        "User",
        back_populates="teacher_assignments",
    )

    offering: Mapped["ClassOffering"] = relationship(
        "ClassOffering",
        back_populates="teacher_assignments",
    )
