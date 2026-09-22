"""
app/database/schemas/academic_structure.py
-------------------------------------------

Phase 50 — Pydantic Schemas for Academic Domain Model & Teacher-Class Assignments.
"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Department Schemas
# ---------------------------------------------------------------------------

class DepartmentBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=50, description="Department code (e.g., 'CSE')")
    name: str = Field(..., min_length=1, max_length=255, description="Department name (e.g., 'Computer Science & Engineering')")


class DepartmentCreate(DepartmentBase):
    college_id: Optional[uuid.UUID] = Field(None, description="Optional institution ID (for Super Admin)")


class DepartmentUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    is_active: Optional[bool] = None


class DepartmentResponse(DepartmentBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    college_id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Academic Year Schemas
# ---------------------------------------------------------------------------

class AcademicYearBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=50, description="Academic year (e.g., '2025-2026')")
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None


class AcademicYearCreate(AcademicYearBase):
    college_id: Optional[uuid.UUID] = Field(None, description="Optional institution ID (for Super Admin)")


class AcademicYearUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    is_active: Optional[bool] = None


class AcademicYearResponse(AcademicYearBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    college_id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Academic Semester Schemas
# ---------------------------------------------------------------------------

class AcademicSemesterBase(BaseModel):
    semester_number: int = Field(..., ge=1, le=8, description="Semester number (1-8)")
    name: str = Field(..., min_length=1, max_length=50, description="Semester display name (e.g., 'Semester 5')")


class AcademicSemesterCreate(AcademicSemesterBase):
    college_id: Optional[uuid.UUID] = Field(None, description="Optional institution ID (for Super Admin)")


class AcademicSemesterUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    is_active: Optional[bool] = None


class AcademicSemesterResponse(AcademicSemesterBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    college_id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Academic Section Schemas
# ---------------------------------------------------------------------------

class AcademicSectionBase(BaseModel):
    department_id: uuid.UUID = Field(..., description="Department ID offering this section")
    name: str = Field(..., min_length=1, max_length=50, description="Section designation (e.g., 'A', 'B')")


class AcademicSectionCreate(AcademicSectionBase):
    college_id: Optional[uuid.UUID] = Field(None, description="Optional institution ID (for Super Admin)")


class AcademicSectionUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=50)
    is_active: Optional[bool] = None


class AcademicSectionResponse(AcademicSectionBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    college_id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Subject Schemas
# ---------------------------------------------------------------------------

class SubjectBase(BaseModel):
    code: str = Field(..., min_length=1, max_length=50, description="Subject code (e.g., '21CS51')")
    name: str = Field(..., min_length=1, max_length=255, description="Subject title")
    department_id: Optional[uuid.UUID] = Field(None, description="Department ID")
    semester_number: Optional[int] = Field(None, ge=1, le=8, description="Standard semester number")


class SubjectCreate(SubjectBase):
    college_id: Optional[uuid.UUID] = Field(None, description="Optional institution ID (for Super Admin)")


class SubjectUpdate(BaseModel):
    name: Optional[str] = Field(None, min_length=1, max_length=255)
    department_id: Optional[uuid.UUID] = None
    semester_number: Optional[int] = Field(None, ge=1, le=8)
    is_active: Optional[bool] = None


class SubjectResponse(SubjectBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    college_id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Class Offering Schemas
# ---------------------------------------------------------------------------

class ClassOfferingCreate(BaseModel):
    department_id: uuid.UUID
    academic_year_id: uuid.UUID
    semester_id: uuid.UUID
    section_id: uuid.UUID
    subject_id: uuid.UUID
    college_id: Optional[uuid.UUID] = None


class ClassOfferingUpdate(BaseModel):
    is_active: Optional[bool] = None


class ClassOfferingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    college_id: uuid.UUID
    department_id: uuid.UUID
    academic_year_id: uuid.UUID
    semester_id: uuid.UUID
    section_id: uuid.UUID
    subject_id: uuid.UUID
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ClassOfferingDetailResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    college_id: uuid.UUID
    department_id: uuid.UUID
    department_code: str
    department_name: str
    academic_year_id: uuid.UUID
    academic_year_name: str
    semester_id: uuid.UUID
    semester_number: int
    semester_name: str
    section_id: uuid.UUID
    section_name: str
    subject_id: uuid.UUID
    subject_code: str
    subject_name: str
    is_active: bool
    enrolled_students_count: int = 0
    assigned_teachers_count: int = 0
    created_at: datetime


# ---------------------------------------------------------------------------
# Student Enrollment Schemas
# ---------------------------------------------------------------------------

class StudentEnrollmentCreate(BaseModel):
    student_id: uuid.UUID = Field(..., description="Student User ID")
    offering_id: uuid.UUID = Field(..., description="Class Offering ID")
    enrollment_status: Optional[str] = "ACTIVE"


class StudentEnrollmentBulkCreate(BaseModel):
    offering_id: uuid.UUID = Field(..., description="Class Offering ID")
    student_ids: List[uuid.UUID] = Field(..., min_length=1, description="List of student user IDs")


class StudentEnrollmentUpdate(BaseModel):
    enrollment_status: Optional[str] = None
    is_active: Optional[bool] = None


class StudentEnrollmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    college_id: uuid.UUID
    student_id: uuid.UUID
    student_name: Optional[str] = None
    student_usn: Optional[str] = None
    offering_id: uuid.UUID
    enrollment_status: str
    is_active: bool
    enrolled_at: datetime
    created_at: datetime


# ---------------------------------------------------------------------------
# Teacher Assignment Schemas
# ---------------------------------------------------------------------------

class TeacherAssignmentCreate(BaseModel):
    teacher_id: uuid.UUID = Field(..., description="Teacher User ID")
    offering_id: uuid.UUID = Field(..., description="Class Offering ID")
    role_description: Optional[str] = "Primary Faculty"


class TeacherAssignmentUpdate(BaseModel):
    role_description: Optional[str] = None
    is_active: Optional[bool] = None


class TeacherAssignmentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    college_id: uuid.UUID
    teacher_id: uuid.UUID
    teacher_name: Optional[str] = None
    teacher_email: Optional[str] = None
    offering_id: uuid.UUID
    role_description: Optional[str] = None
    is_active: bool
    assigned_at: datetime
    created_at: datetime


# ---------------------------------------------------------------------------
# Teacher Assigned Offering Dashboard Schemas
# ---------------------------------------------------------------------------

class TeacherAssignedOfferingItem(BaseModel):
    assignment_id: uuid.UUID
    offering_id: uuid.UUID
    department_code: str
    department_name: str
    academic_year: str
    semester_number: int
    semester_name: str
    section_name: str
    subject_code: str
    subject_name: str
    role_description: Optional[str] = None
    enrolled_students_count: int = 0
    assigned_at: datetime


class TeacherAssignedOfferingsResponse(BaseModel):
    teacher_id: uuid.UUID
    total_assignments: int
    assignments: List[TeacherAssignedOfferingItem]
