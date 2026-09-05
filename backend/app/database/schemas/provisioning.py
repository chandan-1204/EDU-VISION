"""
app/database/schemas/provisioning.py
-------------------------------------
Pydantic schemas for institution-controlled user provisioning and status management.
"""

from __future__ import annotations

import uuid
from pydantic import (
    BaseModel,
    ConfigDict,
    EmailStr,
    Field,
)

from app.core.roles import AccountStatus


class StudentProvisionRequest(BaseModel):
    """Admin request to provision an approved student record."""

    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=255)
    usn: str = Field(..., min_length=3, max_length=50, description="University Seat Number")
    phone_number: str | None = Field(default=None, max_length=20)
    college_id: uuid.UUID | None = None
    branch: str | None = Field(default=None, max_length=100)
    semester: int | None = Field(default=None, ge=1, le=8)
    section: str | None = Field(default=None, max_length=10)
    academic_year: str | None = Field(default=None, max_length=50)
    password: str | None = Field(default=None, min_length=8)


class TeacherProvisionRequest(BaseModel):
    """Admin request to provision an approved teacher record."""

    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=255)
    teacher_id: str = Field(..., min_length=3, max_length=50, description="VTU Teacher ID")
    phone_number: str | None = Field(default=None, max_length=20)
    college_id: uuid.UUID | None = None
    department: str = Field(default="General", min_length=2, max_length=100)
    designation: str | None = Field(default=None, max_length=100)
    bio: str | None = Field(default=None)
    password: str | None = Field(default=None, min_length=8)


class AdminProvisionRequest(BaseModel):
    """Super Admin request to provision an institution-level admin."""

    model_config = ConfigDict(str_strip_whitespace=True)

    email: EmailStr
    full_name: str = Field(..., min_length=2, max_length=255)
    college_id: uuid.UUID
    phone_number: str | None = Field(default=None, max_length=20)
    password: str | None = Field(default=None, min_length=8)


class UpdateUserStatusRequest(BaseModel):
    """Admin request to modify user lifecycle status."""

    model_config = ConfigDict(str_strip_whitespace=True)

    status: AccountStatus
    reason: str | None = Field(default=None, max_length=255)
