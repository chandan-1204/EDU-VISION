"""
app/database/schemas/admin_management.py
-----------------------------------------
Phase 41 — Institution & Academic Administration Pydantic Schemas.

All schemas enforce strict credential hygiene:
Passwords, password hashes, password salts, OTPs, verification/reset tokens,
and JWTs are NEVER exposed in any administrative response.
"""

from __future__ import annotations

import uuid
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, ConfigDict, Field

from app.core.roles import AccountStatus


# ---------------------------------------------------------------------------
# 1. Institution Management Schemas
# ---------------------------------------------------------------------------

class AdminInstitutionItem(BaseModel):
    """Safe institution summary for administrative overview and listings."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    code: str = Field(..., description="Unique college code.")
    name: str = Field(..., description="Official institution name.")
    active: bool = Field(..., description="Active status of the institution.")
    created_at: str = Field(..., description="ISO 8601 creation timestamp.")
    student_count: int = Field(default=0, description="Total registered students in this institution.")
    teacher_count: int = Field(default=0, description="Total registered faculty in this institution.")


class UpdateInstitutionRequest(BaseModel):
    """Payload to safely update institution details."""

    name: Optional[str] = Field(None, min_length=2, max_length=255, description="Updated institution name.")
    active: Optional[bool] = Field(None, description="Updated active status.")


# ---------------------------------------------------------------------------
# 2. User Management Schemas
# ---------------------------------------------------------------------------

class AdminInstitutionSummary(BaseModel):
    """Embedded institution summary for user detail views."""

    id: uuid.UUID
    code: str
    name: str


class AdminAcademicProfileSummary(BaseModel):
    """Embedded academic identity for student or teacher accounts."""

    usn: Optional[str] = None
    branch: Optional[str] = None
    semester: Optional[int] = None
    section: Optional[str] = None
    academic_year: Optional[str] = None
    teacher_id: Optional[str] = None
    department: Optional[str] = None
    bio: Optional[str] = None


class AdminUserItem(BaseModel):
    """Safe user summary item for administrative listings."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    phone_number: Optional[str] = None
    role: str
    account_status: str
    is_active: bool
    is_verified: bool
    college_id: Optional[uuid.UUID] = None
    college_name: Optional[str] = None
    usn: Optional[str] = None
    branch: Optional[str] = None
    semester: Optional[int] = None
    section: Optional[str] = None
    teacher_id: Optional[str] = None
    department: Optional[str] = None
    created_at: str


class AdminUserDetailResponse(BaseModel):
    """
    Comprehensive user detail response for administrators.
    Guaranteed zero credential leakage.
    """

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    email: str
    phone_number: Optional[str] = None
    role: str
    account_status: str
    is_active: bool
    is_verified: bool
    institution: Optional[AdminInstitutionSummary] = None
    academic_profile: Optional[AdminAcademicProfileSummary] = None
    created_at: str


# ---------------------------------------------------------------------------
# 3. Student Management Schemas
# ---------------------------------------------------------------------------

class AdminStudentItem(BaseModel):
    """Student administrative listing item."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    student_id: uuid.UUID
    name: str
    email: str
    usn: str
    branch: Optional[str] = None
    semester: Optional[int] = None
    section: Optional[str] = None
    academic_year: Optional[str] = None
    status: str
    is_active: bool
    created_at: str


class UpdateLifecycleStatusRequest(BaseModel):
    """Payload to transition user account status."""

    status: AccountStatus = Field(..., description="Target lifecycle status.")


# ---------------------------------------------------------------------------
# 4. Teacher Management Schemas
# ---------------------------------------------------------------------------

class AdminTeacherItem(BaseModel):
    """Teacher administrative listing item."""

    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    teacher_id_str: Optional[str] = None
    name: str
    email: str
    department: str
    status: str
    is_active: bool
    created_at: str


# ---------------------------------------------------------------------------
# 5. Academic Structure Schemas
# ---------------------------------------------------------------------------

class AcademicOverviewResponse(BaseModel):
    """Dynamically derived institution academic structure and counts."""

    institution_id: Optional[str] = None
    institution_name: Optional[str] = None
    branches: List[str] = Field(default_factory=list, description="Distinct branches represented.")
    semesters: List[int] = Field(default_factory=list, description="Distinct active semesters.")
    sections: List[str] = Field(default_factory=list, description="Distinct sections active.")
    academic_years: List[str] = Field(default_factory=list, description="Distinct academic years active.")
    total_students: int = 0
    total_teachers: int = 0
    total_active_users: int = 0
    pending_verification_accounts: int = 0
    student_counts: Dict[str, Any] = Field(default_factory=dict, description="Student count breakdowns.")
    teacher_counts: Dict[str, Any] = Field(default_factory=dict, description="Teacher count breakdowns.")
