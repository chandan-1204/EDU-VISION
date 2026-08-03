"""
app/database/schemas/user.py
----------------------------
Pydantic schemas for User responses.
"""

import uuid
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.core.roles import UserRole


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
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    is_active: bool
    is_verified: bool
    created_at: datetime
    updated_at: datetime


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