"""
tests/test_phase36_recommendations.py
---------------------------------------

Phase 36 — Personalized Learning Recommendation & Training Engine Test Suite.

Comprehensive tests covering all 20 required scenarios:
  1.  student receives recommendations based on actual learning gaps
  2.  no gaps -> no false personalized recommendations (only baseline)
  3.  insufficient data handled safely (baseline diagnostic only)
  4.  concept gap maps to STUDY_CONCEPT
  5.  answer-writing gap maps to ANSWER_WRITING_TRAINING
  6.  scheme gap maps to SCHEME_ALIGNMENT_TRAINING
  7.  application gap maps to APPLICATION_PRACTICE
  8.  revision gap maps to REVISION
  9.  consistency gap maps to PRACTICE_QUESTION
  10. high-performing student receives ADVANCED_LEARNING
  11. needs-improvement student receives foundational recommendations
  12. unauthorized resources never appear
  13. cross-institution resources never appear
  14. student cannot access another student's recommendations
  15. teacher cannot access another institution's student recommendations
  16. admin cannot access another institution's student recommendations
  17. recommendation detail cannot be accessed by another student (IDOR protection)
  18. recommendation generation is deterministic
  19. explanations match actual learning gaps (empirical scores & counts)
  20. nonexistent visualizer is never claimed (has_interactive_visualizer is False)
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
from app.api.students.recommendation_service import (
    _resolve_learning_aid,
    generate_recommendations,
    get_recommendation_by_id,
)
from app.core.roles import AccountStatus, UserRole
from app.database.database import get_db
from app.database.models.document import Document
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User
from app.database.schemas.recommendations import (
    RecommendationActionEnum,
    RecommendationDifficultyEnum,
    RecommendationItem,
    StudentRecommendationsResponse,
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
    a.question = f"Explain {topic} in detail"
    a.maximum_marks = maximum_marks
    a.estimated_marks = estimated_marks
    a.score_percentage = score_pct
    a.subject = subject
    a.module = module
    a.topic = topic
    a.question_type = question_type
    a.attempt_source = "mock_exam"
    now = datetime.now(timezone.utc)
    a.submitted_at = now
    a.created_at = now

    ev: dict[str, Any] = {}
    if scheme_coverage is not None:
        ev["scheme_coverage"] = scheme_coverage
    if quality_score is not None:
        ev["answer_quality"] = {"overall_quality_score": quality_score}
    a.evaluation = ev
    a.feedback = {"strengths": ["Clear definition"], "weaknesses": []}
    return a


def _make_document(
    college_id: uuid.UUID,
    title: str = "Digital Image Processing Textbook",
    subject: str = "Computer Vision",
    module: int = 5,
    access_scope: str = "institution",
    visibility: str = "shared",
) -> Document:
    doc = MagicMock(spec=Document)
    doc.id = uuid.uuid4()
    doc.college_id = college_id
    doc.title = title
    doc.original_name = f"{title}.pdf"
    doc.subject = subject
    doc.module = module
    doc.access_scope = access_scope
    doc.visibility = visibility
    doc.branch = "CSE"
    doc.semester = "6"
    return doc


# ---------------------------------------------------------------------------
# Test Suite
# ---------------------------------------------------------------------------

class TestPhase36Recommendations(unittest.TestCase):

    def setUp(self) -> None:
        self.mock_db = MagicMock()
        self.inst_a = _make_institution(name="College A", code="CA")
        self.inst_b = _make_institution(name="College B", code="CB")
        self.student_a = _make_student(college_id=self.inst_a.id, institution=self.inst_a)
        self.student_b = _make_student(college_id=self.inst_b.id, institution=self.inst_b)
        self.teacher_a = _make_teacher(college_id=self.inst_a.id)
        self.teacher_b = _make_teacher(college_id=self.inst_b.id)
        self.admin_a = _make_admin(college_id=self.inst_a.id)

    # -----------------------------------------------------------------------
    # 1. Student receives recommendations based on actual learning gaps
    # -----------------------------------------------------------------------
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    def test_student_receives_recommendations_based_on_actual_learning_gaps(
        self, mock_perf, mock_gap, mock_rec
    ) -> None:
        # Student with 3 poor attempts on Segmentation (avg 40%)
        attempts = [
            _make_attempt(self.student_a.id, self.inst_a.id, 4, 10, 40.0, topic="Segmentation", module="Module 4"),
            _make_attempt(self.student_a.id, self.inst_a.id, 4, 10, 40.0, topic="Segmentation", module="Module 4"),
            _make_attempt(self.student_a.id, self.inst_a.id, 4, 10, 40.0, topic="Segmentation", module="Module 4"),
        ]
        mock_perf.return_value = attempts
        mock_gap.return_value = attempts
        mock_rec.return_value = attempts

        res: StudentRecommendationsResponse = generate_recommendations(self.mock_db, self.student_a)
        self.assertGreater(res.total_recommendations, 0)
        self.assertEqual(res.student_id, str(self.student_a.id))
        rec = res.recommendations[0]
        self.assertEqual(rec.topic, "Segmentation")
        self.assertIn("Segmentation", rec.title)
        self.assertIn("Concept Gap in Segmentation", rec.reason)

    # -----------------------------------------------------------------------
    # 2. No gaps -> no false personalized recommendations
    # -----------------------------------------------------------------------
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    def test_no_gaps_no_false_personalized_recommendations(
        self, mock_perf, mock_gap, mock_rec
    ) -> None:
        # Zero attempts student
        mock_perf.return_value = []
        mock_gap.return_value = []
        mock_rec.return_value = []

        res = generate_recommendations(self.mock_db, self.student_a)
        self.assertEqual(res.total_recommendations, 1)
        self.assertIsNone(res.recommendations[0].learning_gap)
        self.assertEqual(res.recommendations[0].title, "Establish Diagnostic Baseline Profile")

    # -----------------------------------------------------------------------
    # 3. Insufficient data handled safely
    # -----------------------------------------------------------------------
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    def test_insufficient_data_handled_safely(
        self, mock_perf, mock_gap, mock_rec
    ) -> None:
        # 0 attempts -> INSUFFICIENT_DATA
        mock_perf.return_value = []
        mock_gap.return_value = []
        mock_rec.return_value = []

        res = generate_recommendations(self.mock_db, self.student_a)
        self.assertEqual(res.learner_state, "INSUFFICIENT_DATA")
        self.assertEqual(res.recommendations[0].recommendation_type, RecommendationActionEnum.PRACTICE_QUESTION)
        self.assertEqual(res.recommendations[0].difficulty, RecommendationDifficultyEnum.FOUNDATIONAL)
        self.assertIn("No prior performance evaluations recorded", res.recommendations[0].reason)

    # -----------------------------------------------------------------------
    # 4. Concept gap maps to STUDY_CONCEPT
    # -----------------------------------------------------------------------
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    def test_concept_gap_maps_to_study_concept(
        self, mock_perf, mock_gap, mock_rec
    ) -> None:
        attempts = [
            _make_attempt(self.student_a.id, self.inst_a.id, 3, 10, 30.0, topic="Filtering", module="Module 2"),
            _make_attempt(self.student_a.id, self.inst_a.id, 4, 10, 40.0, topic="Filtering", module="Module 2"),
        ]
        mock_perf.return_value = attempts
        mock_gap.return_value = attempts
        mock_rec.return_value = attempts

        res = generate_recommendations(self.mock_db, self.student_a)
        concept_recs = [r for r in res.recommendations if r.learning_gap == "CONCEPT_GAP"]
        self.assertGreater(len(concept_recs), 0)
        self.assertEqual(concept_recs[0].recommendation_type, RecommendationActionEnum.STUDY_CONCEPT)
        self.assertIn("Strengthen Foundational Concepts", concept_recs[0].title)

    # -----------------------------------------------------------------------
    # 5. Answer-writing gap maps to ANSWER_WRITING_TRAINING
    # -----------------------------------------------------------------------
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    def test_answer_writing_gap_maps_to_answer_training(
        self, mock_perf, mock_gap, mock_rec
    ) -> None:
        # High conceptual accuracy (80%), but low answer quality (35%)
        attempts = [
            _make_attempt(self.student_a.id, self.inst_a.id, 8, 10, 80.0, topic="Transforms", quality_score=35.0),
            _make_attempt(self.student_a.id, self.inst_a.id, 8, 10, 80.0, topic="Transforms", quality_score=35.0),
        ]
        mock_perf.return_value = attempts
        mock_gap.return_value = attempts
        mock_rec.return_value = attempts

        res = generate_recommendations(self.mock_db, self.student_a)
        aw_recs = [r for r in res.recommendations if r.learning_gap == "ANSWER_WRITING_GAP"]
        self.assertGreater(len(aw_recs), 0)
        self.assertEqual(aw_recs[0].recommendation_type, RecommendationActionEnum.ANSWER_WRITING_TRAINING)
        self.assertIn("Answer Structure Training", aw_recs[0].title)

    # -----------------------------------------------------------------------
    # 6. Scheme gap maps to SCHEME_ALIGNMENT_TRAINING
    # -----------------------------------------------------------------------
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    def test_scheme_gap_maps_to_scheme_training(
        self, mock_perf, mock_gap, mock_rec
    ) -> None:
        # High conceptual accuracy (80%), but low scheme coverage (30%)
        attempts = [
            _make_attempt(self.student_a.id, self.inst_a.id, 8, 10, 80.0, topic="Wavelets", scheme_coverage=30.0),
            _make_attempt(self.student_a.id, self.inst_a.id, 8, 10, 80.0, topic="Wavelets", scheme_coverage=30.0),
        ]
        mock_perf.return_value = attempts
        mock_gap.return_value = attempts
        mock_rec.return_value = attempts

        res = generate_recommendations(self.mock_db, self.student_a)
        scheme_recs = [r for r in res.recommendations if r.learning_gap == "SCHEME_ALIGNMENT_GAP"]
        self.assertGreater(len(scheme_recs), 0)
        self.assertEqual(scheme_recs[0].recommendation_type, RecommendationActionEnum.SCHEME_ALIGNMENT_TRAINING)
        self.assertIn("Scheme Rubric Alignment", scheme_recs[0].title)

    # -----------------------------------------------------------------------
    # 7. Application gap maps to APPLICATION_PRACTICE
    # -----------------------------------------------------------------------
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    def test_application_gap_maps_to_application_practice(
        self, mock_perf, mock_gap, mock_rec
    ) -> None:
        attempts = [
            _make_attempt(self.student_a.id, self.inst_a.id, 3, 10, 30.0, topic="Edge Detectors", question_type="algorithm"),
            _make_attempt(self.student_a.id, self.inst_a.id, 4, 10, 40.0, topic="Edge Detectors", question_type="numerical"),
        ]
        mock_perf.return_value = attempts
        mock_gap.return_value = attempts
        mock_rec.return_value = attempts

        res = generate_recommendations(self.mock_db, self.student_a)
        app_recs = [r for r in res.recommendations if r.learning_gap == "APPLICATION_GAP"]
        self.assertGreater(len(app_recs), 0)
        self.assertEqual(app_recs[0].recommendation_type, RecommendationActionEnum.APPLICATION_PRACTICE)
        self.assertIn("Practical & Algorithmic Problem Solving", app_recs[0].title)

    # -----------------------------------------------------------------------
    # 8. Revision gap maps to REVISION
    # -----------------------------------------------------------------------
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    def test_revision_gap_maps_to_revision(
        self, mock_perf, mock_gap, mock_rec
    ) -> None:
        # History: early 80%, recent 30%
        # EvaluationAttempts are returned newest first: [30, 30, 80, 80]
        attempts = [
            _make_attempt(self.student_a.id, self.inst_a.id, 3, 10, 30.0, topic="Restoration"),
            _make_attempt(self.student_a.id, self.inst_a.id, 3, 10, 30.0, topic="Restoration"),
            _make_attempt(self.student_a.id, self.inst_a.id, 8, 10, 80.0, topic="Restoration"),
            _make_attempt(self.student_a.id, self.inst_a.id, 8, 10, 80.0, topic="Restoration"),
        ]
        mock_perf.return_value = attempts
        mock_gap.return_value = attempts
        mock_rec.return_value = attempts

        res = generate_recommendations(self.mock_db, self.student_a)
        rev_recs = [r for r in res.recommendations if r.learning_gap == "REVISION_GAP"]
        self.assertGreater(len(rev_recs), 0)
        self.assertEqual(rev_recs[0].recommendation_type, RecommendationActionEnum.REVISION)

    # -----------------------------------------------------------------------
    # 9. Consistency gap maps to PRACTICE_QUESTION
    # -----------------------------------------------------------------------
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    def test_consistency_gap_maps_to_practice_question(
        self, mock_perf, mock_gap, mock_rec
    ) -> None:
        # High variance: 90, 20, 90, 20 (std dev > 30%)
        attempts = [
            _make_attempt(self.student_a.id, self.inst_a.id, 9, 10, 90.0, topic="Noise Models"),
            _make_attempt(self.student_a.id, self.inst_a.id, 2, 10, 20.0, topic="Noise Models"),
            _make_attempt(self.student_a.id, self.inst_a.id, 9, 10, 90.0, topic="Noise Models"),
            _make_attempt(self.student_a.id, self.inst_a.id, 2, 10, 20.0, topic="Noise Models"),
        ]
        mock_perf.return_value = attempts
        mock_gap.return_value = attempts
        mock_rec.return_value = attempts

        res = generate_recommendations(self.mock_db, self.student_a)
        consist_recs = [r for r in res.recommendations if r.learning_gap == "CONSISTENCY_GAP"]
        self.assertGreater(len(consist_recs), 0)
        self.assertEqual(consist_recs[0].recommendation_type, RecommendationActionEnum.PRACTICE_QUESTION)
        self.assertIn("Timed Mock Practice", consist_recs[0].title)

    # -----------------------------------------------------------------------
    # 10. High-performing student receives enrichment / advanced recommendations
    # -----------------------------------------------------------------------
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    def test_high_performing_student_receives_advanced_learning(
        self, mock_perf, mock_gap, mock_rec
    ) -> None:
        # Student with all 90%+ scores across topics -> HIGH_PERFORMING with 0 gaps
        attempts = [
            _make_attempt(self.student_a.id, self.inst_a.id, 9, 10, 90.0, topic="Morphology"),
            _make_attempt(self.student_a.id, self.inst_a.id, 10, 10, 100.0, topic="Morphology"),
            _make_attempt(self.student_a.id, self.inst_a.id, 9, 10, 90.0, topic="Segmentation"),
            _make_attempt(self.student_a.id, self.inst_a.id, 10, 10, 100.0, topic="Segmentation"),
        ]
        mock_perf.return_value = attempts
        mock_gap.return_value = attempts
        mock_rec.return_value = attempts

        res = generate_recommendations(self.mock_db, self.student_a)
        self.assertEqual(res.learner_state, "HIGH_PERFORMING")
        self.assertEqual(res.total_recommendations, 1)
        self.assertEqual(res.recommendations[0].recommendation_type, RecommendationActionEnum.ADVANCED_LEARNING)
        self.assertEqual(res.recommendations[0].difficulty, RecommendationDifficultyEnum.ADVANCED)
        self.assertIn("Higher-Order Challenge", res.recommendations[0].title)

    # -----------------------------------------------------------------------
    # 11. Needs-improvement student receives foundational recommendations
    # -----------------------------------------------------------------------
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    def test_needs_improvement_student_receives_foundational_difficulty(
        self, mock_perf, mock_gap, mock_rec
    ) -> None:
        attempts = [
            _make_attempt(self.student_a.id, self.inst_a.id, 3, 10, 30.0, topic="Morphology"),
            _make_attempt(self.student_a.id, self.inst_a.id, 4, 10, 40.0, topic="Morphology"),
        ]
        mock_perf.return_value = attempts
        mock_gap.return_value = attempts
        mock_rec.return_value = attempts

        res = generate_recommendations(self.mock_db, self.student_a)
        self.assertEqual(res.learner_state, "NEEDS_IMPROVEMENT")
        for rec in res.recommendations:
            self.assertEqual(rec.difficulty, RecommendationDifficultyEnum.FOUNDATIONAL)

    # -----------------------------------------------------------------------
    # 12. Unauthorized resources never appear
    # -----------------------------------------------------------------------
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    @patch("app.api.students.recommendation_service.get_accessible_documents")
    def test_unauthorized_resources_never_appear(
        self, mock_docs, mock_perf, mock_gap, mock_rec
    ) -> None:
        attempts = [
            _make_attempt(self.student_a.id, self.inst_a.id, 3, 10, 30.0, topic="Morphology"),
            _make_attempt(self.student_a.id, self.inst_a.id, 3, 10, 30.0, topic="Morphology"),
        ]
        mock_perf.return_value = attempts
        mock_gap.return_value = attempts
        mock_rec.return_value = attempts

        # Student has NO accessible documents
        mock_docs.return_value = []

        res = generate_recommendations(self.mock_db, self.student_a)
        for rec in res.recommendations:
            self.assertIsNone(rec.resource)

    # -----------------------------------------------------------------------
    # 13. Cross-institution resources never appear
    # -----------------------------------------------------------------------
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    @patch("app.api.students.recommendation_service.get_accessible_documents")
    def test_cross_institution_resources_never_appear(
        self, mock_docs, mock_perf, mock_gap, mock_rec
    ) -> None:
        attempts = [
            _make_attempt(self.student_a.id, self.inst_a.id, 3, 10, 30.0, topic="Morphology"),
            _make_attempt(self.student_a.id, self.inst_a.id, 3, 10, 30.0, topic="Morphology"),
        ]
        mock_perf.return_value = attempts
        mock_gap.return_value = attempts
        mock_rec.return_value = attempts

        # Only College A's documents returned by get_accessible_documents
        doc_a = _make_document(college_id=self.inst_a.id, title="College A Notes")
        mock_docs.return_value = [doc_a]

        res = generate_recommendations(self.mock_db, self.student_a)
        for rec in res.recommendations:
            if rec.resource:
                self.assertEqual(rec.resource.document_id, str(doc_a.id))
                self.assertNotIn("College B", rec.resource.title)

    # -----------------------------------------------------------------------
    # 14. Student cannot access another student's recommendations
    # -----------------------------------------------------------------------
    def test_student_cannot_access_another_students_recommendations(self) -> None:
        app = make_test_app()
        app.dependency_overrides[get_current_active_user] = lambda: self.student_a
        client = TestClient(app)

        # Student A tries to call teacher endpoint for Student B
        resp = client.get(f"/api/v1/students/{self.student_b.id}/recommendations")
        self.assertEqual(resp.status_code, 403)

    # -----------------------------------------------------------------------
    # 15. Teacher cannot access another institution's student recommendations
    # -----------------------------------------------------------------------
    @patch("app.api.student.router.get_student_by_user_id")
    def test_teacher_cannot_access_another_institution(self, mock_get_student) -> None:
        mock_get_student.return_value = self.student_b
        app = make_test_app()
        # Teacher A belongs to College A, Student B belongs to College B
        app.dependency_overrides[require_teacher] = lambda: self.teacher_a
        app.dependency_overrides[get_db] = lambda: self.mock_db
        client = TestClient(app)

        resp = client.get(f"/api/v1/students/{self.student_b.id}/recommendations")
        self.assertEqual(resp.status_code, 403)

    # -----------------------------------------------------------------------
    # 16. Admin cannot access another institution's student recommendations
    # -----------------------------------------------------------------------
    @patch("app.api.student.router.get_student_by_user_id")
    def test_admin_cannot_access_another_institution(self, mock_get_student) -> None:
        mock_get_student.return_value = self.student_b
        app = make_test_app()
        # Admin A belongs to College A, Student B belongs to College B
        app.dependency_overrides[require_teacher] = lambda: self.admin_a
        app.dependency_overrides[get_db] = lambda: self.mock_db
        client = TestClient(app)

        resp = client.get(f"/api/v1/students/{self.student_b.id}/recommendations")
        self.assertEqual(resp.status_code, 403)

    # -----------------------------------------------------------------------
    # 17. Recommendation detail cannot be accessed by another student (IDOR)
    # -----------------------------------------------------------------------
    @patch("app.api.student.router.get_student_by_user_id")
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    def test_recommendation_detail_cannot_be_accessed_by_another_student(
        self, mock_perf, mock_gap, mock_rec, mock_get_student
    ) -> None:
        mock_get_student.return_value = self.student_b

        # Generate recommendation for Student A
        attempts_a = [
            _make_attempt(self.student_a.id, self.inst_a.id, 3, 10, 30.0, topic="Morphology"),
            _make_attempt(self.student_a.id, self.inst_a.id, 3, 10, 30.0, topic="Morphology"),
        ]
        mock_perf.return_value = attempts_a
        mock_gap.return_value = attempts_a
        mock_rec.return_value = attempts_a

        res_a = generate_recommendations(self.mock_db, self.student_a)
        target_rec_id = res_a.recommendations[0].id

        # Student B attempts to fetch Student A's recommendation detail
        mock_perf.return_value = []
        mock_gap.return_value = []
        mock_rec.return_value = []

        detail_for_b = get_recommendation_by_id(self.mock_db, self.student_b, target_rec_id)
        self.assertIsNone(detail_for_b)

        # Via HTTP endpoint
        app = make_test_app()
        app.dependency_overrides[get_current_active_user] = lambda: self.student_b
        app.dependency_overrides[get_db] = lambda: self.mock_db
        client = TestClient(app)

        resp = client.get(f"/api/v1/students/me/recommendations/{target_rec_id}")
        self.assertEqual(resp.status_code, 404)

    # -----------------------------------------------------------------------
    # 18. Recommendation generation is deterministic
    # -----------------------------------------------------------------------
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    def test_recommendation_generation_is_deterministic(
        self, mock_perf, mock_gap, mock_rec
    ) -> None:
        attempts = [
            _make_attempt(self.student_a.id, self.inst_a.id, 3, 10, 30.0, topic="Dilation"),
            _make_attempt(self.student_a.id, self.inst_a.id, 3, 10, 30.0, topic="Dilation"),
        ]
        mock_perf.return_value = attempts
        mock_gap.return_value = attempts
        mock_rec.return_value = attempts

        res_1 = generate_recommendations(self.mock_db, self.student_a)
        res_2 = generate_recommendations(self.mock_db, self.student_a)

        self.assertEqual(len(res_1.recommendations), len(res_2.recommendations))
        for r1, r2 in zip(res_1.recommendations, res_2.recommendations):
            self.assertEqual(r1.id, r2.id)
            self.assertEqual(r1.priority, r2.priority)
            self.assertEqual(r1.title, r2.title)
            self.assertEqual(r1.recommendation_type, r2.recommendation_type)

    # -----------------------------------------------------------------------
    # 19. Explanations match actual learning gaps
    # -----------------------------------------------------------------------
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    def test_explanations_match_actual_learning_gaps(
        self, mock_perf, mock_gap, mock_rec
    ) -> None:
        attempts = [
            _make_attempt(self.student_a.id, self.inst_a.id, 42, 100, 42.0, topic="Segmentation"),
            _make_attempt(self.student_a.id, self.inst_a.id, 42, 100, 42.0, topic="Segmentation"),
            _make_attempt(self.student_a.id, self.inst_a.id, 42, 100, 42.0, topic="Segmentation"),
        ]
        mock_perf.return_value = attempts
        mock_gap.return_value = attempts
        mock_rec.return_value = attempts

        res = generate_recommendations(self.mock_db, self.student_a)
        rec = res.recommendations[0]
        self.assertIn("3 evaluated attempts averaging 42.0%", rec.reason)
        self.assertIn("Concept Gap in Segmentation", rec.reason)

    # -----------------------------------------------------------------------
    # 20. Nonexistent visualizer is never claimed
    # -----------------------------------------------------------------------
    def test_nonexistent_visualizer_is_never_claimed(self) -> None:
        # Non-morphology topics must NEVER claim interactive visualizer
        aid_filtering = _resolve_learning_aid("Gaussian Filtering")
        self.assertFalse(aid_filtering.has_interactive_visualizer)
        self.assertIsNone(aid_filtering.visualizer_key)

        aid_canny = _resolve_learning_aid("Canny Edge Detector")
        self.assertFalse(aid_canny.has_interactive_visualizer)
        self.assertIsNone(aid_canny.visualizer_key)

        aid_sampling = _resolve_learning_aid("Sampling and Quantization")
        self.assertFalse(aid_sampling.has_interactive_visualizer)
        self.assertIsNone(aid_sampling.visualizer_key)

        # Morphology topic MUST claim genuine interactive visualizer
        aid_morph = _resolve_learning_aid("Morphological Erosion and Dilation")
        self.assertTrue(aid_morph.has_interactive_visualizer)
        self.assertEqual(aid_morph.visualizer_key, "morphology")


if __name__ == "__main__":
    unittest.main()
