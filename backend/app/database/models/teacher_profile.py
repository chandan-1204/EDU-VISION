"""
app/database/models/teacher_profile.py
--------------------------------------
Teacher Profile Model.
"""

import uuid
from enum import Enum

from sqlalchemy import (
    Enum as PgEnum,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)

from typing import TYPE_CHECKING

from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import (
    Mapped,
    mapped_column,
    relationship,
)

from app.database.database import Base

if TYPE_CHECKING:
    from app.database.models.institution import Institution


class ApprovalStatus(str, Enum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class TeacherProfile(Base):
    __tablename__ = "teacher_profiles"

    __table_args__ = (
        UniqueConstraint("college_id", "teacher_id", name="uq_teacher_profiles_college_teacher_id"),
        {"extend_existing": True},
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
    )

    department: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    institution: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    college_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("institutions.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
        comment="College / Institution affiliation.",
    )

    teacher_id: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
        index=True,
        comment="VTU Teacher ID.",
    )

    bio: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    profile_picture: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    approval_status: Mapped[ApprovalStatus] = mapped_column(
        PgEnum(
            ApprovalStatus,
            name="teacher_approval_status",
            values_callable=lambda e: [i.value for i in e],
        ),
        default=ApprovalStatus.PENDING,
        server_default=ApprovalStatus.PENDING.value,
        nullable=False,
    )

    user = relationship(
        "User",
        back_populates="teacher_profile",
    )

    college: Mapped["Institution | None"] = relationship(
        "Institution",
        back_populates="teacher_profiles",
    )