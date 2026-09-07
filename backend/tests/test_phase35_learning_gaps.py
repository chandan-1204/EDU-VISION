"""
tests/test_phase35_learning_gaps.py
-------------------------------------

Phase 35 — Learning Gap Detection & Personalized Learning Needs Test Suite.

Comprehensive tests covering all 19 required scenarios:
  1.  student with no performance data gets no false learning gaps
  2.  insufficient evidence does not create high-confidence gaps
  3.  repeated weak topic produces appropriate gap
  4.  strong topic is not incorrectly marked as weak
  5.  concept gap detection
  6.  answer-writing gap detection
  7.  scheme-alignment gap detection
  8.  application gap detection where supported
  9.  revision gap detection
  10. consistency gap detection
  11. missing metrics are not treated as zero
  12. priority ordering is deterministic
  13. repeated execution produces identical results
  14. student can retrieve own learning gaps
  15. student cannot retrieve another student's gaps
  16. teacher can access same-institution student gaps
  17. teacher cannot access another institution
  18. admin cannot access another institution
  19. unauthorized access rejected
"""

from __future__ import annotations

import unittest
import uuid
from datetime import datetime, timezone
from typing import Any, List
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.auth.dependencies import get_current_active_user, require_teacher
from app.api.student.router import router as student_router
from app.api.students.gap_service import detect_learning_gaps
from app.core.roles import AccountStatus, UserRole
from app.database.database import get_db
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User
from app.database.schemas.learning_gaps import (
    GapConfidenceEnum,
    GapSeverityEnum,
    GapTypeEnum,
)


# ---------------------------------------------------------------------------
# Test App Setup & Helpers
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


def _make_attempt(
    student_id: uuid.UUID,
    college_id: uuid.UUID | None = None,
    estimated_marks: int = 7,
    maximum_marks: int = 10,
    score_pct: float = 70.0,
    topic: str = "Erosion",
    subject: str = "Computer Vision",
    module: str = "Module 5",
    question_type: str = "explanation",
    scheme_coverage: float | None = None,
    quality_score: float | None = None,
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
    a.question_type = question_type

    ev: dict[str, Any] = {}
    if scheme_coverage is not None:
        ev["scheme_coverage"] = scheme_coverage
    if quality_score is not None:
        ev["answer_quality"] = {"overall_quality_score": quality_score}

    a.evaluation = ev
    a.feedback = {}
    a.attempt_source = "mock_single"
    a.submitted_at = datetime.now(timezone.utc)
    return a


# ---------------------------------------------------------------------------
# Test Suite
# ---------------------------------------------------------------------------

class TestPhase35LearningGaps(unittest.TestCase):
    """Test suite for Phase 35 Learning Gap Detection."""

    def setUp(self) -> None:
        self.college_sz_id = uuid.uuid4()
        self.college_xx_id = uuid.uuid4()

        self.college_sz = _make_institution("Sampoorna", "SZ")
        self.college_sz.id = self.college_sz_id

        self.college_xx = _make_institution("Other College", "XX")
        self.college_xx.id = self.college_xx_id

        self.student_sz = _make_student(college_id=self.college_sz_id, institution=self.college_sz)
        self.student_xx = _make_student(college_id=self.college_xx_id, institution=self.college_xx)

        self.teacher_sz = _make_teacher(college_id=self.college_sz_id)
        self.teacher_xx = _make_teacher(college_id=self.college_xx_id)
        self.admin_xx = _make_admin(college_id=self.college_xx_id)

        self.mock_db = MagicMock()

    def _make_client(self, current_user: User | None = None) -> TestClient:
        app = make_test_app()
        if current_user is not None:
            app.dependency_overrides[get_current_active_user] = lambda: current_user
            app.dependency_overrides[require_teacher] = lambda: current_user
        app.dependency_overrides[get_db] = lambda: self.mock_db
        return TestClient(app, raise_server_exceptions=False)

    # ── Test 1: No data -> no false learning gaps ─────────────────────────────

    def test_1_student_with_no_data_gets_no_gaps(self) -> None:
        """Student with zero attempts produces zero learning gaps."""
        with patch("app.api.students.gap_service.get_attempts_for_student", return_value=[]):
            resp = detect_learning_gaps(self.mock_db, self.student_sz)

        self.assertEqual(resp.total_gaps, 0)
        self.assertEqual(resp.gaps, [])
        self.assertEqual(resp.high_severity_count, 0)
        self.assertIsNone(resp.primary_gap_type)

    # ── Test 2: Insufficient evidence does not create high-confidence gaps ─────

    def test_2_insufficient_evidence_does_not_create_high_confidence_gaps(self) -> None:
        """A single weak question never receives HIGH confidence."""
        a1 = _make_attempt(self.student_sz.id, estimated_marks=2, maximum_marks=10, score_pct=20.0, topic="Segmentation")

        with (
            patch("app.api.students.gap_service.get_attempts_for_student", return_value=[a1]),
            patch("app.api.students.performance_service.get_attempts_for_student", return_value=[a1]),
        ):
            resp = detect_learning_gaps(self.mock_db, self.student_sz)

        self.assertEqual(resp.total_gaps, 1)
        gap = resp.gaps[0]
        self.assertEqual(gap.confidence, GapConfidenceEnum.LOW)
        self.assertNotEqual(gap.confidence, GapConfidenceEnum.HIGH)

    # ── Test 3: Repeated weak topic produces appropriate gap ───────────────────

    def test_3_repeated_weak_topic_produces_appropriate_gap(self) -> None:
        """Multiple weak attempts on a topic produce a high-confidence CONCEPT_GAP."""
        attempts = [
            _make_attempt(self.student_sz.id, estimated_marks=3, maximum_marks=10, score_pct=30.0, topic="Segmentation"),
            _make_attempt(self.student_sz.id, estimated_marks=2, maximum_marks=10, score_pct=20.0, topic="Segmentation"),
            _make_attempt(self.student_sz.id, estimated_marks=3, maximum_marks=10, score_pct=30.0, topic="Segmentation"),
        ]

        with (
            patch("app.api.students.gap_service.get_attempts_for_student", return_value=attempts),
            patch("app.api.students.performance_service.get_attempts_for_student", return_value=attempts),
        ):
            resp = detect_learning_gaps(self.mock_db, self.student_sz)

        self.assertGreaterEqual(resp.total_gaps, 1)
        concept_gaps = [g for g in resp.gaps if g.gap_type == GapTypeEnum.CONCEPT_GAP]
        self.assertTrue(len(concept_gaps) > 0)
        gap = concept_gaps[0]
        self.assertEqual(gap.topic, "Segmentation")
        self.assertEqual(gap.severity, GapSeverityEnum.HIGH)
        self.assertEqual(gap.confidence, GapConfidenceEnum.HIGH)
        self.assertEqual(gap.evidence_count, 3)

    # ── Test 4: Strong topic is not marked as weak ────────────────────────────

    def test_4_strong_topic_is_not_marked_as_gap(self) -> None:
        """A topic with high scores is never classified as a concept gap."""
        attempts = [
            _make_attempt(self.student_sz.id, estimated_marks=9, maximum_marks=10, score_pct=90.0, topic="Erosion"),
            _make_attempt(self.student_sz.id, estimated_marks=8, maximum_marks=10, score_pct=80.0, topic="Erosion"),
        ]

        with (
            patch("app.api.students.gap_service.get_attempts_for_student", return_value=attempts),
            patch("app.api.students.performance_service.get_attempts_for_student", return_value=attempts),
        ):
            resp = detect_learning_gaps(self.mock_db, self.student_sz)

        erosion_gaps = [g for g in resp.gaps if g.topic == "Erosion"]
        self.assertEqual(len(erosion_gaps), 0)

    # ── Test 5: Concept gap detection ─────────────────────────────────────────

    def test_5_concept_gap_detection(self) -> None:
        """Explicit test for CONCEPT_GAP classification and explanation."""
        attempts = [
            _make_attempt(self.student_sz.id, estimated_marks=4, maximum_marks=10, score_pct=40.0, topic="Hough Transform"),
            _make_attempt(self.student_sz.id, estimated_marks=4, maximum_marks=10, score_pct=40.0, topic="Hough Transform"),
        ]

        with (
            patch("app.api.students.gap_service.get_attempts_for_student", return_value=attempts),
            patch("app.api.students.performance_service.get_attempts_for_student", return_value=attempts),
        ):
            resp = detect_learning_gaps(self.mock_db, self.student_sz)

        g = next(gap for gap in resp.gaps if gap.gap_type == GapTypeEnum.CONCEPT_GAP)
        self.assertEqual(g.topic, "Hough Transform")
        self.assertIn("difficulty understanding the foundational concepts", g.explanation)

    # ── Test 6: Answer-writing gap detection ──────────────────────────────────

    def test_6_answer_writing_gap_detection(self) -> None:
        """Detects ANSWER_WRITING_GAP when conceptual marks are >= 50% but quality is < 50%."""
        attempts = [
            _make_attempt(self.student_sz.id, estimated_marks=7, maximum_marks=10, score_pct=70.0, topic="Filtering", quality_score=35.0),
            _make_attempt(self.student_sz.id, estimated_marks=7, maximum_marks=10, score_pct=70.0, topic="Filtering", quality_score=40.0),
        ]

        with (
            patch("app.api.students.gap_service.get_attempts_for_student", return_value=attempts),
            patch("app.api.students.performance_service.get_attempts_for_student", return_value=attempts),
        ):
            resp = detect_learning_gaps(self.mock_db, self.student_sz)

        gaps = [g for g in resp.gaps if g.gap_type == GapTypeEnum.ANSWER_WRITING_GAP]
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0].topic, "Filtering")
        self.assertIn("structure, completeness, and technical depth", gaps[0].explanation)

    # ── Test 7: Scheme-alignment gap detection ────────────────────────────────

    def test_7_scheme_alignment_gap_detection(self) -> None:
        """Detects SCHEME_ALIGNMENT_GAP when topic marks are >= 50% but scheme coverage is < 50%."""
        attempts = [
            _make_attempt(self.student_sz.id, estimated_marks=7, maximum_marks=10, score_pct=70.0, topic="Thresholding", scheme_coverage=30.0),
            _make_attempt(self.student_sz.id, estimated_marks=7, maximum_marks=10, score_pct=70.0, topic="Thresholding", scheme_coverage=35.0),
        ]

        with (
            patch("app.api.students.gap_service.get_attempts_for_student", return_value=attempts),
            patch("app.api.students.performance_service.get_attempts_for_student", return_value=attempts),
        ):
            resp = detect_learning_gaps(self.mock_db, self.student_sz)

        gaps = [g for g in resp.gaps if g.gap_type == GapTypeEnum.SCHEME_ALIGNMENT_GAP]
        self.assertEqual(len(gaps), 1)
        self.assertEqual(gaps[0].topic, "Thresholding")
        self.assertIn("rubric requirements", gaps[0].explanation)

    # ── Test 8: Application gap detection where supported ─────────────────────

    def test_8_application_gap_detection(self) -> None:
        """Detects APPLICATION_GAP when attempts on numerical/algorithmic questions are < 50%."""
        attempts = [
            _make_attempt(self.student_sz.id, estimated_marks=3, maximum_marks=10, score_pct=30.0, topic="Convolution", question_type="numerical"),
            _make_attempt(self.student_sz.id, estimated_marks=4, maximum_marks=10, score_pct=40.0, topic="Filter Design", question_type="algorithm"),
        ]

        with (
            patch("app.api.students.gap_service.get_attempts_for_student", return_value=attempts),
            patch("app.api.students.performance_service.get_attempts_for_student", return_value=attempts),
        ):
            resp = detect_learning_gaps(self.mock_db, self.student_sz)

        app_gaps = [g for g in resp.gaps if g.gap_type == GapTypeEnum.APPLICATION_GAP]
        self.assertEqual(len(app_gaps), 1)
        self.assertIn("practical, numerical, or algorithmic", app_gaps[0].explanation)

    # ── Test 9: Revision gap detection ────────────────────────────────────────

    def test_9_revision_gap_detection(self) -> None:
        """Detects REVISION_GAP when earlier scores were >= 60% but recent scores dropped."""
        # Chronological order: 80%, 75%, 30%, 30% -> recent drop
        # Note: repo returns newest first, so newest are at the start
        attempts = [
            _make_attempt(self.student_sz.id, estimated_marks=3, maximum_marks=10, score_pct=30.0, topic="Transforms"),
            _make_attempt(self.student_sz.id, estimated_marks=3, maximum_marks=10, score_pct=30.0, topic="Transforms"),
            _make_attempt(self.student_sz.id, estimated_marks=8, maximum_marks=10, score_pct=80.0, topic="Transforms"),
            _make_attempt(self.student_sz.id, estimated_marks=7, maximum_marks=10, score_pct=70.0, topic="Transforms"),
        ]

        with (
            patch("app.api.students.gap_service.get_attempts_for_student", return_value=attempts),
            patch("app.api.students.performance_service.get_attempts_for_student", return_value=attempts),
        ):
            resp = detect_learning_gaps(self.mock_db, self.student_sz)

        rev_gaps = [g for g in resp.gaps if g.gap_type == GapTypeEnum.REVISION_GAP]
        self.assertEqual(len(rev_gaps), 1)
        self.assertEqual(rev_gaps[0].topic, "Transforms")
        self.assertIn("spaced revision", rev_gaps[0].explanation)

    # ── Test 10: Consistency gap detection ────────────────────────────────────

    def test_10_consistency_gap_detection(self) -> None:
        """Detects CONSISTENCY_GAP when results fluctuate widely across >= 3 attempts."""
        attempts = [
            _make_attempt(self.student_sz.id, estimated_marks=9, maximum_marks=10, score_pct=90.0, topic="Topic A"),
            _make_attempt(self.student_sz.id, estimated_marks=2, maximum_marks=10, score_pct=20.0, topic="Topic B"),
            _make_attempt(self.student_sz.id, estimated_marks=9, maximum_marks=10, score_pct=90.0, topic="Topic C"),
            _make_attempt(self.student_sz.id, estimated_marks=2, maximum_marks=10, score_pct=20.0, topic="Topic D"),
        ]

        with (
            patch("app.api.students.gap_service.get_attempts_for_student", return_value=attempts),
            patch("app.api.students.performance_service.get_attempts_for_student", return_value=attempts),
        ):
            resp = detect_learning_gaps(self.mock_db, self.student_sz)

        cg_list = [g for g in resp.gaps if g.gap_type == GapTypeEnum.CONSISTENCY_GAP]
        self.assertEqual(len(cg_list), 1)
        self.assertIn("stabilize exam results", cg_list[0].explanation)

    # ── Test 11: Missing metrics are not treated as zero ───────────────────────

    def test_11_missing_metrics_do_not_become_artificial_zeros(self) -> None:
        """Attempts without scheme or quality data do NOT produce false alignment or quality gaps."""
        attempts = [
            _make_attempt(self.student_sz.id, estimated_marks=8, maximum_marks=10, score_pct=80.0, topic="Dilation", scheme_coverage=None, quality_score=None),
            _make_attempt(self.student_sz.id, estimated_marks=8, maximum_marks=10, score_pct=80.0, topic="Dilation", scheme_coverage=None, quality_score=None),
        ]

        with (
            patch("app.api.students.gap_service.get_attempts_for_student", return_value=attempts),
            patch("app.api.students.performance_service.get_attempts_for_student", return_value=attempts),
        ):
            resp = detect_learning_gaps(self.mock_db, self.student_sz)

        # Neither scheme nor quality gap should be fabricated
        scheme_gaps = [g for g in resp.gaps if g.gap_type == GapTypeEnum.SCHEME_ALIGNMENT_GAP]
        quality_gaps = [g for g in resp.gaps if g.gap_type == GapTypeEnum.ANSWER_WRITING_GAP]
        self.assertEqual(len(scheme_gaps), 0)
        self.assertEqual(len(quality_gaps), 0)

    # ── Test 12: Priority ordering is deterministic ───────────────────────────

    def test_12_priority_ordering_is_deterministic(self) -> None:
        """Gaps are ordered with higher severity and higher confidence ranked first."""
        # 1 high severity concept gap (3 attempts, 20%)
        # 1 low severity scheme gap (2 attempts, 70% topic, 45% scheme)
        attempts = [
            _make_attempt(self.student_sz.id, estimated_marks=2, maximum_marks=10, score_pct=20.0, topic="Segmentation"),
            _make_attempt(self.student_sz.id, estimated_marks=2, maximum_marks=10, score_pct=20.0, topic="Segmentation"),
            _make_attempt(self.student_sz.id, estimated_marks=2, maximum_marks=10, score_pct=20.0, topic="Segmentation"),
            _make_attempt(self.student_sz.id, estimated_marks=7, maximum_marks=10, score_pct=70.0, topic="Smoothing", scheme_coverage=45.0),
            _make_attempt(self.student_sz.id, estimated_marks=7, maximum_marks=10, score_pct=70.0, topic="Smoothing", scheme_coverage=45.0),
        ]

        with (
            patch("app.api.students.gap_service.get_attempts_for_student", return_value=attempts),
            patch("app.api.students.performance_service.get_attempts_for_student", return_value=attempts),
        ):
            resp = detect_learning_gaps(self.mock_db, self.student_sz)

        self.assertGreaterEqual(len(resp.gaps), 2)
        # First gap must have priority_score >= second gap
        for i in range(len(resp.gaps) - 1):
            self.assertGreaterEqual(resp.gaps[i].priority_score, resp.gaps[i + 1].priority_score)

        # High severity gap must come first
        self.assertEqual(resp.gaps[0].severity, GapSeverityEnum.HIGH)

    # ── Test 13: Repeated execution produces identical results ────────────────

    def test_13_repeated_execution_produces_identical_results(self) -> None:
        """Successive calls with identical attempts return identical results."""
        attempts = [
            _make_attempt(self.student_sz.id, estimated_marks=3, maximum_marks=10, score_pct=30.0, topic="Edge Detection"),
            _make_attempt(self.student_sz.id, estimated_marks=4, maximum_marks=10, score_pct=40.0, topic="Edge Detection"),
        ]

        with (
            patch("app.api.students.gap_service.get_attempts_for_student", return_value=attempts),
            patch("app.api.students.performance_service.get_attempts_for_student", return_value=attempts),
        ):
            r1 = detect_learning_gaps(self.mock_db, self.student_sz)
            r2 = detect_learning_gaps(self.mock_db, self.student_sz)

        self.assertEqual(r1.total_gaps, r2.total_gaps)
        self.assertEqual(r1.gaps[0].topic, r2.gaps[0].topic)
        self.assertEqual(r1.gaps[0].priority_score, r2.gaps[0].priority_score)
        self.assertEqual(r1.gaps[0].explanation, r2.gaps[0].explanation)

    # ── Test 14: Student can retrieve own learning gaps ────────────────────────

    def test_14_student_can_retrieve_own_learning_gaps(self) -> None:
        """Authenticated student calls GET /api/v1/students/me/learning-gaps."""
        client = self._make_client(self.student_sz)

        with (
            patch("app.api.student.router.get_student_by_user_id", return_value=self.student_sz),
            patch("app.api.students.gap_service.get_attempts_for_student", return_value=[]),
        ):
            resp = client.get("/api/v1/students/me/learning-gaps")

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["student_id"], str(self.student_sz.id))
        self.assertEqual(data["total_gaps"], 0)
        self.assertEqual(data["gaps"], [])

    # ── Test 15: Student cannot retrieve another student's gaps ───────────────

    def test_15_student_cannot_retrieve_another_student_gaps(self) -> None:
        """Student cannot call /students/{other_id}/learning-gaps (requires teacher)."""
        client = self._make_client(self.student_sz)

        with patch("app.api.student.router.get_student_by_user_id", return_value=self.student_xx):
            resp = client.get(f"/api/v1/students/{self.student_xx.id}/learning-gaps")

        self.assertEqual(resp.status_code, 403)

    # ── Test 16: Teacher can access same-institution student gaps ──────────────

    def test_16_teacher_can_access_same_institution_student_gaps(self) -> None:
        """Teacher from SZ can access learning gaps of student in SZ."""
        client = self._make_client(self.teacher_sz)

        with (
            patch("app.api.student.router.get_student_by_user_id", return_value=self.student_sz),
            patch("app.api.students.gap_service.get_attempts_for_student", return_value=[]),
        ):
            resp = client.get(f"/api/v1/students/{self.student_sz.id}/learning-gaps")

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["student_id"], str(self.student_sz.id))

    # ── Test 17: Teacher cannot access another institution ─────────────────────

    def test_17_teacher_cannot_access_another_institution_gaps(self) -> None:
        """Teacher from SZ cannot access student from XX."""
        client = self._make_client(self.teacher_sz)

        with patch("app.api.student.router.get_student_by_user_id", return_value=self.student_xx):
            resp = client.get(f"/api/v1/students/{self.student_xx.id}/learning-gaps")

        self.assertEqual(resp.status_code, 403)

    # ── Test 18: Admin cannot access another institution ───────────────────────

    def test_18_admin_cannot_access_another_institution_gaps(self) -> None:
        """Admin from XX cannot access student from SZ."""
        client = self._make_client(self.admin_xx)

        with patch("app.api.student.router.get_student_by_user_id", return_value=self.student_sz):
            resp = client.get(f"/api/v1/students/{self.student_sz.id}/learning-gaps")

        self.assertEqual(resp.status_code, 403)

    # ── Test 19: Unauthorized access rejected ──────────────────────────────────

    def test_19_unauthorized_access_rejected(self) -> None:
        """Unauthenticated request to /me/learning-gaps returns 401."""
        client = self._make_client(current_user=None)
        resp = client.get("/api/v1/students/me/learning-gaps")
        self.assertEqual(resp.status_code, 401)

        # Non-student user accessing /me/learning-gaps returns 403
        teacher_client = self._make_client(self.teacher_sz)
        resp2 = teacher_client.get("/api/v1/students/me/learning-gaps")
        self.assertEqual(resp2.status_code, 403)


if __name__ == "__main__":
    unittest.main()
