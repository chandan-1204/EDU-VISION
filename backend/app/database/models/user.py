"""
app/database/models/user.py
---------------------------
SQLAlchemy User model for EDU VISION.
"""


import uuid

from sqlalchemy import Boolean, DateTime, Enum as PgEnum, String, func
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.core.roles import UserRole
from app.database.database import Base

__all__ = ["User"]


# ---------------------------------------------------------------------
# User Role
# ---------------------------------------------------------------------





# ---------------------------------------------------------------------
# User Model
# ---------------------------------------------------------------------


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
        String(15),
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

    # Uncomment when Student and Teacher models are created.
    #
    # student = relationship(
    #     "Student",
    #     back_populates="user",
    #     uselist=False,
    # )
    #
    # teacher = relationship(
    #     "Teacher",
    #     back_populates="user",
    #     uselist=False,
    # )

    # -----------------------------------------------------------------
    # Representation
    # -----------------------------------------------------------------

    def __repr__(self) -> str:
        return (
            f"<User(email='{self.email}', role='{self.role.value}')>"
        )