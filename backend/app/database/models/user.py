"""
app/database/models/user.py
---------------------------

SQLAlchemy User model for EDU VISION.
"""

from __future__ import annotations

import uuid
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum as PgEnum, ForeignKey, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.roles import AccountStatus, UserRole
from app.database.database import Base


if TYPE_CHECKING:
    from app.database.models.institution import Institution
    from app.database.models.student_profile import StudentProfile
    from app.database.models.teacher_profile import TeacherProfile
    from app.database.models.evaluation_attempt import EvaluationAttempt
    from app.database.models.academic_assignment import (
        StudentEnrollment,
        TeacherAssignment,
    )
    from app.database.models.external_identity import ExternalIdentity


__all__ = ["User"]


class User(Base):
    """User table."""

    __tablename__ = "users"

    __table_args__ = {"extend_existing": True}

    # -----------------------------------------------------------------
    # Primary Key
    # -----------------------------------------------------------------

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        comment="Unique identifier for the user.",
    )

    # -----------------------------------------------------------------
    # Basic Information
    # -----------------------------------------------------------------

    full_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Full name of the user.",
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        nullable=False,
        index=True,
        comment="Email address used for login.",
    )

    phone_number: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
        comment="Optional phone number.",
    )

    # -----------------------------------------------------------------
    # Authentication
    # -----------------------------------------------------------------

    hashed_password: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="Hashed password using bcrypt.",
    )

    # -----------------------------------------------------------------
    # Authorization
    # -----------------------------------------------------------------

    role: Mapped[UserRole] = mapped_column(
        PgEnum(
            UserRole,
            name="user_role",
            values_callable=lambda enum: [e.value for e in enum],
        ),
        nullable=False,
        default=UserRole.STUDENT,
        server_default=UserRole.STUDENT.value,
        comment="Role of the user.",
    )

    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        server_default="true",
    )

    is_verified: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        nullable=False,
        server_default="false",
    )

    status: Mapped[AccountStatus] = mapped_column(
        String(20),
        default=AccountStatus.ACTIVE,
        server_default=AccountStatus.ACTIVE.value,
        nullable=False,
        index=True,
        comment="Lifecycle state of the user account.",
    )

    college_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="College / Institution affiliation.",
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

    institution: Mapped["Institution | None"] = relationship(
        "Institution",
        back_populates="users",
    )

    student_profile: Mapped["StudentProfile | None"] = relationship(
        "StudentProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )

    teacher_profile: Mapped["TeacherProfile | None"] = relationship(
        "TeacherProfile",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )

    evaluation_attempts: Mapped[list["EvaluationAttempt"]] = relationship(
        "EvaluationAttempt",
        foreign_keys="EvaluationAttempt.student_id",
        back_populates="student",
        cascade="all, delete-orphan",
        order_by="EvaluationAttempt.submitted_at.desc()",
    )

    student_enrollments: Mapped[list["StudentEnrollment"]] = relationship(
        "StudentEnrollment",
        back_populates="student",
        cascade="all, delete-orphan",
    )

    teacher_assignments: Mapped[list["TeacherAssignment"]] = relationship(
        "TeacherAssignment",
        back_populates="teacher",
        cascade="all, delete-orphan",
    )

    external_identities: Mapped[list["ExternalIdentity"]] = relationship(
        "ExternalIdentity",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    # -----------------------------------------------------------------
    # Representation
    # -----------------------------------------------------------------

    def __repr__(self) -> str:
        return (
            f"<User(email='{self.email}', role='{self.role.value}')>"
        )