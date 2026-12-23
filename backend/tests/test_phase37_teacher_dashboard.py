"""
tests/test_phase37_teacher_dashboard.py
-----------------------------------------
Phase 37 — Faculty & Teacher Intelligence Dashboard Test Suite.

Comprehensive verification of:
  1.  Teacher can view own institution dashboard summary
  2.  Teacher dashboard is strictly scoped to own institution
  3.  Teacher can list own institution students
  4.  Teacher cannot list another institution's students
  5.  Teacher can view same-institution student 360 detail
  6.  Teacher cannot view cross-institution student detail (403)
  7.  Teacher cannot bypass authorization using arbitrary student ID (403)
  8.  Teacher cannot access student authentication/private secrets
  9.  Institution admin can view own institution dashboard
  10. Institution admin cannot view another institution's student (403)
  11. Super admin can access student detail
  12. Student cannot access teacher dashboard endpoints (403)
  13. Unauthenticated access is rejected (401)
  14. Search is strictly institution-scoped
  15. Filters remain strictly institution-scoped
  16. Aggregates do not include another institution's students
  17. Insufficient-data students handled correctly without misleading zeros
"""

from __future__ import annotations

import unittest
import uuid
from datetime import datetime, timezone
from typing import Any
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.auth.dependencies import get_current_active_user, require_teacher
from app.api.teacher.router import router as teacher_router
from app.core.roles import AccountStatus, UserRole
from app.database.database import get_db
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User


# ---------------------------------------------------------------------------
# Test App Setup
# ---------------------------------------------------------------------------

def make_test_app() -> FastAPI:
    app = FastAPI()
    app.include_router(teacher_router, prefix="/api/v1")
    return app


def _make_institution(name: str = "College A", code: str = "CA") -> Institution:
    inst = MagicMock(spec=Institution)
    inst.id = uuid.uuid4()
    inst.name = name
    inst.code = code
    inst.is_active = True
    return inst


def _make_student(
    name: str = "Student One",
    college_id: uuid.UUID | None = None,
    usn: str = "1CA21CS001",
    branch: str = "CSE",
    semester: int = 6,
) -> User:
    u = MagicMock(spec=User)
    u.id = uuid.uuid4()
    u.full_name = name
    u.email = f"{name.lower().replace(' ', '_')}@test.com"
    u.role = UserRole.STUDENT
    u.college_id = college_id
    u.is_active = True
    u.is_verified = True
    u.status = AccountStatus.ACTIVE
    u.hashed_password = "hashed_secret_password_123"
    u.verification_token = "secret_verification_token"
    u.reset_token = "secret_reset_token"

    sp = MagicMock(spec=StudentProfile)
    sp.usn = usn
    sp.branch = branch
    sp.semester = semester
    sp.section = "A"
    sp.academic_year = "2021-2025"
    u.student_profile = sp
    u.institution = None
    u.evaluation_attempts = []
    return u


def _make_teacher(
    college_id: uuid.UUID | None = None,
    name: str = "Teacher A",
) -> User:
    u = MagicMock(spec=User)
    u.id = uuid.uuid4()
    u.full_name = name
    u.email = f"{name.lower().replace(' ', '_')}@test.com"
    u.role = UserRole.TEACHER
    u.college_id = college_id
    u.is_active = True
    u.is_verified = True
    u.status = AccountStatus.ACTIVE
    u.student_profile = None
    u.teacher_profile = MagicMock()
    u.institution = None
    return u


def _make_admin(
    college_id: uuid.UUID | None = None,
    name: str = "Admin A",
) -> User:
    u = MagicMock(spec=User)
    u.id = uuid.uuid4()
    u.full_name = name
    u.email = f"{name.lower().replace(' ', '_')}@test.com"
    u.role = UserRole.ADMIN
    u.college_id = college_id
    u.is_active = True
    u.is_verified = True
    u.status = AccountStatus.ACTIVE
    u.student_profile = None
    u.institution = None
    return u


def _make_super_admin() -> User:
    u = MagicMock(spec=User)
    u.id = uuid.uuid4()
    u.full_name = "Super Admin"
    u.email = "superadmin@eduvision.ai"
    u.role = UserRole.SUPER_ADMIN
    u.college_id = None
    u.is_active = True
    u.is_verified = True
    u.status = AccountStatus.ACTIVE
    u.student_profile = None
    u.institution = None
    return u


def _make_attempt(
    student_id: uuid.UUID,
    college_id: uuid.UUID | None,
    score_pct: float = 75.0,
    topic: str = "Morphology",
    subject: str = "Image Processing",
    created_at: datetime | None = None,
) -> EvaluationAttempt:
    att = MagicMock(spec=EvaluationAttempt)
    att.id = uuid.uuid4()
    att.student_id = student_id
    att.college_id = college_id
    att.estimated_marks = int(score_pct / 10)
    att.maximum_marks = 10
    att.score_percentage = score_pct
    att.evaluation_status = "evaluated"
    now = created_at or datetime.now(timezone.utc)
    att.created_at = now
    att.submitted_at = now
    att.subject = subject
    att.topic = topic
    att.module = "Module 1"
    att.evaluation_result = {
        "score_percentage": score_pct,
        "estimated_marks": int(score_pct / 10),
        "maximum_marks": 10,
        "topic": topic,
        "module": 1,
        "subject": subject,
        "scheme_alignment_score": score_pct,
        "answer_quality_score": score_pct,
        "key_points_covered": ["Covered erosion definition", "Covered structuring element"],
        "key_points_missing": [],
        "deductions": [],
    }
    return att


# ---------------------------------------------------------------------------
# Test Suite
# ---------------------------------------------------------------------------

class TestPhase37TeacherDashboard(unittest.TestCase):

    def setUp(self):
        self.app = make_test_app()
        self.client = TestClient(self.app, raise_server_exceptions=False)
        self.mock_db = MagicMock()

        self.inst_a = _make_institution("Arya Institute", "AI")
        self.inst_b = _make_institution("Bharath College", "BC")

        self.teacher_a = _make_teacher(college_id=self.inst_a.id, name="Prof Arya")
        self.teacher_a.institution = self.inst_a
        self.teacher_b = _make_teacher(college_id=self.inst_b.id, name="Prof Bharath")
        self.teacher_b.institution = self.inst_b

        self.admin_a = _make_admin(college_id=self.inst_a.id, name="Admin Arya")
        self.admin_a.institution = self.inst_a
        self.admin_b = _make_admin(college_id=self.inst_b.id, name="Admin Bharath")
        self.admin_b.institution = self.inst_b

        self.super_admin = _make_super_admin()

        self.student_a1 = _make_student("Student A1", self.inst_a.id, "1AI21CS001", "CSE", 6)
        self.student_a1.institution = self.inst_a

        self.student_a2 = _make_student("Student A2", self.inst_a.id, "1AI21CS002", "ISE", 6)
        self.student_a2.institution = self.inst_a

        self.student_b1 = _make_student("Student B1", self.inst_b.id, "1BC21EC001", "ECE", 4)
        self.student_b1.institution = self.inst_b

        # Phase 50: Default teacher_a assignment scope covers Institution A students only
        self._assign_patcher = patch(
            "app.api.teacher.service.get_teacher_assigned_student_ids",
            side_effect=lambda db, user: (
                {self.student_a1.id, self.student_a2.id}
                if user.id == self.teacher_a.id
                else set()
            ),
        )
        self._assign_patcher.start()

    def tearDown(self):
        self._assign_patcher.stop()

    def _setup_dependencies(self, current_user: User | None):
        def _get_db():
            yield self.mock_db

        self.app.dependency_overrides[get_db] = _get_db

        if current_user is not None:
            self.app.dependency_overrides[get_current_active_user] = lambda: current_user
            self.app.dependency_overrides[require_teacher] = lambda: current_user
        else:
            self.app.dependency_overrides.pop(get_current_active_user, None)
            self.app.dependency_overrides.pop(require_teacher, None)

    # 1. Teacher can view own institution dashboard summary
    @patch("app.api.teacher.service.list_students_by_college")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.teacher.service.get_attempts_for_student")
    def test_01_teacher_can_view_own_institution_dashboard(
        self, mock_ta, mock_ra, mock_ga, mock_pa, mock_list_students
    ):
        self._setup_dependencies(self.teacher_a)

        att1 = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=85.0)
        att2 = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=80.0)
        att3 = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=82.0)
        self.student_a1.evaluation_attempts = [att1, att2, att3]

        att_low = _make_attempt(self.student_a2.id, self.inst_a.id, score_pct=35.0)
        self.student_a2.evaluation_attempts = [att_low]

        mock_list_students.return_value = [self.student_a1, self.student_a2]

        def _attempts_side_effect(db, sid, *args, **kwargs):
            if sid == self.student_a1.id:
                return [att1, att2, att3]
            return [att_low]

        mock_pa.side_effect = _attempts_side_effect
        mock_ga.side_effect = _attempts_side_effect
        mock_ra.side_effect = _attempts_side_effect
        mock_ta.side_effect = _attempts_side_effect

        res = self.client.get("/api/v1/teacher/dashboard/summary")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["institution_id"], str(self.inst_a.id))
        self.assertEqual(data["institution_name"], self.inst_a.name)
        self.assertEqual(data["total_students"], 2)
        self.assertIn("learner_distribution", data)
        self.assertIn("learning_gaps_distribution", data)
        self.assertIn("performance_trends", data)
        self.assertIn("students_needing_attention", data)
        self.assertIn("high_performing_students", data)

    # 2. Teacher cannot view another institution dashboard
    @patch("app.api.teacher.service.list_students_by_college")
    @patch("app.api.students.performance_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.gap_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.recommendation_service.get_attempts_for_student", return_value=[])
    @patch("app.api.teacher.service.get_attempts_for_student", return_value=[])
    def test_02_teacher_cannot_view_another_institution_dashboard(
        self, mock_ta, mock_ra, mock_ga, mock_pa, mock_list_students
    ):
        self._setup_dependencies(self.teacher_a)
        mock_list_students.return_value = [self.student_a1]

        res = self.client.get("/api/v1/teacher/dashboard/summary")
        self.assertEqual(res.status_code, 200)
        mock_list_students.assert_called_once()
        call_args = mock_list_students.call_args[0]
        # Query is strictly scoped to teacher_a.college_id
        self.assertEqual(call_args[1], self.teacher_a.college_id)

    # 3. Teacher can list own institution students
    @patch("app.api.teacher.service.list_students_by_college")
    @patch("app.api.students.performance_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.gap_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.recommendation_service.get_attempts_for_student", return_value=[])
    @patch("app.api.teacher.service.get_attempts_for_student", return_value=[])
    def test_03_teacher_can_list_own_institution_students(
        self, mock_ta, mock_ra, mock_ga, mock_pa, mock_list_students
    ):
        self._setup_dependencies(self.teacher_a)
        mock_list_students.return_value = [self.student_a1, self.student_a2]

        res = self.client.get("/api/v1/teacher/students")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total_count"], 2)
        student_ids = [s["id"] for s in data["students"]]
        self.assertIn(str(self.student_a1.id), student_ids)
        self.assertIn(str(self.student_a2.id), student_ids)

    # 4. Teacher cannot list another institution students
    @patch("app.api.teacher.service.list_students_by_college")
    @patch("app.api.students.performance_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.gap_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.recommendation_service.get_attempts_for_student", return_value=[])
    @patch("app.api.teacher.service.get_attempts_for_student", return_value=[])
    def test_04_teacher_cannot_list_another_institution_students(
        self, mock_ta, mock_ra, mock_ga, mock_pa, mock_list_students
    ):
        self._setup_dependencies(self.teacher_a)
        mock_list_students.return_value = [self.student_a1]

        res = self.client.get("/api/v1/teacher/students")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        student_ids = [s["id"] for s in data["students"]]
        self.assertNotIn(str(self.student_b1.id), student_ids)

    # 5. Teacher can view same-institution student detail
    @patch("app.api.teacher.service.get_student_by_user_id")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.teacher.service.get_attempts_for_student")
    def test_05_teacher_can_view_same_institution_student_detail(
        self, mock_ta, mock_ra, mock_ga, mock_pa, mock_get_student
    ):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        att = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=85.0)
        mock_pa.return_value = [att]
        mock_ga.return_value = [att]
        mock_ra.return_value = [att]
        mock_ta.return_value = [att]

        res = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["academic_profile"]["id"], str(self.student_a1.id))
        self.assertEqual(data["academic_profile"]["full_name"], self.student_a1.full_name)
        self.assertIn("progress", data)
        self.assertIn("performance_profile", data)
        self.assertIn("learner_profile", data)
        self.assertIn("learning_gaps", data)
        self.assertIn("recommendations", data)

    # 6. Teacher cannot view cross-institution student detail (403)
    @patch("app.api.teacher.service.get_student_by_user_id")
    def test_06_teacher_cannot_view_cross_institution_student_detail(
        self, mock_get_student
    ):
        self._setup_dependencies(self.teacher_a)
        # student_b1 has college_id = self.inst_b.id
        mock_get_student.return_value = self.student_b1

        res = self.client.get(f"/api/v1/teacher/students/{self.student_b1.id}")
        self.assertEqual(res.status_code, 403)
        self.assertIn("another institution", res.json()["detail"].lower())

    # 7. Teacher cannot bypass authorization using arbitrary student ID (403)
    @patch("app.api.teacher.service.get_student_by_user_id")
    def test_07_teacher_cannot_bypass_authorization_using_student_id(
        self, mock_get_student
    ):
        self._setup_dependencies(self.teacher_a)
        arbitrary_cross_college_student = _make_student("Victim", self.inst_b.id)
        mock_get_student.return_value = arbitrary_cross_college_student

        res = self.client.get(f"/api/v1/teacher/students/{arbitrary_cross_college_student.id}")
        self.assertEqual(res.status_code, 403)

    # 8. Teacher cannot access student authentication/private secrets
    @patch("app.api.teacher.service.get_student_by_user_id")
    @patch("app.api.students.performance_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.gap_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.recommendation_service.get_attempts_for_student", return_value=[])
    @patch("app.api.teacher.service.get_attempts_for_student", return_value=[])
    def test_08_teacher_cannot_access_student_authentication_secrets(
        self, mock_ta, mock_ra, mock_ga, mock_pa, mock_get_student
    ):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        res = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}")
        self.assertEqual(res.status_code, 200)
        data = res.json()

        raw_text = res.text
        self.assertNotIn("hashed_secret_password_123", raw_text)
        self.assertNotIn("secret_verification_token", raw_text)
        self.assertNotIn("secret_reset_token", raw_text)
        self.assertNotIn("hashed_password", data["academic_profile"])
        self.assertNotIn("verification_token", data["academic_profile"])

    # 9. Institution admin can view own institution
    @patch("app.api.teacher.service.list_students_by_college")
    @patch("app.api.students.performance_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.gap_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.recommendation_service.get_attempts_for_student", return_value=[])
    @patch("app.api.teacher.service.get_attempts_for_student", return_value=[])
    def test_09_institution_admin_can_view_own_institution(
        self, mock_ta, mock_ra, mock_ga, mock_pa, mock_list_students
    ):
        self._setup_dependencies(self.admin_a)
        mock_list_students.return_value = [self.student_a1]

        res = self.client.get("/api/v1/teacher/dashboard/summary")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["institution_id"], str(self.inst_a.id))

    # 10. Institution admin cannot view another institution
    @patch("app.api.teacher.service.get_student_by_user_id")
    def test_10_institution_admin_cannot_view_another_institution(
        self, mock_get_student
    ):
        self._setup_dependencies(self.admin_a)
        mock_get_student.return_value = self.student_b1

        res = self.client.get(f"/api/v1/teacher/students/{self.student_b1.id}")
        self.assertEqual(res.status_code, 403)

    # 11. Super admin can access student detail
    @patch("app.api.teacher.service.get_student_by_user_id")
    @patch("app.api.students.performance_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.gap_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.recommendation_service.get_attempts_for_student", return_value=[])
    @patch("app.api.teacher.service.get_attempts_for_student", return_value=[])
    def test_11_super_admin_can_access_student_detail(
        self, mock_ta, mock_ra, mock_ga, mock_pa, mock_get_student
    ):
        self._setup_dependencies(self.super_admin)
        mock_get_student.return_value = self.student_a1

        res = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["academic_profile"]["id"], str(self.student_a1.id))

    # 12. Student cannot access teacher dashboard endpoints (403)
    def test_12_student_cannot_access_teacher_dashboard_endpoints(self):
        app_student = make_test_app()
        app_student.dependency_overrides[require_teacher] = lambda: (_ for _ in ()).throw(
            __import__("fastapi").HTTPException(status_code=403, detail="Faculty privileges required")
        )
        client = TestClient(app_student, raise_server_exceptions=False)

        res_sum = client.get("/api/v1/teacher/dashboard/summary")
        self.assertEqual(res_sum.status_code, 403)

        res_list = client.get("/api/v1/teacher/students")
        self.assertEqual(res_list.status_code, 403)

        res_detail = client.get(f"/api/v1/teacher/students/{self.student_a1.id}")
        self.assertEqual(res_detail.status_code, 403)

    # 13. Unauthenticated access is rejected (401/403)
    def test_13_unauthenticated_access_is_rejected(self):
        self._setup_dependencies(None)
        res = self.client.get("/api/v1/teacher/dashboard/summary")
        self.assertIn(res.status_code, [401, 403])

    # 14. Search is strictly institution-scoped
    @patch("app.api.teacher.service.list_students_by_college")
    @patch("app.api.students.performance_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.gap_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.recommendation_service.get_attempts_for_student", return_value=[])
    @patch("app.api.teacher.service.get_attempts_for_student", return_value=[])
    def test_14_search_is_strictly_institution_scoped(
        self, mock_ta, mock_ra, mock_ga, mock_pa, mock_list_students
    ):
        self._setup_dependencies(self.teacher_a)
        mock_list_students.return_value = [self.student_a1, self.student_a2]

        # Search for Student B1's USN (not in institution A)
        res = self.client.get("/api/v1/teacher/students?search=1BC21EC001")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["filtered_count"], 0)
        self.assertEqual(len(data["students"]), 0)

        # Search for Student A1's USN (in institution A)
        res2 = self.client.get("/api/v1/teacher/students?search=1AI21CS001")
        self.assertEqual(res2.status_code, 200)
        data2 = res2.json()
        self.assertEqual(data2["filtered_count"], 1)
        self.assertEqual(data2["students"][0]["id"], str(self.student_a1.id))

    # 15. Filters remain strictly institution-scoped
    @patch("app.api.teacher.service.list_students_by_college")
    @patch("app.api.students.performance_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.gap_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.recommendation_service.get_attempts_for_student", return_value=[])
    @patch("app.api.teacher.service.get_attempts_for_student", return_value=[])
    def test_15_filters_remain_strictly_institution_scoped(
        self, mock_ta, mock_ra, mock_ga, mock_pa, mock_list_students
    ):
        self._setup_dependencies(self.teacher_a)
        mock_list_students.return_value = [self.student_a1, self.student_a2]

        # Filter by branch=CSE
        res = self.client.get("/api/v1/teacher/students?branch=CSE")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["filtered_count"], 1)
        self.assertEqual(data["students"][0]["branch"], "CSE")

        # Filter by branch=ECE (which only student_b1 in other college has)
        res_ece = self.client.get("/api/v1/teacher/students?branch=ECE")
        self.assertEqual(res_ece.status_code, 200)
        self.assertEqual(res_ece.json()["filtered_count"], 0)

    # 16. Aggregates do not include another institution's students
    @patch("app.api.teacher.service.list_students_by_college")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.teacher.service.get_attempts_for_student")
    def test_16_aggregates_do_not_include_another_institution_students(
        self, mock_ta, mock_ra, mock_ga, mock_pa, mock_list_students
    ):
        self._setup_dependencies(self.teacher_a)

        att_a1 = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=80.0)
        mock_list_students.return_value = [self.student_a1]
        mock_pa.return_value = [att_a1]
        mock_ga.return_value = [att_a1]
        mock_ra.return_value = [att_a1]
        mock_ta.return_value = [att_a1]

        res = self.client.get("/api/v1/teacher/dashboard/summary")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total_students"], 1)
        self.assertEqual(data["institution_id"], str(self.inst_a.id))

    # 17. Insufficient-data students handled correctly without misleading zeros
    @patch("app.api.teacher.service.list_students_by_college")
    @patch("app.api.students.performance_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.gap_service.get_attempts_for_student", return_value=[])
    @patch("app.api.students.recommendation_service.get_attempts_for_student", return_value=[])
    @patch("app.api.teacher.service.get_attempts_for_student", return_value=[])
    def test_17_insufficient_data_students_handled_correctly(
        self, mock_ta, mock_ra, mock_ga, mock_pa, mock_list_students
    ):
        self._setup_dependencies(self.teacher_a)
        # Student A1 has zero attempts
        mock_list_students.return_value = [self.student_a1]

        res = self.client.get("/api/v1/teacher/dashboard/summary")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["total_students"], 1)
        self.assertEqual(data["students_with_sufficient_data"], 0)
        self.assertEqual(data["students_with_insufficient_data"], 1)
        self.assertEqual(data["learner_distribution"]["insufficient_data"], 1)
        self.assertEqual(data["learner_distribution"]["needs_improvement"], 0)


if __name__ == "__main__":
    unittest.main()
