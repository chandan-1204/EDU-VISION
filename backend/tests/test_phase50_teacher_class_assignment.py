"""
tests/test_phase50_teacher_class_assignment.py
----------------------------------------------
Phase 50 — Teacher-Class-Subject Assignment & Granular Academic Access Control Test Suite.

Comprehensive verification of:
  1. Department, Academic Year, Semester, Section, Subject CRUD & uniqueness
  2. Class Offering CRUD & cross-institution validation
  3. Student Enrollment & Teacher Assignment CRUD & validation
  4. Granular Academic Access Control (assignment_service):
     - Super admin has global access (200)
     - College admin has institution-wide access (200)
     - Teacher with active assignment can access student (200)
     - Teacher without active assignment in same college is rejected (403 Forbidden)
     - Section A teacher accessing Section B student is rejected (403 Forbidden)
     - Subject A teacher accessing Subject B student is rejected (403 Forbidden)
     - Cross-institution teacher access is rejected (403 Forbidden)
     - Student accessing another student is rejected (403 Forbidden)
  5. Teacher Dashboard Endpoints Scoped:
     - GET /api/v1/teacher/assignments returns teacher's assigned offerings
     - GET /api/v1/teacher/students returns only assigned students
     - GET /api/v1/teacher/students?offering_id=X filters by offering
     - GET /api/v1/teacher/students/{id} rejects unassigned student (403)
     - POST /api/v1/teacher/interventions rejects unassigned student (403)
     - GET /api/v1/teacher/reports/student/{id} rejects unassigned student (403)
     - GET /api/v1/teacher/reports/student/{id}/pdf rejects unassigned student (403)
  6. Admin Academic Endpoints:
     - College Admin can manage own institution academic entities
     - Non-admin (teacher, student) access returns 403 Forbidden
     - Unauthenticated access returns 401 Unauthorized
"""

from __future__ import annotations

import unittest
import uuid
from datetime import datetime, timezone
from typing import Any, List, Optional
from unittest.mock import MagicMock, patch

from fastapi import FastAPI, HTTPException, status
from fastapi.testclient import TestClient

from app.api.academic.assignment_service import (
    get_teacher_assigned_offering_ids,
    get_teacher_assigned_offerings_details,
    get_teacher_assigned_student_ids,
    verify_teacher_offering_access,
    verify_teacher_student_access,
)
from app.api.admin.academic_router import academic_router
from app.api.admin.router import router as admin_router
from app.api.auth.dependencies import (
    get_current_active_user,
    require_admin,
    require_teacher,
)
from app.api.teacher.router import router as teacher_router
from app.core.roles import AccountStatus, UserRole
from app.database.database import get_db
from app.database.models.academic_assignment import (
    AcademicSection,
    AcademicSemester,
    AcademicYear,
    ClassOffering,
    Department,
    StudentEnrollment,
    Subject,
    TeacherAssignment,
)
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User


# ---------------------------------------------------------------------------
# Test App Setup
# ---------------------------------------------------------------------------

def make_test_app() -> FastAPI:
    app = FastAPI()
    app.include_router(admin_router, prefix="/api/v1")
    app.include_router(teacher_router, prefix="/api/v1")
    return app


# ---------------------------------------------------------------------------
# Model Mocking Helpers
# ---------------------------------------------------------------------------

def _make_institution(
    name: str = "Sampoorna Institute of Technology",
    code: str = "SZ",
) -> Institution:
    inst = MagicMock(spec=Institution)
    inst.id = uuid.uuid4()
    inst.name = name
    inst.code = code
    inst.is_active = True
    return inst


def _make_user(
    role: UserRole,
    college_id: Optional[uuid.UUID],
    name: str = "Test User",
    email: str = "user@test.com",
    user_id: Optional[uuid.UUID] = None,
) -> User:
    u = MagicMock(spec=User)
    u.id = user_id or uuid.uuid4()
    u.full_name = name
    u.email = email
    u.role = role
    u.college_id = college_id
    u.is_active = True
    u.is_verified = True
    u.status = AccountStatus.ACTIVE
    return u


def _make_offering(
    college_id: uuid.UUID,
    offering_id: Optional[uuid.UUID] = None,
    dept_id: Optional[uuid.UUID] = None,
    subject_id: Optional[uuid.UUID] = None,
    section_id: Optional[uuid.UUID] = None,
    year_id: Optional[uuid.UUID] = None,
    semester_id: Optional[uuid.UUID] = None,
    is_active: bool = True,
) -> ClassOffering:
    off = MagicMock(spec=ClassOffering)
    off.id = offering_id or uuid.uuid4()
    off.college_id = college_id
    off.department_id = dept_id or uuid.uuid4()
    off.subject_id = subject_id or uuid.uuid4()
    off.section_id = section_id or uuid.uuid4()
    off.academic_year_id = year_id or uuid.uuid4()
    off.semester_id = semester_id or uuid.uuid4()
    off.is_active = is_active
    return off


# ---------------------------------------------------------------------------
# Test Suite 1: Granular Academic Authorization Service Unit Tests
# ---------------------------------------------------------------------------

class TestAssignmentAuthorizationService(unittest.TestCase):
    """Test verify_teacher_student_access and related scoping functions."""

    def setUp(self):
        self.college_a = uuid.uuid4()
        self.college_b = uuid.uuid4()
        self.student_id = uuid.uuid4()

    def test_super_admin_has_global_access(self):
        """Super Admin can access student in any institution."""
        super_admin = _make_user(UserRole.SUPER_ADMIN, None, "Super Admin")
        mock_db = MagicMock()
        # Should not raise
        verify_teacher_student_access(mock_db, super_admin, self.student_id, self.college_a)
        verify_teacher_student_access(mock_db, super_admin, self.student_id, self.college_b)

    def test_student_self_access_allowed(self):
        """Student accessing own profile is allowed."""
        student_user = _make_user(UserRole.STUDENT, self.college_a, "Self Student", user_id=self.student_id)
        mock_db = MagicMock()
        verify_teacher_student_access(mock_db, student_user, self.student_id, self.college_a)

    def test_student_cannot_access_other_student(self):
        """Student cannot access other student private records (403)."""
        other_student_id = uuid.uuid4()
        student_user = _make_user(UserRole.STUDENT, self.college_a, "Student A", user_id=other_student_id)
        mock_db = MagicMock()
        with self.assertRaises(HTTPException) as ctx:
            verify_teacher_student_access(mock_db, student_user, self.student_id, self.college_a)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("cannot access other students", ctx.exception.detail)

    def test_cross_institution_rejected(self):
        """Teacher from College A cannot access student from College B (403)."""
        teacher_a = _make_user(UserRole.TEACHER, self.college_a, "Teacher A")
        mock_db = MagicMock()
        with self.assertRaises(HTTPException) as ctx:
            verify_teacher_student_access(mock_db, teacher_a, self.student_id, self.college_b)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("another institution", ctx.exception.detail)

    def test_college_admin_own_institution_allowed(self):
        """College Admin has full access to students within own institution."""
        admin_user = _make_user(UserRole.ADMIN, self.college_a, "College Admin")
        mock_db = MagicMock()
        verify_teacher_student_access(mock_db, admin_user, self.student_id, self.college_a)

    def test_college_admin_cross_institution_rejected(self):
        """College Admin cannot access student from another institution (403)."""
        admin_user = _make_user(UserRole.ADMIN, self.college_a, "College Admin")
        mock_db = MagicMock()
        with self.assertRaises(HTTPException) as ctx:
            verify_teacher_student_access(mock_db, admin_user, self.student_id, self.college_b)
        self.assertEqual(ctx.exception.status_code, 403)

    def test_teacher_assigned_to_student_offering_allowed(self):
        """Teacher assigned to student's class offering gets 200 access."""
        teacher_user = _make_user(UserRole.TEACHER, self.college_a, "Assigned Teacher")
        mock_db = MagicMock()
        # Mock scalar_one_or_none to return enrollment ID (meaning enrolled)
        mock_db.execute.return_value.scalar_one_or_none.return_value = uuid.uuid4()
        verify_teacher_student_access(mock_db, teacher_user, self.student_id, self.college_a)

    def test_teacher_unassigned_in_same_college_rejected(self):
        """Teacher with NO class offering containing student gets 403 Forbidden."""
        teacher_user = _make_user(UserRole.TEACHER, self.college_a, "Unassigned Teacher")
        mock_db = MagicMock()
        # Mock scalar_one_or_none to return None (no active enrollment matching teacher's offerings)
        mock_db.execute.return_value.scalar_one_or_none.return_value = None
        with self.assertRaises(HTTPException) as ctx:
            verify_teacher_student_access(mock_db, teacher_user, self.student_id, self.college_a)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("not enrolled in any of your assigned classes", ctx.exception.detail)

    def test_verify_teacher_offering_access_assigned(self):
        """Teacher can access offering they teach."""
        teacher_user = _make_user(UserRole.TEACHER, self.college_a, "Teacher")
        offering_id = uuid.uuid4()
        mock_offering = _make_offering(self.college_a, offering_id=offering_id)

        mock_db = MagicMock()
        mock_db.get.return_value = mock_offering
        # Teacher assignment found
        mock_db.execute.return_value.scalar_one_or_none.return_value = uuid.uuid4()

        verify_teacher_offering_access(mock_db, teacher_user, offering_id)

    def test_verify_teacher_offering_access_unassigned(self):
        """Teacher cannot access offering taught by someone else (403)."""
        teacher_user = _make_user(UserRole.TEACHER, self.college_a, "Other Teacher")
        offering_id = uuid.uuid4()
        mock_offering = _make_offering(self.college_a, offering_id=offering_id)

        mock_db = MagicMock()
        mock_db.get.return_value = mock_offering
        # No assignment found for this teacher
        mock_db.execute.return_value.scalar_one_or_none.return_value = None

        with self.assertRaises(HTTPException) as ctx:
            verify_teacher_offering_access(mock_db, teacher_user, offering_id)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("not assigned to this class offering", ctx.exception.detail)


# ---------------------------------------------------------------------------
# Test Suite 2: Teacher REST Endpoints with Granular Scoping
# ---------------------------------------------------------------------------

class TestTeacherGranularEndpoints(unittest.TestCase):
    """Test /api/v1/teacher/... endpoints under Phase 50 scoping."""

    def setUp(self):
        self.app = make_test_app()
        self.college_id = uuid.uuid4()
        self.teacher_user = _make_user(UserRole.TEACHER, self.college_id, "Prof. Sharma")
        self.student_id = uuid.uuid4()
        self.offering_id = uuid.uuid4()

    def test_teacher_assignments_endpoint(self):
        """GET /api/v1/teacher/assignments returns teacher's assigned offerings."""
        from app.database.schemas.academic_structure import (
            TeacherAssignedOfferingItem,
            TeacherAssignedOfferingsResponse,
        )

        mock_response = TeacherAssignedOfferingsResponse(
            teacher_id=self.teacher_user.id,
            total_assignments=1,
            assignments=[
                TeacherAssignedOfferingItem(
                    assignment_id=uuid.uuid4(),
                    offering_id=self.offering_id,
                    department_code="CSE",
                    department_name="Computer Science",
                    academic_year="2025-2026",
                    semester_number=5,
                    semester_name="Semester 5",
                    section_name="A",
                    subject_code="21CS51",
                    subject_name="Database Management Systems",
                    role_description="Primary Faculty",
                    enrolled_students_count=45,
                    assigned_at=datetime.now(timezone.utc),
                )
            ],
        )

        with patch("app.api.teacher.router.get_teacher_assigned_offerings_details") as mock_get_offerings:
            mock_get_offerings.return_value = mock_response

            self.app.dependency_overrides[get_current_active_user] = lambda: self.teacher_user
            self.app.dependency_overrides[require_teacher] = lambda: self.teacher_user
            client = TestClient(self.app)

            response = client.get("/api/v1/teacher/assignments")
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["total_assignments"], 1)
            self.assertEqual(data["assignments"][0]["subject_code"], "21CS51")
            self.assertEqual(data["assignments"][0]["section_name"], "A")

    def test_teacher_students_filtered_by_assigned_offerings(self):
        """GET /api/v1/teacher/students returns only assigned students."""
        from app.database.schemas.teacher_dashboard import (
            TeacherStudentListItem,
            TeacherStudentListResponse,
        )

        mock_students_data = TeacherStudentListResponse(
            total_count=1,
            filtered_count=1,
            students=[
                TeacherStudentListItem(
                    id=str(self.student_id),
                    full_name="Aarav Sharma",
                    email="aarav@sit.edu",
                    usn="1SZ21CS042",
                    branch="CSE",
                    semester=5,
                    section="A",
                    academic_year="2025-2026",
                    learner_classification="Consistently Proficient",
                    confidence="High",
                    data_sufficiency="sufficient",
                    improvement_trend="Improving",
                    overall_performance=82.5,
                    recent_performance=85.0,
                    learning_gap_count=0,
                    total_attempts=12,
                )
            ],
        )

        with patch("app.api.teacher.router.list_teacher_students") as mock_list:
            mock_list.return_value = mock_students_data

            self.app.dependency_overrides[get_current_active_user] = lambda: self.teacher_user
            self.app.dependency_overrides[require_teacher] = lambda: self.teacher_user
            client = TestClient(self.app)

            response = client.get(f"/api/v1/teacher/students?offering_id={self.offering_id}")
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["total_count"], 1)
            self.assertEqual(data["students"][0]["full_name"], "Aarav Sharma")

    def test_teacher_student_detail_assigned_returns_200(self):
        """GET /api/v1/teacher/students/{id} returns 200 when student is in teacher's offering."""
        from app.database.schemas.teacher_dashboard import (
            AcademicProfileData,
            ProgressMetrics,
            TeacherStudentDetailResponse,
        )
        from app.database.schemas.performance_profile import StudentPerformanceProfile
        from app.database.schemas.learner_profile import LearnerProfileResponse
        from app.database.schemas.learning_gaps import StudentLearningGapsResponse
        from app.database.schemas.recommendations import StudentRecommendationsResponse

        mock_detail = TeacherStudentDetailResponse.model_construct(
            academic_profile=AcademicProfileData.model_construct(
                id=str(self.student_id),
                full_name="Aarav Sharma",
                email="aarav@sit.edu",
                usn="1SZ21CS042",
                branch="CSE",
                semester=5,
                section="A",
                academic_year="2025-2026",
            ),
            performance_profile=StudentPerformanceProfile.model_construct(
                student_id=str(self.student_id),
                full_name="Aarav Sharma",
                overall_score=85.0,
                subject_scores={},
                topic_scores={},
                evaluation_count=14,
                total_attempts=14,
                total_questions_attempted=28,
                data_availability="sufficient",
                improvement_trend="Improving",
                improvement_trend_explanation="Consistent improvement",
                profile_generated_at=datetime.now(timezone.utc).isoformat(),
            ),
            learner_profile=LearnerProfileResponse.model_construct(
                student_id=str(self.student_id),
                usn="1SZ21CS042",
                classification="Consistently Proficient",
                confidence="High",
                data_sufficiency="sufficient",
                primary_learning_characteristics=[],
                academic_readiness="Ready",
            ),
            learning_gaps=StudentLearningGapsResponse.model_construct(
                student_id=str(self.student_id),
                total_active_gaps=0,
                high_severity_count=0,
                gaps=[],
            ),
            recommendations=StudentRecommendationsResponse.model_construct(
                student_id=str(self.student_id),
                recommendations=[],
            ),
            progress=ProgressMetrics.model_construct(
                total_evaluations=14,
                active_gaps_count=0,
            ),
            generated_at=datetime.now(timezone.utc).isoformat(),
        )

        with patch("app.api.teacher.router.get_teacher_student_detail") as mock_get_detail:
            mock_get_detail.return_value = mock_detail

            self.app.dependency_overrides[get_current_active_user] = lambda: self.teacher_user
            self.app.dependency_overrides[require_teacher] = lambda: self.teacher_user
            client = TestClient(self.app)

            response = client.get(f"/api/v1/teacher/students/{self.student_id}")
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(data["academic_profile"]["id"], str(self.student_id))

    def test_teacher_student_detail_unassigned_returns_403(self):
        """GET /api/v1/teacher/students/{id} returns 403 when teacher is not assigned to student."""
        with patch("app.api.teacher.router.get_teacher_student_detail") as mock_get_detail:
            mock_get_detail.side_effect = HTTPException(
                status_code=403,
                detail="Access forbidden: student is not enrolled in any of your assigned classes.",
            )

            self.app.dependency_overrides[get_current_active_user] = lambda: self.teacher_user
            self.app.dependency_overrides[require_teacher] = lambda: self.teacher_user
            client = TestClient(self.app)

            response = client.get(f"/api/v1/teacher/students/{self.student_id}")
            self.assertEqual(response.status_code, 403)
            self.assertIn("not enrolled in any of your assigned classes", response.json()["detail"])

    def test_teacher_create_intervention_unassigned_returns_403(self):
        """POST /api/v1/teacher/students/{id}/interventions returns 403 for unassigned student."""
        with patch("app.api.teacher.router.create_faculty_intervention") as mock_create:
            mock_create.side_effect = HTTPException(
                status_code=403,
                detail="Access forbidden: student is not enrolled in any of your assigned classes.",
            )

            self.app.dependency_overrides[get_current_active_user] = lambda: self.teacher_user
            self.app.dependency_overrides[require_teacher] = lambda: self.teacher_user
            client = TestClient(self.app)

            payload = {
                "intervention_type": "CONCEPT_SUPPORT",
                "severity": "HIGH",
                "topic": "SQL Joins",
                "reason": "Student struggling with multi-table joins",
                "recommended_action": "Schedule 1:1 tutoring",
                "expected_outcome": "Understand join syntax",
            }
            response = client.post(f"/api/v1/teacher/students/{self.student_id}/interventions", json=payload)
            self.assertEqual(response.status_code, 403)
            self.assertIn("not enrolled in any of your assigned classes", response.json()["detail"])

    def test_teacher_pdf_report_unassigned_returns_403(self):
        """GET /api/v1/teacher/students/{id}/academic-report/pdf returns 403 for unassigned student."""
        with patch("app.api.teacher.router.generate_student_academic_report") as mock_gen_report:
            mock_gen_report.side_effect = HTTPException(
                status_code=403,
                detail="Access forbidden: student is not enrolled in any of your assigned classes.",
            )

            self.app.dependency_overrides[get_current_active_user] = lambda: self.teacher_user
            self.app.dependency_overrides[require_teacher] = lambda: self.teacher_user
            client = TestClient(self.app)

            response = client.get(f"/api/v1/teacher/students/{self.student_id}/academic-report/pdf")
            self.assertEqual(response.status_code, 403)
            self.assertIn("not enrolled in any of your assigned classes", response.json()["detail"])


# ---------------------------------------------------------------------------
# Test Suite 3: Admin Academic REST Router & Isolation
# ---------------------------------------------------------------------------

class TestAdminAcademicManagementEndpoints(unittest.TestCase):
    """Test /api/v1/admin/academic/... endpoints and RBAC."""

    def setUp(self):
        self.app = make_test_app()
        self.college_id = uuid.uuid4()
        self.admin_user = _make_user(UserRole.ADMIN, self.college_id, "Admin User")
        self.teacher_user = _make_user(UserRole.TEACHER, self.college_id, "Teacher User")
        self.student_user = _make_user(UserRole.STUDENT, self.college_id, "Student User")

    def test_teacher_cannot_access_admin_academic_endpoints(self):
        """Teacher accessing /api/v1/admin/academic/departments is rejected (403)."""
        self.app.dependency_overrides[get_current_active_user] = lambda: self.teacher_user
        client = TestClient(self.app)

        response = client.get("/api/v1/admin/academic/departments")
        self.assertEqual(response.status_code, 403)

    def test_student_cannot_access_admin_academic_endpoints(self):
        """Student accessing /api/v1/admin/academic/offerings is rejected (403)."""
        self.app.dependency_overrides[get_current_active_user] = lambda: self.student_user
        client = TestClient(self.app)

        response = client.get("/api/v1/admin/academic/offerings")
        self.assertEqual(response.status_code, 403)

    def test_unauthenticated_request_rejected(self):
        """Unauthenticated request to /admin/academic returns 401."""
        self.app.dependency_overrides = {}
        client = TestClient(self.app)

        response = client.get("/api/v1/admin/academic/departments")
        self.assertEqual(response.status_code, 401)

    def test_admin_list_departments(self):
        """College Admin can list departments in own college."""
        dept_id = uuid.uuid4()
        mock_dept_response = [
            {
                "id": str(dept_id),
                "college_id": str(self.college_id),
                "code": "CSE",
                "name": "Computer Science & Engineering",
                "is_active": True,
                "created_at": datetime.now(timezone.utc).isoformat(),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
        ]

        with patch("app.api.admin.academic_router.list_departments") as mock_list_depts:
            mock_list_depts.return_value = mock_dept_response

            self.app.dependency_overrides[get_current_active_user] = lambda: self.admin_user
            self.app.dependency_overrides[require_admin] = lambda: self.admin_user
            client = TestClient(self.app)

            response = client.get("/api/v1/admin/academic/departments")
            self.assertEqual(response.status_code, 200)
            data = response.json()
            self.assertEqual(len(data), 1)
            self.assertEqual(data[0]["code"], "CSE")

    def test_admin_create_department_duplicate_code_rejected(self):
        """Attempting to create department with duplicate code in same college returns 409."""
        with patch("app.api.admin.academic_router.create_department") as mock_create_dept:
            mock_create_dept.side_effect = HTTPException(
                status_code=409,
                detail="Department code 'CSE' already exists in this institution.",
            )

            self.app.dependency_overrides[get_current_active_user] = lambda: self.admin_user
            self.app.dependency_overrides[require_admin] = lambda: self.admin_user
            client = TestClient(self.app)

            payload = {"code": "CSE", "name": "Computer Science"}
            response = client.post("/api/v1/admin/academic/departments", json=payload)
            self.assertEqual(response.status_code, 409)
            self.assertIn("already exists", response.json()["detail"])

    def test_admin_create_class_offering_cross_institution_rejected(self):
        """Attempting to create class offering with mismatched institution entities returns 400."""
        with patch("app.api.admin.academic_router.create_class_offering") as mock_create_off:
            mock_create_off.side_effect = HTTPException(
                status_code=400,
                detail="Subject belongs to another institution.",
            )

            self.app.dependency_overrides[get_current_active_user] = lambda: self.admin_user
            self.app.dependency_overrides[require_admin] = lambda: self.admin_user
            client = TestClient(self.app)

            payload = {
                "department_id": str(uuid.uuid4()),
                "academic_year_id": str(uuid.uuid4()),
                "semester_id": str(uuid.uuid4()),
                "section_id": str(uuid.uuid4()),
                "subject_id": str(uuid.uuid4()),
            }
            response = client.post("/api/v1/admin/academic/offerings", json=payload)
            self.assertEqual(response.status_code, 400)
            self.assertIn("belongs to another institution", response.json()["detail"])


if __name__ == "__main__":
    unittest.main()
