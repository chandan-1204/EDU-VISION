"""
app/database/schemas/user.py
----------------------------
Pydantic schemas for User responses.
"""

import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator

from app.core.roles import UserRole
from app.core.security import validate_password_strength


# ---------------------------------------------------------------------
# Base Schema
# ---------------------------------------------------------------------


class UserBase(BaseModel):
    """Shared user fields."""

    full_name: str = Field(
        ...,
        min_length=2,
        max_length=255,
        description="Full name of the user.",
    )

    email: EmailStr = Field(
        ...,
        description="User email address.",
    )

    phone_number: str | None = Field(
        default=None,
        description="Optional phone number.",
    )

    role: UserRole = Field(
        default=UserRole.STUDENT,
        description="User role.",
    )


# ---------------------------------------------------------------------
# Public Response Schema
# ---------------------------------------------------------------------


class UserResponse(UserBase):
    """
    Public user response returned by the API.
    Includes institution affiliation and student/teacher identity if present.
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    is_active: bool
    is_verified: bool
    college_id: uuid.UUID | None = None
    college_code: str | None = None
    college_name: str | None = None
    usn: str | None = None
    branch: str | None = None
    semester: int | None = None
    section: str | None = None
    teacher_id: str | None = None
    status: str | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    @classmethod
    def from_user(cls, user: object) -> "UserResponse":
        """Helper to construct UserResponse resolving relationships."""
        college_id = getattr(user, "college_id", None)
        inst = getattr(user, "institution", None)
        college_code = getattr(inst, "code", None) if inst else None
        college_name = getattr(inst, "name", None) if inst else None

        sp = getattr(user, "student_profile", None)
        usn = getattr(sp, "usn", None) if sp else None
        branch = getattr(sp, "branch", None) if sp else None
        semester = getattr(sp, "semester", None) if sp else None
        section = getattr(sp, "section", None) if sp else None

        tp = getattr(user, "teacher_profile", None)
        teacher_id = getattr(tp, "teacher_id", None) if tp else None

        user_status = getattr(user, "status", None)
        if hasattr(user_status, "value"):
            user_status = user_status.value

        user_id = getattr(user, "id", None) or uuid.uuid4()
        is_active = getattr(user, "is_active", True)
        if is_active is None:
            is_active = True
        is_verified = getattr(user, "is_verified", False)
        if is_verified is None:
            is_verified = False

        return cls(
            id=user_id,
            full_name=getattr(user, "full_name"),
            email=getattr(user, "email"),
            phone_number=getattr(user, "phone_number", None),
            role=getattr(user, "role"),
            is_active=is_active,
            is_verified=is_verified,
            college_id=college_id,
            college_code=college_code,
            college_name=college_name,
            usn=usn,
            branch=branch,
            semester=semester,
            section=section,
            teacher_id=teacher_id,
            status=user_status,
            created_at=getattr(user, "created_at", None) or datetime.now(timezone.utc),
            updated_at=getattr(user, "updated_at", None) or datetime.now(timezone.utc),
        )


# ---------------------------------------------------------------------
# Internal Database Schema
# ---------------------------------------------------------------------


class UserInDB(UserResponse):
    """
    Internal schema used only inside the service layer.
    Never expose this through API responses.
    """

    hashed_password: str


# ---------------------------------------------------------------------
# Simple User Schema
# ---------------------------------------------------------------------


class UserSummary(BaseModel):
    """
    Lightweight user information.
    Useful for dropdowns, lists, and JWT payloads.
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: EmailStr
    role: UserRole


# ---------------------------------------------------------------------
# Profile & Account Update Schemas
# ---------------------------------------------------------------------


class UpdateProfileRequest(BaseModel):
    """Payload for updating the authenticated user's profile."""

    model_config = ConfigDict(extra="forbid")

    full_name: str | None = Field(
        default=None,
        min_length=2,
        max_length=255,
        description="Updated full name.",
    )
    phone_number: str | None = Field(
        default=None,
        max_length=20,
        description="Updated phone number.",
    )
    semester: int | None = Field(
        default=None,
        ge=1,
        le=8,
        description="Updated semester (1 to 8) for students.",
    )
    section: str | None = Field(
        default=None,
        max_length=10,
        description="Updated class section (e.g. 'A', 'B') for students.",
    )
    branch: str | None = Field(
        default=None,
        max_length=100,
        description="Updated branch for students.",
    )


class ChangePasswordRequest(BaseModel):
    """Payload for updating the authenticated user's password."""

    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(
        ...,
        min_length=1,
        max_length=72,
        description="Current password for identity verification.",
    )
    new_password: str = Field(
        ...,
        min_length=8,
        max_length=72,
        description="New secure password.",
    )

    @field_validator("new_password")
    @classmethod
    def check_strength(cls, v: str) -> str:
        return validate_password_strength(v)
