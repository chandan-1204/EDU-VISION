"""
app/database/models/institution.py
----------------------------------

SQLAlchemy Institution / College model for EDU VISION.
Supports multi-college architecture and data isolation.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING, List

from sqlalchemy import Boolean, DateTime, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.database import Base

if TYPE_CHECKING:
    from app.database.models.document import Document
    from app.database.models.student_profile import StudentProfile
    from app.database.models.teacher_profile import TeacherProfile
    from app.database.models.user import User
    from app.database.models.academic_assignment import (
        Department,
        AcademicYear,
        AcademicSemester,
        AcademicSection,
        Subject,
        ClassOffering,
    )


class Institution(Base):
    """
    Institution / College table.

    Represents a distinct academic institution (e.g. 'Sampoorna Group of Institutions', code: 'SZ').
    Every user, student profile, and institution-scoped resource belongs to an institution.
    """

    __tablename__ = "institutions"

    __table_args__ = {"extend_existing": True}

    # -----------------------------------------------------------------
    # Primary Key
    # -----------------------------------------------------------------

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for the institution.",
    )

    # -----------------------------------------------------------------
    # Basic Information
    # -----------------------------------------------------------------

    code: Mapped[str] = mapped_column(
        String(20),
        unique=True,
        nullable=False,
        index=True,
        comment="Unique college code / ID (e.g. 'SZ').",
    )

    name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Official name of the institution.",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        server_default="true",
        comment="Whether the institution is active in the platform.",
    )

    # -----------------------------------------------------------------
    # Timestamps
    # -----------------------------------------------------------------

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )

    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # -----------------------------------------------------------------
    # Relationships
    # -----------------------------------------------------------------

    users: Mapped[List["User"]] = relationship(
        "User",
        back_populates="institution",
        cascade="all, delete-orphan",
    )

    student_profiles: Mapped[List["StudentProfile"]] = relationship(
        "StudentProfile",
        back_populates="institution",
        cascade="all, delete-orphan",
    )

    teacher_profiles: Mapped[List["TeacherProfile"]] = relationship(
        "TeacherProfile",
        back_populates="college",
    )

    documents: Mapped[List["Document"]] = relationship(
        "Document",
        back_populates="institution",
    )

    departments: Mapped[List["Department"]] = relationship(
        "Department",
        back_populates="institution",
        cascade="all, delete-orphan",
    )

    academic_years: Mapped[List["AcademicYear"]] = relationship(
        "AcademicYear",
        back_populates="institution",
        cascade="all, delete-orphan",
    )

    academic_semesters: Mapped[List["AcademicSemester"]] = relationship(
        "AcademicSemester",
        back_populates="institution",
        cascade="all, delete-orphan",
    )

    academic_sections: Mapped[List["AcademicSection"]] = relationship(
        "AcademicSection",
        back_populates="institution",
        cascade="all, delete-orphan",
    )

    academic_subjects: Mapped[List["Subject"]] = relationship(
        "Subject",
        back_populates="institution",
        cascade="all, delete-orphan",
    )

    class_offerings: Mapped[List["ClassOffering"]] = relationship(
        "ClassOffering",
        back_populates="institution",
        cascade="all, delete-orphan",
    )

    # -----------------------------------------------------------------
    # Representation
    # -----------------------------------------------------------------

    def __repr__(self) -> str:
        return f"<Institution(code='{self.code}', name='{self.name}')>"
