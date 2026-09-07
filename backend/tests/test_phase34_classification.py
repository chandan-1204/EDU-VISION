"""
tests/test_phase34_classification.py
--------------------------------------

Phase 34 — Explainable Student Performance Classification & Learner Profile Test Suite.

Comprehensive tests covering:
  1.  insufficient data returns INSUFFICIENT_DATA
  2.  one-attempt behavior is handled correctly (LOW confidence, limited sufficiency)
  3.  multiple attempts produce deterministic classification
  4.  classification is reproducible
  5.  strong performance produces HIGH_PERFORMING when evidence supports it
  6.  weak performance produces NEEDS_IMPROVEMENT when evidence supports it
  7.  mixed performance produces an appropriate intermediate classification (DEVELOPING or GOOD)
  8.  improving trend is represented correctly
  9.  declining trend is represented correctly
  10. missing metrics do not become artificial zeros
  11. student can retrieve own learner profile
  12. student cannot retrieve another student's profile
  13. teacher cannot access another institution's student profile
  14. admin cannot access another institution's student profile
  15. unauthorized access is rejected
  16. explanation matches the classification inputs
  17. teacher can access permitted student in same institution
  18. super admin retains global access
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
from app.api.students.classification_service import (
    classify_learner,
    _calculate_composite_score,
)
from app.core.roles import AccountStatus, UserRole
from app.database.database import get_db
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User
from app.database.schemas.learner_profile import (
    ConfidenceLevelEnum,
    DataSufficiencyEnum,
    LearnerClassificationEnum,
)
from app.database.schemas.performance_profile import (
    StudentPerformanceProfile,
    TopicPerformanceMetric,
)


# ---------------------------------------------------------------------------
# Test Helpers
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
    sp = MagicMock(spec=StudentProfile)
    sp.usn = "12SZ23CI001"
    sp.branch = "CSE"
    sp.semester = 6
    sp.academic_year = "2023-2027"
    u.student_profile = sp
    u.institution = institution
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


def _make_profile(
    student_id: str = "test-student-id",
    full_name: str = "Test Student",
    total_attempts: int = 5,
    overall_performance_score: float | None = 75.0,
    recent_performance_score: float | None = 78.0,
    scheme_alignment_score: float | None = 80.0,
    answer_quality_average: float | None = 75.0,
    consistency_score: float | None = 85.0,
    improvement_trend: str = "stable",
    strong_areas: list[str] | None = None,
    areas_needing_attention: list[str] | None = None,
    topic_performance: list[TopicPerformanceMetric] | None = None,
) -> StudentPerformanceProfile:
    return StudentPerformanceProfile(
        student_id=student_id,
        full_name=full_name,
        usn="12SZ23CI001",
        branch="CSE",
        semester=6,
        college_id=None,
        college_name="Sampoorna",
        total_attempts=total_attempts,
        total_questions_attempted=total_attempts,
        data_availability="sufficient" if total_attempts >= 3 else ("limited" if total_attempts > 0 else "none"),
        overall_performance_score=overall_performance_score,
        average_mock_score=overall_performance_score,
        recent_performance_score=recent_performance_score,
        scheme_alignment_score=scheme_alignment_score,
        answer_quality_average=answer_quality_average,
        consistency_score=consistency_score,
        improvement_trend=improvement_trend,
        improvement_trend_explanation="Trend explanation",
        topic_performance=topic_performance or [],
        strong_areas=strong_areas or [],
        areas_needing_attention=areas_needing_attention or [],
        profile_generated_at=datetime.now(timezone.utc).isoformat(),
        most_recent_attempt_at=datetime.now(timezone.utc).isoformat() if total_attempts > 0 else None,
    )


# ---------------------------------------------------------------------------
# Test Suite
# ---------------------------------------------------------------------------

class TestPhase34Classification(unittest.TestCase):
    """Test suite for Phase 34 Explainable Student Performance Classification."""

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

    def _make_client(self, current_user: User | None = None) -> TestClient:
        app = make_test_app()
        if current_user is not None:
            app.dependency_overrides[get_current_active_user] = lambda: current_user
            app.dependency_overrides[require_teacher] = lambda: current_user
        app.dependency_overrides[get_db] = lambda: self.mock_db
        return TestClient(app, raise_server_exceptions=False)

    # ── Requirement 1: Insufficient Data ───────────────────────────────────────

    def test_1_insufficient_data_returns_insufficient_data(self) -> None:
        """Zero attempts returns INSUFFICIENT_DATA and none sufficiency."""
        profile = _make_profile(
            total_attempts=0,
            overall_performance_score=None,
            recent_performance_score=None,
            scheme_alignment_score=None,
            answer_quality_average=None,
            consistency_score=None,
            improvement_trend="insufficient_data",
        )
        lp = classify_learner(profile)

        self.assertEqual(lp.classification, LearnerClassificationEnum.INSUFFICIENT_DATA)
        self.assertEqual(lp.display_label, "Insufficient Data")
        self.assertEqual(lp.confidence, ConfidenceLevelEnum.INSUFFICIENT)
        self.assertEqual(lp.data_sufficiency, DataSufficiencyEnum.NONE)
        self.assertIsNone(lp.overall_score)
        self.assertIsNone(lp.recent_score)
        self.assertEqual(lp.evidence_count, 0)
        self.assertTrue(len(lp.reasons) > 0)
        self.assertIn("No evaluation attempts", lp.reasons[0])

    # ── Requirement 2: One-Attempt Behavior ───────────────────────────────────

    def test_2_one_attempt_behavior(self) -> None:
        """One attempt returns provisional classification with LOW confidence."""
        profile = _make_profile(
            total_attempts=1,
            overall_performance_score=72.0,
            recent_performance_score=72.0,
            scheme_alignment_score=None,
            answer_quality_average=None,
            consistency_score=None,
            improvement_trend="insufficient_data",
        )
        lp = classify_learner(profile)

        self.assertEqual(lp.confidence, ConfidenceLevelEnum.LOW)
        self.assertEqual(lp.data_sufficiency, DataSufficiencyEnum.LIMITED)
        self.assertEqual(lp.classification, LearnerClassificationEnum.GOOD)
        self.assertEqual(lp.evidence_count, 1)
        # Reason should mention low confidence / single attempt
        self.assertTrue(any("single evaluated attempt" in r for r in lp.reasons))

    # ── Requirement 3: Multiple Attempts Deterministic Classification ─────────

    def test_3_multiple_attempts_deterministic_classification(self) -> None:
        """Multiple attempts produce reliable deterministic classification."""
        profile = _make_profile(
            total_attempts=5,
            overall_performance_score=72.0,
            recent_performance_score=75.0,
            scheme_alignment_score=70.0,
            consistency_score=80.0,
            improvement_trend="stable",
        )
        lp = classify_learner(profile)

        self.assertEqual(lp.classification, LearnerClassificationEnum.GOOD)
        self.assertEqual(lp.display_label, "Good")
        self.assertEqual(lp.confidence, ConfidenceLevelEnum.HIGH)
        self.assertEqual(lp.data_sufficiency, DataSufficiencyEnum.SUFFICIENT)
        self.assertEqual(lp.evidence_count, 5)

    # ── Requirement 4: Reproducibility ────────────────────────────────────────

    def test_4_classification_is_reproducible(self) -> None:
        """Same input profile always produces identical classification and scores."""
        profile = _make_profile(
            total_attempts=4,
            overall_performance_score=60.0,
            recent_performance_score=62.0,
            consistency_score=70.0,
            improvement_trend="stable",
            strong_areas=["Erosion"],
            areas_needing_attention=["Segmentation"],
        )
        r1 = classify_learner(profile)
        r2 = classify_learner(profile)

        self.assertEqual(r1.classification, r2.classification)
        self.assertEqual(r1.display_label, r2.display_label)
        self.assertEqual(r1.confidence, r2.confidence)
        self.assertEqual(r1.overall_score, r2.overall_score)
        self.assertEqual(r1.recent_score, r2.recent_score)
        self.assertEqual(r1.reasons, r2.reasons)

    # ── Requirement 5: Strong Performance Produces HIGH_PERFORMING ───────────

    def test_5_strong_performance_produces_high_performing(self) -> None:
        """Strong scores (>=80%) produce HIGH_PERFORMING."""
        profile = _make_profile(
            total_attempts=6,
            overall_performance_score=86.0,
            recent_performance_score=88.0,
            scheme_alignment_score=85.0,
            consistency_score=90.0,
            improvement_trend="stable",
            strong_areas=["Morphology", "Filtering"],
            areas_needing_attention=[],
        )
        lp = classify_learner(profile)

        self.assertEqual(lp.classification, LearnerClassificationEnum.HIGH_PERFORMING)
        self.assertEqual(lp.display_label, "High Performing")
        self.assertEqual(lp.confidence, ConfidenceLevelEnum.HIGH)
        self.assertNotIn("talented", str(lp).lower())

    # ── Requirement 6: Weak Performance Produces NEEDS_IMPROVEMENT ────────────

    def test_6_weak_performance_produces_needs_improvement(self) -> None:
        """Weak scores (<50%) produce NEEDS_IMPROVEMENT."""
        profile = _make_profile(
            total_attempts=4,
            overall_performance_score=38.0,
            recent_performance_score=40.0,
            consistency_score=75.0,
            improvement_trend="stable",
            strong_areas=[],
            areas_needing_attention=["Edge Detection", "Hough Transform"],
        )
        lp = classify_learner(profile)

        self.assertEqual(lp.classification, LearnerClassificationEnum.NEEDS_IMPROVEMENT)
        self.assertEqual(lp.display_label, "Needs Improvement")

    # ── Requirement 7: Mixed Performance Produces Intermediate ────────────────

    def test_7_mixed_performance_produces_intermediate(self) -> None:
        """Mixed performance produces DEVELOPING (50-65) or GOOD (65-80)."""
        # Developing
        p_dev = _make_profile(
            total_attempts=3,
            overall_performance_score=56.0,
            recent_performance_score=58.0,
            improvement_trend="stable",
        )
        lp_dev = classify_learner(p_dev)
        self.assertEqual(lp_dev.classification, LearnerClassificationEnum.DEVELOPING)
        self.assertEqual(lp_dev.display_label, "Developing")

        # Good
        p_good = _make_profile(
            total_attempts=3,
            overall_performance_score=72.0,
            recent_performance_score=74.0,
            improvement_trend="stable",
        )
        lp_good = classify_learner(p_good)
        self.assertEqual(lp_good.classification, LearnerClassificationEnum.GOOD)
        self.assertEqual(lp_good.display_label, "Good")

    # ── Requirement 8: Improving Trend Handled Correctly ──────────────────────

    def test_8_improving_trend_represented_correctly(self) -> None:
        """Improving trend adjusts score positively and generates positive reason."""
        profile = _make_profile(
            total_attempts=4,
            overall_performance_score=63.0,
            recent_performance_score=68.0,
            consistency_score=70.0,
            improvement_trend="improving",
        )
        comp_score = _calculate_composite_score(profile)
        # Improving gives +4.0 boost to base score
        self.assertIsNotNone(comp_score)
        self.assertGreater(comp_score, 65.0)  # boosted past 65 threshold to GOOD

        lp = classify_learner(profile)
        self.assertEqual(lp.trend, "improving")
        self.assertTrue(any("positive momentum" in r for r in lp.reasons))

    # ── Requirement 9: Declining Trend Handled Correctly ──────────────────────

    def test_9_declining_trend_represented_correctly(self) -> None:
        """Declining trend adjusts score and alerts student to targeted revision."""
        profile = _make_profile(
            total_attempts=4,
            overall_performance_score=66.0,
            recent_performance_score=60.0,
            consistency_score=60.0,
            improvement_trend="declining",
        )
        lp = classify_learner(profile)

        self.assertEqual(lp.trend, "declining")
        self.assertTrue(any("dipped compared with earlier" in r for r in lp.reasons))

    # ── Requirement 10: Missing Metrics Do Not Become Zeros ───────────────────

    def test_10_missing_metrics_do_not_become_artificial_zeros(self) -> None:
        """Missing scheme and quality scores renormalize weights without penalizing."""
        # Profile without scheme or quality
        profile_no_scheme = _make_profile(
            total_attempts=4,
            overall_performance_score=82.0,
            recent_performance_score=84.0,
            scheme_alignment_score=None,
            answer_quality_average=None,
            consistency_score=88.0,
            improvement_trend="stable",
        )
        comp_score = _calculate_composite_score(profile_no_scheme)
        # Should be between 82 and 84, NOT pulled down by zeros
        self.assertIsNotNone(comp_score)
        self.assertGreaterEqual(comp_score, 82.0)
        self.assertLessEqual(comp_score, 85.0)

        lp = classify_learner(profile_no_scheme)
        self.assertEqual(lp.classification, LearnerClassificationEnum.HIGH_PERFORMING)

    # ── Requirement 11: Student Can Retrieve Own Learner Profile ──────────────

    def test_11_student_can_retrieve_own_learner_profile(self) -> None:
        """Authenticated student calls GET /api/v1/students/me/learner-profile."""
        client = self._make_client(self.student_sz)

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
            resp = client.get("/api/v1/students/me/learner-profile")

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["student_id"], str(self.student_sz.id))
        self.assertEqual(data["classification"], "INSUFFICIENT_DATA")
        self.assertEqual(data["display_label"], "Insufficient Data")
        self.assertIn("reasons", data)

    # ── Requirement 12: Student Cannot Retrieve Another Student's Profile ──────

    def test_12_student_cannot_retrieve_another_student_profile(self) -> None:
        """Student cannot call /students/{other_id}/learner-profile."""
        client = self._make_client(self.student_sz)

        with patch(
            "app.api.student.router.get_student_by_user_id",
            return_value=self.student_xx,
        ):
            resp = client.get(f"/api/v1/students/{self.student_xx.id}/learner-profile")

        # Requires teacher role
        self.assertEqual(resp.status_code, 403)

    # ── Requirement 13: Teacher Cannot Access Another Institution's Student ───

    def test_13_teacher_cannot_access_another_institution_student(self) -> None:
        """Teacher from SZ cannot access student from XX."""
        client = self._make_client(self.teacher_sz)

        with patch(
            "app.api.student.router.get_student_by_user_id",
            return_value=self.student_xx,
        ):
            resp = client.get(f"/api/v1/students/{self.student_xx.id}/learner-profile")

        self.assertEqual(resp.status_code, 403)

    # ── Requirement 14: Admin Cannot Access Another Institution's Student ─────

    def test_14_admin_cannot_access_another_institution_student(self) -> None:
        """Admin from XX cannot access student from SZ."""
        client = self._make_client(self.admin_xx)

        with patch(
            "app.api.student.router.get_student_by_user_id",
            return_value=self.student_sz,
        ):
            resp = client.get(f"/api/v1/students/{self.student_sz.id}/learner-profile")

        self.assertEqual(resp.status_code, 403)

    # ── Requirement 15: Unauthorized Access Is Rejected ───────────────────────

    def test_15_unauthorized_access_is_rejected(self) -> None:
        """Unauthenticated call to /me/learner-profile returns 401."""
        client = self._make_client(current_user=None)
        resp = client.get("/api/v1/students/me/learner-profile")
        self.assertEqual(resp.status_code, 401)

        # Teacher trying to call /me/learner-profile returns 403 (student-only endpoint)
        teacher_client = self._make_client(self.teacher_sz)
        resp2 = teacher_client.get("/api/v1/students/me/learner-profile")
        self.assertEqual(resp2.status_code, 403)

    # ── Requirement 16: Explanation Matches Classification Inputs ─────────────

    def test_16_explanation_matches_classification_inputs(self) -> None:
        """Explanations cite actual scores, trends, and topic names."""
        profile = _make_profile(
            total_attempts=5,
            overall_performance_score=78.5,
            recent_performance_score=82.0,
            scheme_alignment_score=76.0,
            consistency_score=80.0,
            improvement_trend="improving",
            strong_areas=["Erosion", "Dilation"],
            areas_needing_attention=["Segmentation"],
        )
        lp = classify_learner(profile)

        reasons_text = " ".join(lp.reasons)
        self.assertIn("82.0%", reasons_text)
        self.assertIn("78.5%", reasons_text)
        self.assertIn("5 evaluated attempts", reasons_text)
        self.assertIn("positive momentum", reasons_text)
        self.assertIn("Erosion", reasons_text)
        self.assertIn("Segmentation", reasons_text)
        self.assertIn("76.0%", reasons_text)

    # ── Extra: Teacher Can Access Same Institution Student ────────────────────

    def test_17_teacher_can_access_same_institution_student(self) -> None:
        """Teacher from SZ can access learner profile of student in SZ."""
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
            resp = client.get(f"/api/v1/students/{self.student_sz.id}/learner-profile")

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["student_id"], str(self.student_sz.id))
        self.assertEqual(data["classification"], "INSUFFICIENT_DATA")

    # ── Extra: Super Admin Global Access ──────────────────────────────────────

    def test_18_super_admin_can_access_any_student_learner_profile(self) -> None:
        """Super Admin can access student from any college."""
        client = self._make_client(self.super_admin)

        with (
            patch(
                "app.api.student.router.get_student_by_user_id",
                return_value=self.student_xx,
            ),
            patch(
                "app.api.students.performance_service.get_attempts_for_student",
                return_value=[],
            ),
        ):
            resp = client.get(f"/api/v1/students/{self.student_xx.id}/learner-profile")

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["student_id"], str(self.student_xx.id))


if __name__ == "__main__":
    unittest.main()
