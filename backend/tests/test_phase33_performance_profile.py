"""
tests/test_phase33_performance_profile.py
------------------------------------------

Phase 33 — Student Performance Intelligence Profile Test Suite.

12 test scenarios covering:
  1.  Student can retrieve own empty performance profile (no data)
  2.  Profile returns data_availability='none' with null metrics for new student
  3.  Student with one attempt gets limited profile
  4.  Student with multiple attempts gets full metrics
  5.  Improvement trend calculation correctness (improving/declining/stable)
  6.  Student cannot access another student's profile (403)
  7.  Student cannot access another institution's student profile (403)
  8.  Teacher can access a student in the same institution
  9.  Teacher cannot access student in different institution (403)
  10. Admin cannot access another institution's student (403)
  11. Super admin retains global access
  12. Unauthenticated access rejected (401)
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
from app.api.student.router import router as student_router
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
    app.include_router(student_router, prefix="/api/v1")
    return app


def _make_institution(name: str = "Sampoorna", code: str = "SZ") -> Institution:
    inst = MagicMock(spec=Institution)
    inst.id = uuid.uuid4()
    inst.name = name
    inst.code = code
    inst.is_active = True
    return inst


def _make_student(
    college_id: uuid.UUID | None = None,
    institution: Institution | None = None,
) -> User:
    u = MagicMock(spec=User)
    u.id = uuid.uuid4()
    u.full_name = "Test Student"
    u.email = f"student_{u.id}@test.com"
    u.role = UserRole.STUDENT
    u.college_id = college_id
    u.is_active = True
    u.is_verified = True
    u.status = AccountStatus.ACTIVE
    # Student profile
    sp = MagicMock(spec=StudentProfile)
    sp.usn = "12SZ23CI001"
    sp.branch = "CSE"
    sp.semester = 6
    sp.academic_year = "2023-2027"
    u.student_profile = sp
    u.institution = institution
    u.evaluation_attempts = []
    return u


def _make_teacher(college_id: uuid.UUID | None = None) -> User:
    u = MagicMock(spec=User)
    u.id = uuid.uuid4()
    u.full_name = "Test Teacher"
    u.email = f"teacher_{u.id}@test.com"
    u.role = UserRole.TEACHER
    u.college_id = college_id
    u.is_active = True
    u.is_verified = True
    u.status = AccountStatus.ACTIVE
    u.student_profile = None
    u.teacher_profile = MagicMock()
    u.institution = None
    return u


def _make_admin(college_id: uuid.UUID | None = None) -> User:
    u = MagicMock(spec=User)
    u.id = uuid.uuid4()
    u.full_name = "Test Admin"
    u.email = f"admin_{u.id}@test.com"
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
    estimated_marks: int = 7,
    maximum_marks: int = 10,
    score_pct: float = 70.0,
    topic: str = "Erosion",
    subject: str = "Computer Vision",
    module: str = "Module 5",
) -> EvaluationAttempt:
    a = MagicMock(spec=EvaluationAttempt)
    a.id = uuid.uuid4()
    a.student_id = student_id
    a.college_id = college_id
    a.question = f"Explain {topic}"
    a.maximum_marks = maximum_marks
    a.estimated_marks = estimated_marks
    a.score_percentage = score_pct
    a.subject = subject
    a.module = module
    a.topic = topic
    a.question_type = "explanation"
    a.evaluation = {"scheme_coverage": 0.75}
    a.feedback = {}
    a.attempt_source = "mock_single"
    a.submitted_at = datetime.now(timezone.utc)
    return a


# ---------------------------------------------------------------------------
# Test Suite
# ---------------------------------------------------------------------------

class TestPhase33PerformanceProfile(unittest.TestCase):
    """Phase 33 Security and Correctness Tests for the Performance Profile endpoint."""

    def setUp(self) -> None:
        self.college_sz_id = uuid.uuid4()
        self.college_xx_id = uuid.uuid4()

        self.college_sz = _make_institution("Sampoorna", "SZ")
        self.college_sz.id = self.college_sz_id

        self.college_xx = _make_institution("Other College", "XX")
        self.college_xx.id = self.college_xx_id

        self.student_sz = _make_student(
            college_id=self.college_sz_id,
            institution=self.college_sz,
        )
        self.student_xx = _make_student(
            college_id=self.college_xx_id,
            institution=self.college_xx,
        )
        self.teacher_sz = _make_teacher(college_id=self.college_sz_id)
        self.teacher_xx = _make_teacher(college_id=self.college_xx_id)
        self.admin_sz = _make_admin(college_id=self.college_sz_id)
        self.admin_xx = _make_admin(college_id=self.college_xx_id)
        self.super_admin = _make_super_admin()

        self.mock_db = MagicMock()

    def _make_client(self, current_user: User) -> TestClient:
        app = make_test_app()
        app.dependency_overrides[get_current_active_user] = lambda: current_user
        app.dependency_overrides[require_teacher] = lambda: current_user
        app.dependency_overrides[get_db] = lambda: self.mock_db
        return TestClient(app, raise_server_exceptions=False)

    # ── Test 1: Student retrieves own empty profile ───────────────────────────

    def test_1_student_can_retrieve_own_empty_profile(self) -> None:
        """Student with no attempts gets empty profile with null metrics."""
        from app.api.students.performance_service import build_performance_profile

        with patch(
            "app.api.students.performance_service.get_attempts_for_student",
            return_value=[],
        ):
            profile = build_performance_profile(
                db=self.mock_db,
                student_user=self.student_sz,
            )

        self.assertEqual(profile.data_availability, "none")
        self.assertEqual(profile.total_attempts, 0)
        self.assertIsNone(profile.overall_performance_score)
        self.assertIsNone(profile.average_mock_score)
        self.assertIsNone(profile.recent_performance_score)
        self.assertIsNone(profile.consistency_score)
        self.assertEqual(profile.improvement_trend, "insufficient_data")
        self.assertEqual(profile.topic_performance, [])
        self.assertEqual(profile.strong_areas, [])

    # ── Test 2: Profile for new student has no data and null metrics ──────────

    def test_2_profile_data_availability_none_for_new_student(self) -> None:
        """Profile must use data_availability='none' and not fabricate zeros."""
        from app.api.students.performance_service import build_performance_profile

        with patch(
            "app.api.students.performance_service.get_attempts_for_student",
            return_value=[],
        ):
            profile = build_performance_profile(
                db=self.mock_db,
                student_user=self.student_sz,
            )

        # Must never return fabricated zero metrics
        self.assertIsNone(profile.overall_performance_score)
        self.assertIsNone(profile.scheme_alignment_score)
        self.assertIsNone(profile.answer_quality_average)
        self.assertIsNone(profile.most_recent_attempt_at)

    # ── Test 3: Student with one attempt gets limited profile ─────────────────

    def test_3_student_with_one_attempt_gets_limited_profile(self) -> None:
        """Profile with 1 attempt shows limited availability and no trend."""
        from app.api.students.performance_service import build_performance_profile

        attempt = _make_attempt(
            student_id=self.student_sz.id,
            college_id=self.college_sz_id,
            estimated_marks=8,
            maximum_marks=10,
            score_pct=80.0,
            topic="Dilation",
        )

        with patch(
            "app.api.students.performance_service.get_attempts_for_student",
            return_value=[attempt],
        ):
            profile = build_performance_profile(
                db=self.mock_db,
                student_user=self.student_sz,
            )

        self.assertEqual(profile.data_availability, "limited")
        self.assertEqual(profile.total_attempts, 1)
        self.assertIsNotNone(profile.overall_performance_score)
        self.assertAlmostEqual(profile.overall_performance_score, 80.0, places=0)
        self.assertEqual(profile.improvement_trend, "insufficient_data")
        self.assertIsNone(profile.consistency_score)
        self.assertIsNotNone(profile.most_recent_attempt_at)

    # ── Test 4: Multiple attempts — all metrics populated ─────────────────────

    def test_4_multiple_attempts_produces_full_metrics(self) -> None:
        """3+ attempts should produce sufficient data availability and non-null metrics."""
        from app.api.students.performance_service import build_performance_profile

        now = datetime.now(timezone.utc)
        attempts = [
            _make_attempt(
                student_id=self.student_sz.id,
                college_id=self.college_sz_id,
                estimated_marks=5,
                maximum_marks=10,
                score_pct=50.0,
                topic="Erosion",
            ),
            _make_attempt(
                student_id=self.student_sz.id,
                college_id=self.college_sz_id,
                estimated_marks=7,
                maximum_marks=10,
                score_pct=70.0,
                topic="Dilation",
            ),
            _make_attempt(
                student_id=self.student_sz.id,
                college_id=self.college_sz_id,
                estimated_marks=9,
                maximum_marks=10,
                score_pct=90.0,
                topic="Erosion",
            ),
        ]
        # Newest first (repo returns newest-first)
        attempts.reverse()

        with patch(
            "app.api.students.performance_service.get_attempts_for_student",
            return_value=attempts,
        ):
            profile = build_performance_profile(
                db=self.mock_db,
                student_user=self.student_sz,
            )

        self.assertEqual(profile.data_availability, "sufficient")
        self.assertEqual(profile.total_attempts, 3)
        self.assertIsNotNone(profile.overall_performance_score)
        self.assertIsNotNone(profile.average_mock_score)
        self.assertIsNotNone(profile.recent_performance_score)
        self.assertIsNotNone(profile.consistency_score)
        # Topic performance should have entries
        self.assertGreater(len(profile.topic_performance), 0)

    # ── Test 5: Improvement trend correctness ─────────────────────────────────

    def test_5_improvement_trend_computed_correctly(self) -> None:
        """Trend = improving when second half scores are 5%+ better than first half."""
        from app.api.students.performance_service import _compute_trend

        # Improving: 40, 45 vs 80, 85 — Δ = +40
        improving, explanation = _compute_trend([40.0, 45.0, 80.0, 85.0])
        self.assertEqual(improving, "improving")
        self.assertIn("improv", explanation.lower())

        # Declining: 80, 85 vs 40, 45 — Δ = -40
        declining, explanation = _compute_trend([80.0, 85.0, 40.0, 45.0])
        self.assertEqual(declining, "declining")
        self.assertIn("declin", explanation.lower())

        # Stable: 70, 73 vs 72, 71 — Δ = ~1
        stable, explanation = _compute_trend([70.0, 73.0, 72.0, 71.0])
        self.assertEqual(stable, "stable")

        # Insufficient data
        insufficient, explanation = _compute_trend([70.0])
        self.assertEqual(insufficient, "insufficient_data")
        self.assertIn("1", explanation)

    # ── Test 6: Student cannot access another student's profile ───────────────

    def test_6_student_cannot_access_another_student_profile(self) -> None:
        """A student requesting another student's profile must get 403."""
        client = self._make_client(self.student_sz)
        with patch(
            "app.api.student.router.get_student_by_user_id",
            return_value=self.student_xx,
        ):
            response = client.get(
                f"/api/v1/students/{self.student_xx.id}/performance-profile"
            )
        # Student role cannot use /students/{id}/performance-profile (requires teacher)
        self.assertIn(response.status_code, [403, 422])

    # ── Test 7: Student from different institution blocked ────────────────────

    def test_7_cross_institution_student_access_blocked(self) -> None:
        """Teacher from SZ institution cannot access student from XX institution."""
        client = self._make_client(self.teacher_sz)

        with patch(
            "app.api.student.router.get_student_by_user_id",
            return_value=self.student_xx,
        ):
            response = client.get(
                f"/api/v1/students/{self.student_xx.id}/performance-profile"
            )
        self.assertEqual(response.status_code, 403)

    # ── Test 8: Teacher accesses permitted student ────────────────────────────

    def test_8_teacher_can_access_same_institution_student(self) -> None:
        """Teacher from SZ can access SZ student's performance profile."""
        client = self._make_client(self.teacher_sz)

        with (
            patch(
                "app.api.student.router.get_student_by_user_id",
                return_value=self.student_sz,
            ),
            patch(
                "app.api.students.performance_service.get_attempts_for_student",
                return_value=[],
            ),
        ):
            response = client.get(
                f"/api/v1/students/{self.student_sz.id}/performance-profile"
            )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("data_availability", data)
        self.assertEqual(data["data_availability"], "none")

    # ── Test 9: Teacher cannot access cross-college student ───────────────────

    def test_9_teacher_cannot_access_other_college_student(self) -> None:
        """Teacher from XX cannot access SZ student's profile."""
        client = self._make_client(self.teacher_xx)

        with patch(
            "app.api.student.router.get_student_by_user_id",
            return_value=self.student_sz,
        ):
            response = client.get(
                f"/api/v1/students/{self.student_sz.id}/performance-profile"
            )
        self.assertEqual(response.status_code, 403)

    # ── Test 10: Admin cannot access other institution's student ─────────────

    def test_10_admin_cannot_access_cross_college_student_profile(self) -> None:
        """Admin from XX college cannot access SZ student's profile."""
        client = self._make_client(self.admin_xx)

        with patch(
            "app.api.student.router.get_student_by_user_id",
            return_value=self.student_sz,
        ):
            response = client.get(
                f"/api/v1/students/{self.student_sz.id}/performance-profile"
            )
        self.assertEqual(response.status_code, 403)

    # ── Test 11: Super admin has global access ───────────────────────────────

    def test_11_super_admin_can_access_any_student_profile(self) -> None:
        """Super Admin can view performance profiles of students from any institution."""
        client = self._make_client(self.super_admin)

        with (
            patch(
                "app.api.student.router.get_student_by_user_id",
                return_value=self.student_sz,
            ),
            patch(
                "app.api.students.performance_service.get_attempts_for_student",
                return_value=[],
            ),
        ):
            response = client.get(
                f"/api/v1/students/{self.student_sz.id}/performance-profile"
            )
        self.assertEqual(response.status_code, 200)

    # ── Test 12: Unauthenticated request is rejected ─────────────────────────

    def test_12_unauthenticated_access_rejected(self) -> None:
        """Requests without a token should be rejected at the auth layer."""
        # Use a clean app without dependency overrides for the auth guard
        app = FastAPI()
        app.include_router(student_router, prefix="/api/v1")
        # Override only db — leave auth intact
        app.dependency_overrides[get_db] = lambda: self.mock_db
        client = TestClient(app, raise_server_exceptions=False)

        response = client.get("/api/v1/students/me/performance-profile")
        # Without token, OAuth2PasswordBearer raises 401 or 403
        self.assertIn(response.status_code, [401, 403])

    # ── Test 13: Non-student role calling /me/performance-profile rejected ────

    def test_13_non_student_calling_me_profile_rejected(self) -> None:
        """Teacher calling /students/me/performance-profile gets 403."""
        client = self._make_client(self.teacher_sz)
        response = client.get("/api/v1/students/me/performance-profile")
        self.assertEqual(response.status_code, 403)
        self.assertIn("only available to students", response.json().get("detail", ""))

    # ── Test 14: Mock evaluation persists attempt for authenticated student ───

    def test_14_mock_eval_persists_attempt_for_student(self) -> None:
        """evaluate_mock_answer records an attempt when user is an active student."""
        from app.api.rag.service import RAGService

        mock_pipeline = MagicMock()
        mock_pipeline.evaluate_mock_answer.return_value = {
            "question": "What is image erosion?",
            "maximum_marks": 10,
            "estimated_marks": 8,
            "score_percentage": 80.0,
            "evaluation": {"scheme_coverage": 0.8},
            "feedback": {"general_feedback": "Good answer."},
        }

        with (
            patch("app.api.rag.service.RAGPipeline", return_value=mock_pipeline),
            patch("app.database.repositories.evaluation_attempt_repository.record_attempt") as mock_record,
        ):
            service = RAGService()
            res = service.evaluate_mock_answer(
                question="What is image erosion?",
                maximum_marks=10,
                student_answer="Erosion shrinks bright regions...",
                current_user=self.student_sz,
                db=self.mock_db,
            )

            self.assertEqual(res["estimated_marks"], 8)
            mock_record.assert_called_once()
            call_kwargs = mock_record.call_args.kwargs
            self.assertEqual(call_kwargs["student_id"], self.student_sz.id)
            self.assertEqual(call_kwargs["estimated_marks"], 8)
            self.assertEqual(call_kwargs["maximum_marks"], 10)
            self.assertEqual(call_kwargs["score_percentage"], 80.0)


# ---------------------------------------------------------------------------
# Run
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    unittest.main(verbosity=2)

