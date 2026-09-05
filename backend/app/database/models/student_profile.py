"""
app/database/models/student_profile.py
--------------------------------------

SQLAlchemy StudentProfile model for EDU VISION.
Provides an institution-scoped student identity with USN uniqueness per college.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    DateTime,
    ForeignKey,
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


class StudentProfile(Base):
    """
    StudentProfile table.

    Links a User (with role=STUDENT) to an Institution and their academic profile.
    USN uniqueness is scoped to the institution via a composite unique constraint.
    """

    __tablename__ = "student_profiles"

    __table_args__ = (
        UniqueConstraint("college_id", "usn", name="uq_student_profiles_college_usn"),
        {"extend_existing": True},
    )

    # -----------------------------------------------------------------
    # Primary Key
    # -----------------------------------------------------------------

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for the student profile.",
    )

    # -----------------------------------------------------------------
    # Associations
    # -----------------------------------------------------------------

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        comment="User account associated with this student profile.",
    )

    college_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="College/Institution to which this student belongs.",
    )

    # -----------------------------------------------------------------
    # Academic Identity
    # -----------------------------------------------------------------

    usn: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="University Seat Number (USN), unique within the college.",
    )

    branch: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
        comment="Engineering / Academic branch (e.g. 'CSE', 'ECE').",
    )

    semester: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
        comment="Current semester (1 through 8).",
    )

    section: Mapped[str | None] = mapped_column(
        String(10),
        nullable=True,
        comment="Class section (e.g. 'A', 'B').",
    )

    academic_year: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        comment="Academic year (e.g. '2023-2027').",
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

    user: Mapped["User"] = relationship(
        "User",
        back_populates="student_profile",
    )

    institution: Mapped["Institution"] = relationship(
        "Institution",
        back_populates="student_profiles",
    )

    # -----------------------------------------------------------------
    # Representation
    # -----------------------------------------------------------------

    def __repr__(self) -> str:
        return f"<StudentProfile(usn='{self.usn}', college_id='{self.college_id}')>"
