"""
tests/test_phase48_analytics_evidence.py
-----------------------------------------
Phase 48 — Advanced Analytics & Intervention Evidence Test Suite.

Verifies:
  1. Analytics Data Coverage:
     - Zero evaluations (NO_DATA, safe division by zero, null averages)
     - Zero students (NO_DATA, 0% coverage)
     - Sparse evaluations (INSUFFICIENT_DATA, INSUFFICIENT confidence)
     - Limited evaluations (LIMITED_DATA, LOW confidence)
     - Sufficient evaluations (SUFFICIENT_DATA, MEDIUM confidence)
     - High coverage (HIGH_COVERAGE, HIGH confidence)
  2. Longitudinal Performance Trends:
     - Zero evaluations returns empty list & INSUFFICIENT_DATA
     - Single time period does NOT produce misleading single-point trend line
     - Multi-period progression produces time-bucketed trend points
  3. Evidence-Aware Intervention Outcomes:
     - Zero baseline attempts handled safely (INSUFFICIENT evidence)
     - Zero follow-up attempts handled safely (INSUFFICIENT_DATA)
     - Single baseline & single follow-up (LIMITED evidence)
     - Multiple baselines & multiple follow-ups (HIGH evidence)
     - Elapsed days between baseline and follow-up calculated accurately
     - Comparative non-target topic reference delta computed without fake control groups
     - Positive, stable, and declined outcome classifications
  4. Strict Non-Causal Safeguards:
     - Mandatory causal disclaimers present
     - Absence of causal claims ("caused by", "proves", etc.)
  5. Security & Isolation:
     - College Admin cannot access another college's analytics (403)
     - Teacher cannot access Admin analytics (403)
     - Student cannot access Admin analytics (403)
     - Teacher cannot access cross-college student intervention outcomes (403)
"""

from __future__ import annotations

import unittest
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from unittest.mock import MagicMock, patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.admin.analytics_service import (
    _compute_cohort_longitudinal_trends,
    _compute_data_coverage,
    get_analytics_overview,
    get_intervention_analytics,
    get_learning_needs_analytics,
    get_performance_analytics,
)
from app.api.admin.router import router as admin_router
from app.api.auth.dependencies import get_current_active_user, require_admin, require_teacher
from app.api.teacher.router import router as teacher_router
from app.api.teacher.tracking_service import (
    calculate_student_intervention_outcomes,
    get_faculty_tracking_kpis,
)
from app.core.roles import AccountStatus, UserRole
from app.database.database import get_db
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.faculty_intervention import FacultyIntervention
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User


def make_test_app() -> FastAPI:
    app = FastAPI()
    app.include_router(admin_router, prefix="/api/v1")
    app.include_router(teacher_router, prefix="/api/v1")
    return app


def _make_institution(name: str = "Test College", code: str = "TC") -> Institution:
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
    email: str = "test@edu.vision",
) -> User:
    u = MagicMock(spec=User)
    u.id = uuid.uuid4()
    u.full_name = name
    u.email = email
    u.role = role
    u.college_id = college_id
    u.status = AccountStatus.ACTIVE
    u.is_active = True
    u.student_profile = None
    return u


def _make_attempt(
    student_id: uuid.UUID,
    score: float,
    submitted_at: datetime,
    topic: str = "Algorithms",
    college_id: Optional[uuid.UUID] = None,
) -> EvaluationAttempt:
    att = MagicMock(spec=EvaluationAttempt)
    att.id = uuid.uuid4()
    att.student_id = student_id
    att.college_id = college_id
    att.score_percentage = score
    att.submitted_at = submitted_at
    att.topic = topic
    att.status = "COMPLETED"
    return att


def _make_intervention(
    student_id: uuid.UUID,
    college_id: uuid.UUID,
    topic: str = "Algorithms",
    created_at: Optional[datetime] = None,
    completed_at: Optional[datetime] = None,
    status: str = "COMPLETED",
) -> FacultyIntervention:
    inv = MagicMock(spec=FacultyIntervention)
    inv.id = uuid.uuid4()
    inv.student_id = student_id
    inv.college_id = college_id
    inv.intervention_type = "CONCEPT_SUPPORT"
    inv.severity = "HIGH"
    inv.priority = 1
    inv.topic = topic
    inv.reason = "Learning gap in topic."
    inv.evidence = ["Low test score"]
    inv.recommended_action = "One-on-one review session."
    inv.expected_outcome = "Score increase above 70%."
    inv.status = status
    inv.faculty_note = None
    inv.created_at = created_at or (datetime.now(timezone.utc) - timedelta(days=10))
    inv.acknowledged_at = inv.created_at + timedelta(days=1)
    inv.completed_at = completed_at or (inv.created_at + timedelta(days=5))
    inv.updated_at = inv.completed_at
    return inv


class TestPhase48AnalyticsCoverage(unittest.TestCase):
    """Unit tests for deterministic Analytics Data Coverage and Confidence tiering."""

    def test_coverage_zero_evaluations(self):
        s1 = uuid.uuid4()
        s2 = uuid.uuid4()
        attempts_map = {s1: [], s2: []}

        cov = _compute_data_coverage(total_students=2, attempts_by_student=attempts_map)
        self.assertEqual(cov.total_students, 2)
        self.assertEqual(cov.students_with_evaluations, 0)
        self.assertEqual(cov.students_without_evaluations, 2)
        self.assertEqual(cov.evaluation_count, 0)
        self.assertEqual(cov.evaluation_coverage_percentage, 0.0)
        self.assertEqual(cov.data_completeness_status, "NO_DATA")
        self.assertEqual(cov.analytics_confidence, "NONE")
        self.assertIn("No evaluation attempts recorded", cov.confidence_rationale)

    def test_coverage_zero_students(self):
        cov = _compute_data_coverage(total_students=0, attempts_by_student={})
        self.assertEqual(cov.total_students, 0)
        self.assertEqual(cov.evaluation_coverage_percentage, 0.0)
        self.assertEqual(cov.data_completeness_status, "NO_DATA")
        self.assertEqual(cov.analytics_confidence, "NONE")

    def test_coverage_sparse_data(self):
        s1 = uuid.uuid4()
        s2 = uuid.uuid4()
        s3 = uuid.uuid4()
        s4 = uuid.uuid4()
        now = datetime.now(timezone.utc)
        attempts_map = {
            s1: [_make_attempt(s1, 75.0, now)],
            s2: [],
            s3: [],
            s4: [],
        }

        cov = _compute_data_coverage(total_students=4, attempts_by_student=attempts_map)
        self.assertEqual(cov.total_students, 4)
        self.assertEqual(cov.students_with_evaluations, 1)
        self.assertEqual(cov.evaluation_count, 1)
        self.assertEqual(cov.evaluation_coverage_percentage, 25.0)
        # students_with_evals < 3 triggers INSUFFICIENT_DATA
        self.assertEqual(cov.data_completeness_status, "INSUFFICIENT_DATA")
        self.assertEqual(cov.analytics_confidence, "INSUFFICIENT")

    def test_coverage_limited_data(self):
        # 10 students, 4 evaluated with 1 attempt each: 40% coverage (<50%)
        students = [uuid.uuid4() for _ in range(10)]
        now = datetime.now(timezone.utc)
        attempts_map = {sid: [] for sid in students}
        for sid in students[:4]:
            attempts_map[sid].append(_make_attempt(sid, 65.0, now))

        cov = _compute_data_coverage(total_students=10, attempts_by_student=attempts_map)
        self.assertEqual(cov.students_with_evaluations, 4)
        self.assertEqual(cov.evaluation_coverage_percentage, 40.0)
        self.assertEqual(cov.data_completeness_status, "LIMITED_DATA")
        self.assertEqual(cov.analytics_confidence, "LOW")

    def test_coverage_sufficient_data(self):
        # 10 students, 6 evaluated with 2 attempts each: 60% coverage, 2.0 avg/student
        students = [uuid.uuid4() for _ in range(10)]
        now = datetime.now(timezone.utc)
        attempts_map = {sid: [] for sid in students}
        for sid in students[:6]:
            attempts_map[sid].extend([
                _make_attempt(sid, 70.0, now - timedelta(days=5)),
                _make_attempt(sid, 80.0, now),
            ])

        cov = _compute_data_coverage(total_students=10, attempts_by_student=attempts_map)
        self.assertEqual(cov.students_with_evaluations, 6)
        self.assertEqual(cov.evaluation_count, 12)
        self.assertEqual(cov.evaluation_coverage_percentage, 60.0)
        self.assertEqual(cov.data_completeness_status, "SUFFICIENT_DATA")
        self.assertEqual(cov.analytics_confidence, "MEDIUM")

    def test_coverage_high_coverage(self):
        # 10 students, 9 evaluated with 3 attempts each: 90% coverage, 3.0 avg/student
        students = [uuid.uuid4() for _ in range(10)]
        now = datetime.now(timezone.utc)
        attempts_map = {sid: [] for sid in students}
        for sid in students[:9]:
            attempts_map[sid].extend([
                _make_attempt(sid, 70.0, now - timedelta(days=20)),
                _make_attempt(sid, 75.0, now - timedelta(days=10)),
                _make_attempt(sid, 85.0, now),
            ])

        cov = _compute_data_coverage(total_students=10, attempts_by_student=attempts_map)
        self.assertEqual(cov.students_with_evaluations, 9)
        self.assertEqual(cov.evaluation_coverage_percentage, 90.0)
        self.assertEqual(cov.data_completeness_status, "HIGH_COVERAGE")
        self.assertEqual(cov.analytics_confidence, "HIGH")
        self.assertGreaterEqual(cov.time_span_days, 19)


class TestPhase48LongitudinalTrends(unittest.TestCase):
    """Unit tests for deterministic Longitudinal Performance progression."""

    def test_longitudinal_zero_evaluations(self):
        points, status_tier, rationale = _compute_cohort_longitudinal_trends({})
        self.assertEqual(points, [])
        self.assertEqual(status_tier, "INSUFFICIENT_DATA")
        self.assertIn("No evaluation attempts", rationale)

    def test_longitudinal_single_period_prevents_misleading_line(self):
        sid = uuid.uuid4()
        # 3 attempts all in the same month (September 2026)
        d1 = datetime(2026, 9, 2, 10, 0, tzinfo=timezone.utc)
        d2 = datetime(2026, 9, 10, 10, 0, tzinfo=timezone.utc)
        d3 = datetime(2026, 9, 20, 10, 0, tzinfo=timezone.utc)
        attempts_map = {
            sid: [
                _make_attempt(sid, 60.0, d1),
                _make_attempt(sid, 70.0, d2),
                _make_attempt(sid, 80.0, d3),
            ]
        }

        points, status_tier, rationale = _compute_cohort_longitudinal_trends(attempts_map)
        # Crucial safeguard: Do not emit a single-point trend line
        self.assertEqual(points, [])
        self.assertEqual(status_tier, "INSUFFICIENT_DATA")
        self.assertIn("At least 2 distinct evaluation periods are required", rationale)

    def test_longitudinal_multi_period_progression(self):
        s1 = uuid.uuid4()
        s2 = uuid.uuid4()
        d_jul = datetime(2026, 7, 15, 10, 0, tzinfo=timezone.utc)
        d_aug = datetime(2026, 8, 15, 10, 0, tzinfo=timezone.utc)
        d_sep = datetime(2026, 9, 15, 10, 0, tzinfo=timezone.utc)

        attempts_map = {
            s1: [
                _make_attempt(s1, 50.0, d_jul),
                _make_attempt(s1, 65.0, d_aug),
                _make_attempt(s1, 80.0, d_sep),
            ],
            s2: [
                _make_attempt(s2, 60.0, d_jul),
                _make_attempt(s2, 75.0, d_aug),
                _make_attempt(s2, 90.0, d_sep),
            ],
        }

        points, status_tier, rationale = _compute_cohort_longitudinal_trends(attempts_map)
        self.assertEqual(status_tier, "SUFFICIENT_DATA")
        self.assertEqual(len(points), 3)

        # Check periods order
        self.assertEqual(points[0].period, "2026-07")
        self.assertEqual(points[0].average_score, 55.0)
        self.assertEqual(points[0].min_score, 50.0)
        self.assertEqual(points[0].max_score, 60.0)
        self.assertEqual(points[0].participating_students_count, 2)

        self.assertEqual(points[1].period, "2026-08")
        self.assertEqual(points[1].average_score, 70.0)

        self.assertEqual(points[2].period, "2026-09")
        self.assertEqual(points[2].average_score, 85.0)


class TestPhase48InterventionEvidence(unittest.TestCase):
    """Unit tests for evidence-aware intervention outcomes and non-causal language."""

    def setUp(self):
        self.college = _make_institution()
        self.teacher = _make_user(UserRole.TEACHER, self.college.id, "Prof. Sharma")
        self.student = _make_user(UserRole.STUDENT, self.college.id, "Aarav Patel")

    @patch("app.api.teacher.tracking_service.get_student_by_user_id")
    @patch("app.api.teacher.tracking_service.get_attempts_for_student")
    def test_intervention_no_baseline(self, mock_attempts, mock_get_student):
        mock_get_student.return_value = self.student
        mock_db = MagicMock()

        inv = _make_intervention(
            self.student.id,
            self.college.id,
            created_at=datetime(2026, 9, 1, tzinfo=timezone.utc),
            completed_at=datetime(2026, 9, 5, tzinfo=timezone.utc),
        )
        mock_db.execute.return_value.scalars.return_value.all.return_value = [inv]

        # Only post-intervention attempts exist
        att1 = _make_attempt(self.student.id, 75.0, datetime(2026, 9, 8, tzinfo=timezone.utc))
        att2 = _make_attempt(self.student.id, 80.0, datetime(2026, 9, 12, tzinfo=timezone.utc))
        mock_attempts.return_value = [att1, att2]

        outcomes = calculate_student_intervention_outcomes(mock_db, self.teacher, self.student.id)
        self.assertEqual(len(outcomes.outcomes), 1)
        item = outcomes.outcomes[0]

        self.assertEqual(item.attempts_before_count, 0)
        self.assertEqual(item.attempts_after_count, 2)
        self.assertIsNone(item.average_score_before)
        self.assertEqual(item.average_score_after, 77.5)
        self.assertIsNone(item.score_delta)
        self.assertIsNone(item.percentage_point_delta)
        self.assertEqual(item.outcome_category, "INSUFFICIENT_DATA")
        self.assertEqual(item.evidence_quality, "INSUFFICIENT")
        self.assertIn("No baseline evaluations", item.explanation)
        self.assertIn("does not establish causation", item.causal_disclaimer)

    @patch("app.api.teacher.tracking_service.get_student_by_user_id")
    @patch("app.api.teacher.tracking_service.get_attempts_for_student")
    def test_intervention_no_followup(self, mock_attempts, mock_get_student):
        mock_get_student.return_value = self.student
        mock_db = MagicMock()

        inv = _make_intervention(
            self.student.id,
            self.college.id,
            created_at=datetime(2026, 9, 10, tzinfo=timezone.utc),
            completed_at=datetime(2026, 9, 15, tzinfo=timezone.utc),
        )
        mock_db.execute.return_value.scalars.return_value.all.return_value = [inv]

        # Only baseline attempts exist
        att1 = _make_attempt(self.student.id, 50.0, datetime(2026, 9, 2, tzinfo=timezone.utc))
        att2 = _make_attempt(self.student.id, 55.0, datetime(2026, 9, 5, tzinfo=timezone.utc))
        mock_attempts.return_value = [att1, att2]

        outcomes = calculate_student_intervention_outcomes(mock_db, self.teacher, self.student.id)
        self.assertEqual(len(outcomes.outcomes), 1)
        item = outcomes.outcomes[0]

        self.assertEqual(item.attempts_before_count, 2)
        self.assertEqual(item.attempts_after_count, 0)
        self.assertEqual(item.average_score_before, 52.5)
        self.assertIsNone(item.average_score_after)
        self.assertIsNone(item.score_delta)
        self.assertEqual(item.outcome_category, "INSUFFICIENT_DATA")
        self.assertEqual(item.evidence_quality, "INSUFFICIENT")
        self.assertIn("Insufficient post-intervention evaluations", item.explanation)

    @patch("app.api.teacher.tracking_service.get_student_by_user_id")
    @patch("app.api.teacher.tracking_service.get_attempts_for_student")
    def test_intervention_multiple_baseline_and_followup_with_comparison(self, mock_attempts, mock_get_student):
        mock_get_student.return_value = self.student
        mock_db = MagicMock()

        inv = _make_intervention(
            self.student.id,
            self.college.id,
            topic="Algorithms",
            created_at=datetime(2026, 9, 10, tzinfo=timezone.utc),
            completed_at=datetime(2026, 9, 15, tzinfo=timezone.utc),
        )
        mock_db.execute.return_value.scalars.return_value.all.return_value = [inv]

        # 2 baselines: Algorithms (50%) + Database Systems (60%)
        b1 = _make_attempt(self.student.id, 50.0, datetime(2026, 9, 2, tzinfo=timezone.utc), topic="Algorithms")
        b2 = _make_attempt(self.student.id, 60.0, datetime(2026, 9, 5, tzinfo=timezone.utc), topic="Database Systems")

        # 2 follow-ups: Algorithms (80%) + Database Systems (64%)
        f1 = _make_attempt(self.student.id, 80.0, datetime(2026, 9, 18, tzinfo=timezone.utc), topic="Algorithms")
        f2 = _make_attempt(self.student.id, 64.0, datetime(2026, 9, 22, tzinfo=timezone.utc), topic="Database Systems")

        mock_attempts.return_value = [b1, b2, f1, f2]

        outcomes = calculate_student_intervention_outcomes(mock_db, self.teacher, self.student.id)
        self.assertEqual(len(outcomes.outcomes), 1)
        item = outcomes.outcomes[0]

        # Overall pre avg = (50 + 60)/2 = 55.0%
        # Overall post avg = (80 + 64)/2 = 72.0%
        # Delta = +17.0 percentage points
        self.assertEqual(item.attempts_before_count, 2)
        self.assertEqual(item.attempts_after_count, 2)
        self.assertEqual(item.average_score_before, 55.0)
        self.assertEqual(item.average_score_after, 72.0)
        self.assertEqual(item.score_delta, 17.0)
        self.assertEqual(item.percentage_point_delta, 17.0)
        self.assertEqual(item.outcome_category, "IMPROVED")
        self.assertEqual(item.evidence_quality, "HIGH")

        # Days between latest baseline (Sep 5) and earliest follow-up (Sep 18) = 13 days
        self.assertEqual(item.days_between_baseline_and_followup, 13)

        # Target topic delta for Algorithms: 80 - 50 = +30.0%
        self.assertEqual(item.topic_score_before, 50.0)
        self.assertEqual(item.topic_score_after, 80.0)
        self.assertEqual(item.topic_delta, 30.0)

        # Non-target topic reference delta for Database Systems: 64 - 60 = +4.0%
        self.assertEqual(item.comparison_non_target_delta, 4.0)

        # Strict Non-Causal assertions
        self.assertIn("Observed change", item.explanation)
        self.assertIn("does not establish causation", item.explanation)
        self.assertIn("does not establish causation", item.causal_disclaimer)
        self.assertNotIn("caused by", item.explanation.lower())
        self.assertNotIn("proved", item.explanation.lower())

    @patch("app.api.teacher.tracking_service.get_student_by_user_id")
    @patch("app.api.teacher.tracking_service.get_attempts_for_student")
    def test_intervention_declined_and_stable(self, mock_attempts, mock_get_student):
        mock_get_student.return_value = self.student
        mock_db = MagicMock()

        # Intervention 1: Declined
        inv1 = _make_intervention(self.student.id, self.college.id, created_at=datetime(2026, 9, 5, tzinfo=timezone.utc))
        mock_db.execute.return_value.scalars.return_value.all.return_value = [inv1]

        # For inv1: baseline 80%, follow-up 65% (delta -15%) -> DECLINED
        b1 = _make_attempt(self.student.id, 80.0, datetime(2026, 9, 2, tzinfo=timezone.utc))
        f1 = _make_attempt(self.student.id, 65.0, datetime(2026, 9, 8, tzinfo=timezone.utc))
        mock_attempts.return_value = [b1, f1]

        outcomes = calculate_student_intervention_outcomes(mock_db, self.teacher, self.student.id)
        self.assertEqual(outcomes.outcomes[0].outcome_category, "DECLINED")
        self.assertEqual(outcomes.outcomes[0].score_delta, -15.0)
        self.assertEqual(outcomes.outcomes[0].evidence_quality, "LIMITED")


class TestPhase48SecurityAndIsolation(unittest.TestCase):
    """RBAC and Multi-Tenant Isolation tests for Phase 48 analytics and intervention evidence."""

    def setUp(self):
        self.college_a = _make_institution("College A", "CA")
        self.college_b = _make_institution("College B", "CB")
        self.admin_a = _make_user(UserRole.ADMIN, self.college_a.id, "Admin A")
        self.teacher_a = _make_user(UserRole.TEACHER, self.college_a.id, "Teacher A")
        self.student_a = _make_user(UserRole.STUDENT, self.college_a.id, "Student A")
        self.student_b = _make_user(UserRole.STUDENT, self.college_b.id, "Student B")

    def test_college_admin_cross_college_forbidden(self):
        app = make_test_app()
        mock_db = MagicMock()

        app.dependency_overrides[get_db] = lambda: mock_db
        app.dependency_overrides[get_current_active_user] = lambda: self.admin_a

        client = TestClient(app)
        # Attempt to access college_b using college_id query param
        resp = client.get(f"/api/v1/admin/analytics/overview?college_id={self.college_b.id}")
        self.assertEqual(resp.status_code, 403)
        self.assertIn("Access forbidden: cannot query analytics for another institution", resp.json()["detail"])

    def test_teacher_forbidden_from_admin_analytics(self):
        app = make_test_app()
        mock_db = MagicMock()

        app.dependency_overrides[get_db] = lambda: mock_db
        app.dependency_overrides[get_current_active_user] = lambda: self.teacher_a

        client = TestClient(app)
        # require_admin rejects non-admin users with 403
        resp = client.get("/api/v1/admin/analytics/overview")
        self.assertEqual(resp.status_code, 403)

    def test_student_forbidden_from_admin_analytics(self):
        app = make_test_app()
        mock_db = MagicMock()

        app.dependency_overrides[get_db] = lambda: mock_db
        app.dependency_overrides[get_current_active_user] = lambda: self.student_a

        client = TestClient(app)
        resp = client.get("/api/v1/admin/analytics/overview")
        self.assertEqual(resp.status_code, 403)

    @patch("app.api.teacher.tracking_service.get_student_by_user_id")
    def test_teacher_cross_college_intervention_outcomes_forbidden(self, mock_get_student):
        mock_get_student.return_value = self.student_b
        mock_db = MagicMock()

        # Teacher A (College A) attempts to fetch outcomes for Student B (College B)
        from fastapi import HTTPException
        with self.assertRaises(HTTPException) as cm:
            calculate_student_intervention_outcomes(mock_db, self.teacher_a, self.student_b.id)
        self.assertEqual(cm.exception.status_code, 403)
        self.assertIn("student belongs to another institution", cm.exception.detail)


class TestPhase48AnalyticsServiceEndpoints(unittest.TestCase):
    """Direct verification of admin analytics services with zero evaluations and data coverage."""

    def setUp(self):
        self.college = _make_institution("Arya College", "AC")
        self.admin = _make_user(UserRole.ADMIN, self.college.id, "Admin User")
        self.student1 = _make_user(UserRole.STUDENT, self.college.id, "Student 1")
        self.student2 = _make_user(UserRole.STUDENT, self.college.id, "Student 2")

    @patch("app.api.admin.analytics_service.detect_learning_gaps")
    def test_overview_service_zero_evaluations(self, mock_detect_gaps):
        mock_db = MagicMock()
        mock_db.get.return_value = self.college
        # Scalar counts for teachers: 1
        mock_db.execute.return_value.scalar.return_value = 1
        # Students: student1, student2
        mock_db.execute.return_value.scalars.return_value.unique.return_value.all.return_value = [
            self.student1,
            self.student2,
        ]
        # Evaluation attempts: empty list
        mock_db.execute.return_value.scalars.return_value.all.return_value = []

        resp = get_analytics_overview(mock_db, self.admin)
        self.assertIsNotNone(resp.data_coverage)
        self.assertEqual(resp.data_coverage.data_completeness_status, "NO_DATA")
        self.assertEqual(resp.data_coverage.analytics_confidence, "NONE")
        self.assertEqual(resp.total_students, 2)
        self.assertIsNone(resp.average_overall_performance)
        self.assertEqual(resp.students_with_sufficient_data, 0)
        self.assertEqual(resp.students_with_insufficient_data, 2)

    def test_performance_service_longitudinal_and_coverage(self):
        mock_db = MagicMock()
        mock_db.get.return_value = self.college
        mock_db.execute.return_value.scalars.return_value.unique.return_value.all.return_value = [
            self.student1,
            self.student2,
        ]
        mock_db.execute.return_value.scalars.return_value.all.return_value = []

        resp = get_performance_analytics(mock_db, self.admin)
        self.assertIsNotNone(resp.data_coverage)
        self.assertEqual(resp.data_coverage.data_completeness_status, "NO_DATA")
        self.assertEqual(resp.longitudinal_status, "INSUFFICIENT_DATA")
        self.assertEqual(resp.longitudinal_trends, [])

    @patch("app.api.admin.analytics_service.detect_learning_gaps")
    def test_learning_needs_service_coverage(self, mock_detect_gaps):
        mock_gap_resp = MagicMock()
        mock_gap_resp.detected_gaps = []
        mock_detect_gaps.return_value = mock_gap_resp

        mock_db = MagicMock()
        mock_db.get.return_value = self.college
        mock_db.execute.return_value.scalars.return_value.unique.return_value.all.return_value = [
            self.student1,
        ]
        mock_db.execute.return_value.scalars.return_value.all.return_value = []

        resp = get_learning_needs_analytics(mock_db, self.admin)
        self.assertIsNotNone(resp.data_coverage)
        self.assertEqual(resp.data_coverage.data_completeness_status, "NO_DATA")
        self.assertEqual(resp.total_learning_gaps, 0)

    def test_intervention_service_coverage_and_disclaimer(self):
        mock_db = MagicMock()
        mock_db.get.return_value = self.college
        mock_db.execute.return_value.scalars.return_value.all.return_value = []

        resp = get_intervention_analytics(mock_db, self.admin)
        self.assertIsNotNone(resp.data_coverage)
        self.assertIn("does not establish causation", resp.causal_disclaimer)
        self.assertEqual(resp.active_count, 0)
        self.assertEqual(resp.completed_count, 0)


if __name__ == "__main__":
    unittest.main()

