"""
tests/test_phase38_faculty_interventions.py
---------------------------------------------
Phase 38 — Academic Intervention & Faculty Action Center Test Suite.

Comprehensive verification of:
  1.  Teacher can retrieve own institution cohort interventions
  2.  Teacher cannot retrieve another institution's interventions
  3.  Student cannot access intervention endpoints (403)
  4.  Unauthenticated access returns 401
  5.  Student intervention detail is institution scoped
  6.  Cross-institution student intervention access returns 403
  7.  Intervention generation correctly maps learning gaps
  8.  High-performing students receive enrichment when appropriate
  9.  Insufficient-data students receive diagnostic assessment recommendation
  10. Declining students receive appropriate support
  11. Intervention priority ordering is deterministic
  12. Authentication secrets never appear in intervention payloads
  13. Filters remain institution scoped
  14. Existing Phase 37 endpoints remain functional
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
from app.api.teacher.intervention_service import derive_student_interventions
from app.api.teacher.router import router as teacher_router
from app.core.roles import AccountStatus, UserRole
from app.database.database import get_db
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User
from app.database.schemas.faculty_intervention import (
    InterventionSeverityEnum,
    InterventionTypeEnum,
)
from app.database.schemas.learning_gaps import (
    GapConfidenceEnum,
    GapSeverityEnum,
    GapTypeEnum,
    LearningGapItem,
    StudentLearningGapsResponse,
)
from app.database.schemas.performance_profile import StudentPerformanceProfile
from app.database.schemas.recommendations import (
    RecommendationActionEnum,
    RecommendationDifficultyEnum,
    RecommendationItem,
    StudentRecommendationsResponse,
)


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
    section: str = "A",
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
    u.hashed_password = "hashed_secret_password_super_secure_999"
    u.verification_token = "secret_verification_token_phase38"
    u.reset_token = "secret_reset_token_phase38"

    sp = MagicMock(spec=StudentProfile)
    sp.usn = usn
    sp.branch = branch
    sp.semester = semester
    sp.section = section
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
        "key_points_covered": ["Definition", "Properties"],
        "key_points_missing": [],
        "deductions": [],
    }
    return att


class TestPhase38FacultyInterventions(unittest.TestCase):

    def setUp(self):
        self.app = make_test_app()
        self.client = TestClient(self.app, raise_server_exceptions=False)
        self.mock_db = MagicMock()

        self.inst_a = _make_institution("Arya Institute of Technology", "AIT")
        self.inst_b = _make_institution("Bharath Engineering College", "BEC")

        self.teacher_a = _make_teacher(college_id=self.inst_a.id, name="Prof Arya")
        self.teacher_a.institution = self.inst_a
        self.teacher_b = _make_teacher(college_id=self.inst_b.id, name="Prof Bharath")
        self.teacher_b.institution = self.inst_b

        self.student_a1 = _make_student("Student A1", self.inst_a.id, "1AI21CS001", "CSE", 6, "A")
        self.student_a1.institution = self.inst_a

        self.student_a2 = _make_student("Student A2", self.inst_a.id, "1AI21CS002", "ISE", 6, "B")
        self.student_a2.institution = self.inst_a

        self.student_b1 = _make_student("Student B1", self.inst_b.id, "1BC21EC001", "ECE", 4, "A")
        self.student_b1.institution = self.inst_b

        # Phase 50: Scope teacher_a to Institution A assigned students only
        self._assign_int_patcher = patch(
            "app.api.teacher.intervention_service.get_teacher_assigned_student_ids",
            side_effect=lambda db, user: (
                {self.student_a1.id, self.student_a2.id}
                if user.id == self.teacher_a.id
                else set()
            ),
        )
        self._assign_svc_patcher = patch(
            "app.api.teacher.service.get_teacher_assigned_student_ids",
            side_effect=lambda db, user: (
                {self.student_a1.id, self.student_a2.id}
                if user.id == self.teacher_a.id
                else set()
            ),
        )
        self._assign_int_patcher.start()
        self._assign_svc_patcher.start()

    def tearDown(self):
        self._assign_int_patcher.stop()
        self._assign_svc_patcher.stop()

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

    # -------------------------------------------------------------------------
    # 1. Teacher can retrieve own institution cohort interventions
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.intervention_service.list_students_by_college")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    def test_01_teacher_can_retrieve_own_institution_interventions(
        self, mock_ra, mock_ga, mock_pa, mock_list_students
    ):
        self._setup_dependencies(self.teacher_a)

        att1 = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=85.0)
        att2 = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=80.0)
        mock_list_students.return_value = [self.student_a1, self.student_a2]

        def _attempts_side_effect(db, sid, *args, **kwargs):
            if sid == self.student_a1.id:
                return [att1, att2]
            return []  # student_a2 has insufficient data

        mock_pa.side_effect = _attempts_side_effect
        mock_ga.side_effect = _attempts_side_effect
        mock_ra.side_effect = _attempts_side_effect

        res = self.client.get("/api/v1/teacher/interventions")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("summary", data)
        self.assertIn("interventions", data)
        self.assertEqual(data["institution_id"], str(self.inst_a.id))
        self.assertEqual(data["institution_name"], self.inst_a.name)

        # All interventions must belong to College A students
        for item in data["interventions"]:
            self.assertIn(item["student_id"], [str(self.student_a1.id), str(self.student_a2.id)])
            self.assertIn(item["severity"], ["CRITICAL", "HIGH", "MODERATE", "LOW"])
            self.assertIn(item["priority"], [1, 2, 3])
            self.assertTrue(len(item["reason"]) > 0)
            self.assertTrue(len(item["recommended_faculty_action"]) > 0)

    # -------------------------------------------------------------------------
    # 2. Teacher cannot retrieve other institution's interventions
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.intervention_service.list_students_by_college")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    def test_02_teacher_cannot_retrieve_other_institution_interventions(
        self, mock_ra, mock_ga, mock_pa, mock_list_students
    ):
        self._setup_dependencies(self.teacher_a)

        # Ensure list_students_by_college is called with teacher_a.college_id
        mock_list_students.return_value = [self.student_a1]
        att1 = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=40.0)
        att2 = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=35.0)
        mock_pa.return_value = [att1, att2]
        mock_ga.return_value = [att1, att2]
        mock_ra.return_value = [att1, att2]

        res = self.client.get("/api/v1/teacher/interventions")
        self.assertEqual(res.status_code, 200)
        data = res.json()

        mock_list_students.assert_called_once_with(self.mock_db, self.inst_a.id)
        # Verify student_b1 never appears
        student_ids = [item["student_id"] for item in data["interventions"]]
        self.assertNotIn(str(self.student_b1.id), student_ids)

    # -------------------------------------------------------------------------
    # 3. Student cannot access intervention endpoints (403)
    # -------------------------------------------------------------------------
    def test_03_student_cannot_access_intervention_endpoints(self):
        self._setup_dependencies(self.student_a1)

        res1 = self.client.get("/api/v1/teacher/interventions")
        self.assertEqual(res1.status_code, 403)

        res2 = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/interventions")
        self.assertEqual(res2.status_code, 403)

    # -------------------------------------------------------------------------
    # 4. Unauthenticated access returns 401
    # -------------------------------------------------------------------------
    def test_04_unauthenticated_access_returns_401(self):
        self._setup_dependencies(None)

        res1 = self.client.get("/api/v1/teacher/interventions")
        self.assertEqual(res1.status_code, 401)

        res2 = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/interventions")
        self.assertEqual(res2.status_code, 401)

    # -------------------------------------------------------------------------
    # 5. Student intervention detail is institution scoped
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.intervention_service.get_student_by_user_id")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    def test_05_student_intervention_detail_institution_scoped(
        self, mock_ra, mock_ga, mock_pa, mock_get_student
    ):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        att1 = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=88.0)
        att2 = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=85.0)
        mock_pa.return_value = [att1, att2]
        mock_ga.return_value = [att1, att2]
        mock_ra.return_value = [att1, att2]

        res = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/interventions")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["student_id"], str(self.student_a1.id))
        self.assertEqual(data["full_name"], self.student_a1.full_name)
        self.assertEqual(data["usn"], self.student_a1.student_profile.usn)
        self.assertIn("interventions", data)
        self.assertGreaterEqual(data["total_interventions"], 1)

    # -------------------------------------------------------------------------
    # 6. Cross-institution student intervention access returns 403
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.intervention_service.get_student_by_user_id")
    def test_06_cross_institution_student_intervention_access_returns_403(
        self, mock_get_student
    ):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_b1

        res = self.client.get(f"/api/v1/teacher/students/{self.student_b1.id}/interventions")
        self.assertEqual(res.status_code, 403)
        self.assertIn("institution", res.json()["detail"].lower())

    # -------------------------------------------------------------------------
    # 7. Intervention generation correctly maps learning gaps
    # -------------------------------------------------------------------------
    def test_07_intervention_generation_maps_learning_gaps(self):
        # Create deterministic gap responses
        now_iso = datetime.now(timezone.utc).isoformat()
        gaps_list = [
            LearningGapItem(
                gap_type=GapTypeEnum.CONCEPT_GAP,
                gap_type_label="Concept Gap",
                severity=GapSeverityEnum.HIGH,
                topic="Erosion and Dilation",
                module="Module 2",
                priority_score=9.5,
                confidence=GapConfidenceEnum.HIGH,
                evidence=["Low definition accuracy 42%"],
                evidence_count=1,
                explanation="Persistent theoretical misunderstanding of morphology.",
            ),
            LearningGapItem(
                gap_type=GapTypeEnum.ANSWER_WRITING_GAP,
                gap_type_label="Answer Writing Gap",
                severity=GapSeverityEnum.MODERATE,
                topic="Edge Detection",
                module="Module 3",
                priority_score=6.0,
                confidence=GapConfidenceEnum.MEDIUM,
                evidence=["Missing section headers and diagrams"],
                evidence_count=1,
                explanation="Disorganized structural response.",
            ),
            LearningGapItem(
                gap_type=GapTypeEnum.SCHEME_ALIGNMENT_GAP,
                gap_type_label="Scheme Alignment Gap",
                severity=GapSeverityEnum.MODERATE,
                topic="Histogram Equalization",
                module="Module 1",
                priority_score=5.5,
                confidence=GapConfidenceEnum.MEDIUM,
                evidence=["Missed step marks on formula derivation"],
                evidence_count=1,
                explanation="Failed to align steps with VTU rubric.",
            ),
        ]
        mock_gaps_resp = StudentLearningGapsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_gaps=3,
            high_severity_count=1,
            moderate_severity_count=2,
            low_severity_count=0,
            gaps=gaps_list,
            top_priority_gap="Concept Gap: Erosion and Dilation",
            generated_at=now_iso,
        )

        mock_perf = StudentPerformanceProfile(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_attempts=5,
            total_questions_attempted=15,
            data_availability="sufficient",
            overall_performance_score=62.0,
            average_mock_score=62.0,
            recent_performance_score=64.0,
            improvement_trend="stable",
            improvement_trend_explanation="Scores are stable across recent attempts.",
            profile_generated_at=now_iso,
        )

        mock_recs = StudentRecommendationsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            learner_state="DEVELOPING",
            total_recommendations=1,
            recommendations=[
                RecommendationItem(
                    id="rec-1",
                    title="Review Morphology Theory",
                    recommendation_type=RecommendationActionEnum.STUDY_CONCEPT,
                    topic="Erosion and Dilation",
                    module="Module 2",
                    difficulty=RecommendationDifficultyEnum.INTERMEDIATE,
                    priority=1,
                    reason="Targeted concept review",
                    learning_gap="Concept Gap",
                    expected_outcome="Score >= 70%",
                    estimated_effort="30 mins",
                )
            ],
            generated_at=now_iso,
        )

        interventions = derive_student_interventions(
            db=self.mock_db,
            student_user=self.student_a1,
            perf=mock_perf,
            gaps=mock_gaps_resp,
            recs=mock_recs,
        )

        types = [item.intervention_type for item in interventions]
        self.assertIn(InterventionTypeEnum.CONCEPT_SUPPORT, types)
        self.assertIn(InterventionTypeEnum.ANSWER_WRITING_SUPPORT, types)
        self.assertIn(InterventionTypeEnum.SCHEME_ALIGNMENT_SUPPORT, types)

        concept_item = next(item for item in interventions if item.intervention_type == InterventionTypeEnum.CONCEPT_SUPPORT)
        self.assertEqual(concept_item.severity, InterventionSeverityEnum.HIGH)
        self.assertEqual(concept_item.priority, 1)
        self.assertIn("Erosion and Dilation", concept_item.reason)
        self.assertIn("Schedule a targeted conceptual remedial tutorial", concept_item.recommended_faculty_action)
        self.assertEqual(concept_item.related_recommendation, "Review Morphology Theory")

    # -------------------------------------------------------------------------
    # 8. High-performing students receive enrichment when appropriate
    # -------------------------------------------------------------------------
    def test_08_high_performing_student_receives_enrichment(self):
        now_iso = datetime.now(timezone.utc).isoformat()
        mock_perf = StudentPerformanceProfile(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_attempts=4,
            total_questions_attempted=12,
            data_availability="sufficient",
            overall_performance_score=86.0,
            average_mock_score=86.0,
            recent_performance_score=88.0,
            improvement_trend="improving",
            improvement_trend_explanation="Scores consistently improving.",
            profile_generated_at=now_iso,
        )
        empty_gaps = StudentLearningGapsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_gaps=0,
            high_severity_count=0,
            moderate_severity_count=0,
            low_severity_count=0,
            gaps=[],
            top_priority_gap=None,
            generated_at=now_iso,
        )
        empty_recs = StudentRecommendationsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            learner_state="HIGH_PERFORMING",
            total_recommendations=0,
            recommendations=[],
            generated_at=now_iso,
        )

        interventions = derive_student_interventions(
            db=self.mock_db,
            student_user=self.student_a1,
            perf=mock_perf,
            gaps=empty_gaps,
            recs=empty_recs,
        )

        types = [item.intervention_type for item in interventions]
        self.assertIn(InterventionTypeEnum.ENRICHMENT_FOR_HIGH_PERFORMER, types)
        enrichment_item = next(item for item in interventions if item.intervention_type == InterventionTypeEnum.ENRICHMENT_FOR_HIGH_PERFORMER)
        self.assertEqual(enrichment_item.severity, InterventionSeverityEnum.LOW)
        self.assertIn("GATE", enrichment_item.recommended_faculty_action)

    # -------------------------------------------------------------------------
    # 9. Insufficient-data students receive diagnostic assessment recommendation
    # -------------------------------------------------------------------------
    def test_09_insufficient_data_student_receives_diagnostic_assessment(self):
        now_iso = datetime.now(timezone.utc).isoformat()
        mock_perf = StudentPerformanceProfile(
            student_id=str(self.student_a2.id),
            full_name=self.student_a2.full_name,
            total_attempts=1,
            total_questions_attempted=3,
            data_availability="insufficient",
            overall_performance_score=50.0,
            average_mock_score=50.0,
            recent_performance_score=50.0,
            improvement_trend="insufficient_data",
            improvement_trend_explanation="Insufficient data (< 2 attempts).",
            profile_generated_at=now_iso,
        )

        interventions = derive_student_interventions(
            db=self.mock_db,
            student_user=self.student_a2,
            perf=mock_perf,
        )

        self.assertEqual(len(interventions), 1)
        diag = interventions[0]
        self.assertEqual(diag.intervention_type, InterventionTypeEnum.GENERAL_DIAGNOSTIC_ASSESSMENT)
        self.assertEqual(diag.priority, 1)
        self.assertEqual(diag.severity, InterventionSeverityEnum.MODERATE)
        self.assertIn("baseline", diag.reason.lower())
        self.assertIn("diagnostic assessment", diag.recommended_faculty_action.lower())

    # -------------------------------------------------------------------------
    # 10. Declining students receive appropriate support
    # -------------------------------------------------------------------------
    def test_10_declining_students_receive_appropriate_support(self):
        now_iso = datetime.now(timezone.utc).isoformat()
        mock_perf = StudentPerformanceProfile(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_attempts=4,
            total_questions_attempted=12,
            data_availability="sufficient",
            overall_performance_score=48.0,
            average_mock_score=48.0,
            recent_performance_score=38.0,  # Below 45 -> CRITICAL severity
            improvement_trend="declining",
            improvement_trend_explanation="Scores consistently dropping across last 3 attempts.",
            profile_generated_at=now_iso,
        )
        empty_gaps = StudentLearningGapsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_gaps=0,
            high_severity_count=0,
            moderate_severity_count=0,
            low_severity_count=0,
            gaps=[],
            top_priority_gap=None,
            generated_at=now_iso,
        )

        interventions = derive_student_interventions(
            db=self.mock_db,
            student_user=self.student_a1,
            perf=mock_perf,
            gaps=empty_gaps,
        )

        consistency_items = [
            item for item in interventions if item.intervention_type == InterventionTypeEnum.CONSISTENCY_SUPPORT
        ]
        self.assertTrue(len(consistency_items) >= 1)
        decline_item = consistency_items[0]
        self.assertEqual(decline_item.priority, 1)
        self.assertEqual(decline_item.severity, InterventionSeverityEnum.CRITICAL)
        self.assertIn("declining", decline_item.reason.lower())
        self.assertIn("academic check-in", decline_item.recommended_faculty_action.lower())

    # -------------------------------------------------------------------------
    # 11. Intervention priority ordering is deterministic
    # -------------------------------------------------------------------------
    def test_11_intervention_priority_ordering_is_deterministic(self):
        now_iso = datetime.now(timezone.utc).isoformat()
        gaps_list = [
            LearningGapItem(
                gap_type=GapTypeEnum.REVISION_GAP,
                gap_type_label="Revision Gap",
                severity=GapSeverityEnum.LOW,
                topic="Sampling",
                module="Module 1",
                priority_score=2.0,
                confidence=GapConfidenceEnum.LOW,
                evidence=[],
                evidence_count=0,
                explanation="Revision recommended",
            ),
            LearningGapItem(
                gap_type=GapTypeEnum.CONCEPT_GAP,
                gap_type_label="Concept Gap",
                severity=GapSeverityEnum.HIGH,
                topic="Fourier Transform",
                module="Module 4",
                priority_score=9.0,
                confidence=GapConfidenceEnum.HIGH,
                evidence=[],
                evidence_count=0,
                explanation="Severe concept gap",
            ),
            LearningGapItem(
                gap_type=GapTypeEnum.APPLICATION_GAP,
                gap_type_label="Application Gap",
                severity=GapSeverityEnum.MODERATE,
                topic="Filtering",
                module="Module 2",
                priority_score=6.0,
                confidence=GapConfidenceEnum.MEDIUM,
                evidence=[],
                evidence_count=0,
                explanation="Moderate numerical gap",
            ),
        ]
        mock_gaps_resp = StudentLearningGapsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_gaps=3,
            high_severity_count=1,
            moderate_severity_count=1,
            low_severity_count=1,
            gaps=gaps_list,
            top_priority_gap="Concept Gap: Fourier Transform",
            generated_at=now_iso,
        )

        mock_perf = StudentPerformanceProfile(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_attempts=5,
            total_questions_attempted=15,
            data_availability="sufficient",
            overall_performance_score=60.0,
            average_mock_score=60.0,
            recent_performance_score=60.0,
            improvement_trend="stable",
            improvement_trend_explanation="Scores stable across attempts.",
            profile_generated_at=now_iso,
        )

        interventions = derive_student_interventions(
            db=self.mock_db,
            student_user=self.student_a1,
            perf=mock_perf,
            gaps=mock_gaps_resp,
        )

        # Priorities must be strictly monotonically non-decreasing (1 <= 2 <= 3)
        priorities = [item.priority for item in interventions]
        self.assertEqual(priorities, sorted(priorities))

        # Check that Priority 1 items have higher severity than Priority 2
        p1 = [item for item in interventions if item.priority == 1]
        p2 = [item for item in interventions if item.priority == 2]
        self.assertTrue(len(p1) >= 1)
        self.assertTrue(len(p2) >= 1)
        self.assertIn(p1[0].severity, [InterventionSeverityEnum.CRITICAL, InterventionSeverityEnum.HIGH])
        self.assertEqual(p2[0].severity, InterventionSeverityEnum.MODERATE)

    # -------------------------------------------------------------------------
    # 12. Authentication secrets never appear in intervention payloads
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.intervention_service.list_students_by_college")
    @patch("app.api.teacher.intervention_service.get_student_by_user_id")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    def test_12_authentication_secrets_never_appear_in_intervention_payloads(
        self, mock_ra, mock_ga, mock_pa, mock_get_student, mock_list_students
    ):
        self._setup_dependencies(self.teacher_a)
        mock_list_students.return_value = [self.student_a1]
        mock_get_student.return_value = self.student_a1

        att1 = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=70.0)
        mock_pa.return_value = [att1]
        mock_ga.return_value = [att1]
        mock_ra.return_value = [att1]

        # Check cohort feed
        res1 = self.client.get("/api/v1/teacher/interventions")
        self.assertEqual(res1.status_code, 200)
        raw_cohort = res1.text.lower()
        self.assertNotIn("hashed_password", raw_cohort)
        self.assertNotIn("secret_password", raw_cohort)
        self.assertNotIn("verification_token", raw_cohort)
        self.assertNotIn("reset_token", raw_cohort)

        # Check individual student dossier
        res2 = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/interventions")
        self.assertEqual(res2.status_code, 200)
        raw_detail = res2.text.lower()
        self.assertNotIn("hashed_password", raw_detail)
        self.assertNotIn("secret_password", raw_detail)
        self.assertNotIn("verification_token", raw_detail)
        self.assertNotIn("reset_token", raw_detail)

    # -------------------------------------------------------------------------
    # 13. Filters remain institution scoped
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.intervention_service.list_students_by_college")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    def test_13_filters_remain_institution_scoped(
        self, mock_ra, mock_ga, mock_pa, mock_list_students
    ):
        self._setup_dependencies(self.teacher_a)
        mock_list_students.return_value = [self.student_a1, self.student_a2]

        att1 = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=88.0)
        att2 = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=84.0)

        def _attempts_side_effect(db, sid, *args, **kwargs):
            if sid == self.student_a1.id:
                return [att1, att2]
            return []

        mock_pa.side_effect = _attempts_side_effect
        mock_ga.side_effect = _attempts_side_effect
        mock_ra.side_effect = _attempts_side_effect

        # Filter by branch=CSE
        res_branch = self.client.get("/api/v1/teacher/interventions?branch=CSE")
        self.assertEqual(res_branch.status_code, 200)
        data_branch = res_branch.json()
        for item in data_branch["interventions"]:
            self.assertEqual(item["branch"], "CSE")

        # Filter by search
        res_search = self.client.get(f"/api/v1/teacher/interventions?search={self.student_a1.student_profile.usn}")
        self.assertEqual(res_search.status_code, 200)
        data_search = res_search.json()
        for item in data_search["interventions"]:
            self.assertEqual(item["usn"], self.student_a1.student_profile.usn)

    # -------------------------------------------------------------------------
    # 14. Existing Phase 37 endpoints remain functional
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.service.list_students_by_college")
    @patch("app.api.teacher.service.get_student_by_user_id")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.teacher.service.get_attempts_for_student")
    def test_14_existing_phase37_endpoints_remain_functional(
        self, mock_ta, mock_ra, mock_ga, mock_pa, mock_get_student, mock_list_students
    ):
        self._setup_dependencies(self.teacher_a)
        mock_list_students.return_value = [self.student_a1]
        mock_get_student.return_value = self.student_a1

        att1 = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=85.0)
        mock_pa.return_value = [att1]
        mock_ga.return_value = [att1]
        mock_ra.return_value = [att1]
        mock_ta.return_value = [att1]

        # 1. Summary
        res_sum = self.client.get("/api/v1/teacher/dashboard/summary")
        self.assertEqual(res_sum.status_code, 200)
        data_sum = res_sum.json()
        self.assertIn("learner_distribution", data_sum)

        # 2. Students list
        res_list = self.client.get("/api/v1/teacher/students")
        self.assertEqual(res_list.status_code, 200)
        data_list = res_list.json()
        self.assertIn("students", data_list)

        # 3. Student detail
        res_detail = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}")
        self.assertEqual(res_detail.status_code, 200)
        data_detail = res_detail.json()
        self.assertIn("academic_profile", data_detail)
        self.assertIn("performance_profile", data_detail)
        self.assertIn("learner_profile", data_detail)
        self.assertIn("learning_gaps", data_detail)
        self.assertIn("recommendations", data_detail)
        self.assertIn("progress", data_detail)


if __name__ == "__main__":
    unittest.main()
