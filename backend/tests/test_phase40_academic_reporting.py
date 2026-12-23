"""
tests/test_phase40_academic_reporting.py
-----------------------------------------
Phase 40 — Academic Reporting & Intelligence Export Test Suite.

Comprehensive verification of:
  1.  Teacher can generate own student 360° academic report
  2.  Cross-institution student report returns 403 Forbidden
  3.  Teacher can generate own cohort academic report
  4.  Cohort report is strictly institution scoped (no cross-college data)
  5.  Student role cannot access reporting endpoints (403 Forbidden)
  6.  Unauthenticated access returns 401 Unauthorized
  7.  Student report aggregates verified Phase 33–39 intelligence
  8.  Insufficient-data students handled correctly (no fabricated zeros)
  9.  Cohort filters remain strictly institution scoped
  10. Date filters (from_date, to_date) work correctly
  11. JSON export endpoints return downloadable attachment with safe filenames
  12. Authentication secrets never appear in report payloads or exports
  13. High-performing students identified correctly for academic enrichment
  14. Intervention outcomes represented with supportive non-causal language
  15. Existing Phase 37–39 endpoints remain functional
"""

from __future__ import annotations

import json
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, List, Optional
from unittest.mock import MagicMock, patch

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.api.auth.dependencies import get_current_active_user, require_teacher
from app.api.teacher.router import router as teacher_router
from app.core.roles import AccountStatus, UserRole
from app.database.database import get_db
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.faculty_intervention import FacultyIntervention
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User
from app.database.schemas.faculty_intervention import (
    FacultyInterventionItem,
    InstitutionInterventionHistoryResponse,
    InterventionOutcomeItem,
    StudentInterventionHistoryResponse,
    StudentInterventionOutcomesResponse,
    TrackedInterventionItem,
)
from app.database.schemas.learning_gaps import (
    LearningGapItem,
    StudentLearningGapsResponse,
)
from app.database.schemas.recommendations import (
    RecommendationItem,
    StudentRecommendationsResponse,
)


def make_test_app() -> FastAPI:
    app = FastAPI()
    app.include_router(teacher_router, prefix="/api/v1")
    return app


def _make_institution(name: str = "Arya Institute of Technology", code: str = "AIT") -> Institution:
    inst = MagicMock(spec=Institution)
    inst.id = uuid.uuid4()
    inst.name = name
    inst.code = code
    inst.is_active = True
    return inst


def _make_student(
    name: str = "Student One",
    college_id: uuid.UUID | None = None,
    usn: str = "1AI21CS001",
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
    u.verification_token = "secret_verification_token_phase40"
    u.reset_token = "secret_reset_token_phase40"

    sp = MagicMock(spec=StudentProfile)
    sp.usn = usn
    sp.branch = branch
    sp.semester = semester
    sp.section = section
    sp.academic_year = "2024-2025"
    u.student_profile = sp
    u.institution = None
    return u


def _make_teacher(college_id: uuid.UUID | None = None, name: str = "Prof Smith") -> User:
    t = MagicMock(spec=User)
    t.id = uuid.uuid4()
    t.full_name = name
    t.email = f"{name.lower().replace(' ', '_')}@institution.edu"
    t.role = UserRole.TEACHER
    t.college_id = college_id
    t.is_active = True
    t.is_verified = True
    t.status = AccountStatus.ACTIVE
    t.hashed_password = "hashed_teacher_secret_password"
    t.verification_token = None
    t.reset_token = None
    t.student_profile = None
    t.teacher_profile = MagicMock()
    t.institution = None
    return t


def _make_attempt(
    student_id: uuid.UUID,
    college_id: uuid.UUID | None,
    score_pct: float = 75.0,
    topic: str = "Morphological Transforms",
    subject: str = "Digital Image Processing",
    created_at: datetime | None = None,
) -> EvaluationAttempt:
    att = MagicMock(spec=EvaluationAttempt)
    att.id = uuid.uuid4()
    att.student_id = student_id
    att.college_id = college_id
    att.estimated_marks = int(score_pct / 10)
    att.maximum_marks = 10
    att.score_percentage = score_pct
    att.percentage = score_pct
    att.score = score_pct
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
    }
    att.topic_breakdown = {
        topic: score_pct,
    }
    return att


def _make_mock_history(student: User) -> StudentInterventionHistoryResponse:
    return StudentInterventionHistoryResponse(
        student_id=str(student.id),
        full_name=student.full_name,
        usn=student.student_profile.usn,
        total_interventions=0,
        active_count=0,
        completed_count=0,
        dismissed_count=0,
        interventions=[],
    )


def _make_mock_outcomes(student: User) -> StudentInterventionOutcomesResponse:
    return StudentInterventionOutcomesResponse(
        student_id=str(student.id),
        full_name=student.full_name,
        usn=student.student_profile.usn,
        completed_intervention_count=0,
        improved_count=0,
        stable_count=0,
        declined_count=0,
        insufficient_data_count=0,
        average_score_before=None,
        average_score_after=None,
        average_delta=None,
        outcome_confidence="INSUFFICIENT_DATA",
        data_sufficiency="insufficient",
        outcomes=[],
        evaluated_at=datetime.now(timezone.utc).isoformat(),
    )


def _make_mock_inst_history(inst_id: uuid.UUID) -> InstitutionInterventionHistoryResponse:
    return InstitutionInterventionHistoryResponse(
        institution_id=str(inst_id),
        total_count=0,
        filtered_count=0,
        interventions=[],
    )


class TestPhase40AcademicReporting(unittest.TestCase):
    """
    Test suite for Phase 40 Academic Reporting & Intelligence Export.
    """

    def setUp(self):
        self.app = make_test_app()
        self.client = TestClient(self.app, raise_server_exceptions=True)
        self.mock_db = MagicMock()

        self.inst_a = _make_institution("Arya Institute of Technology", "AIT")
        self.inst_b = _make_institution("Bharath Engineering College", "BEC")

        self.teacher_a = _make_teacher(college_id=self.inst_a.id, name="Prof Arya")
        self.teacher_a.institution = self.inst_a
        self.teacher_b = _make_teacher(college_id=self.inst_b.id, name="Prof Bharath")
        self.teacher_b.institution = self.inst_b

        self.student_a1 = _make_student("Student A1", self.inst_a.id, "1AI21CS001", "CSE", 6, "A")
        self.student_a1.institution = self.inst_a
        self.student_a2 = _make_student("Student A2 (High)", self.inst_a.id, "1AI21CS002", "CSE", 6, "A")
        self.student_a2.institution = self.inst_a

        self.student_b1 = _make_student("Student B1", self.inst_b.id, "1BC21EC001", "ECE", 4, "A")
        self.student_b1.institution = self.inst_b

        # db.get side effect
        def _db_get(model, obj_id):
            if model == Institution:
                if str(obj_id) == str(self.inst_a.id):
                    return self.inst_a
                if str(obj_id) == str(self.inst_b.id):
                    return self.inst_b
            if model == User:
                if str(obj_id) == str(self.student_a1.id):
                    return self.student_a1
                if str(obj_id) == str(self.student_a2.id):
                    return self.student_a2
                if str(obj_id) == str(self.student_b1.id):
                    return self.student_b1
            return None

        self.mock_db.get.side_effect = _db_get

        # Phase 50: Scope teacher_a to Institution A assigned students only
        self._assign_rep_patcher = patch(
            "app.api.teacher.report_service.get_teacher_assigned_student_ids",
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
        self._assign_int_patcher = patch(
            "app.api.teacher.intervention_service.get_teacher_assigned_student_ids",
            side_effect=lambda db, user: (
                {self.student_a1.id, self.student_a2.id}
                if user.id == self.teacher_a.id
                else set()
            ),
        )
        self._assign_rep_patcher.start()
        self._assign_svc_patcher.start()
        self._assign_int_patcher.start()

    def tearDown(self):
        self._assign_rep_patcher.stop()
        self._assign_svc_patcher.stop()
        self._assign_int_patcher.stop()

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
    # 1. Teacher can generate own student report
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.report_service.get_student_by_user_id")
    @patch("app.api.teacher.report_service.get_attempts_for_student")
    @patch("app.api.teacher.report_service.detect_learning_gaps")
    @patch("app.api.teacher.report_service.generate_recommendations")
    @patch("app.api.teacher.report_service.derive_student_interventions")
    @patch("app.api.teacher.report_service.get_student_intervention_history")
    @patch("app.api.teacher.report_service.calculate_student_intervention_outcomes")
    def test_01_teacher_can_generate_own_student_report(
        self,
        mock_outcomes,
        mock_history,
        mock_derive_invs,
        mock_recs,
        mock_gaps,
        mock_attempts,
        mock_get_student,
    ):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        att1 = _make_attempt(self.student_a1.id, self.inst_a.id, 55.0, created_at=datetime.now(timezone.utc) - timedelta(days=10))
        att2 = _make_attempt(self.student_a1.id, self.inst_a.id, 68.0, created_at=datetime.now(timezone.utc) - timedelta(days=2))
        mock_attempts.return_value = [att1, att2]

        mock_gaps.return_value = StudentLearningGapsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_gaps=0,
            high_severity_count=0,
            moderate_severity_count=0,
            low_severity_count=0,
            gaps=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_recs.return_value = StudentRecommendationsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            learner_state="DEVELOPING",
            total_recommendations=0,
            recommendations=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_derive_invs.return_value = []
        mock_history.return_value = _make_mock_history(self.student_a1)
        mock_outcomes.return_value = _make_mock_outcomes(self.student_a1)

        res = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/academic-report")
        self.assertEqual(res.status_code, 200)

        data = res.json()
        self.assertIn("report_metadata", data)
        self.assertIn("student_identity", data)
        self.assertIn("performance_summary", data)
        self.assertIn("learner_classification", data)
        self.assertIn("learning_gaps", data)
        self.assertIn("personalized_recommendations", data)
        self.assertIn("faculty_interventions", data)
        self.assertIn("intervention_history", data)

        self.assertEqual(data["student_identity"]["id"], str(self.student_a1.id))
        self.assertEqual(data["student_identity"]["usn"], "1AI21CS001")
        self.assertEqual(data["report_metadata"]["report_type"], "STUDENT_360_ACADEMIC_REPORT")
        self.assertEqual(data["report_metadata"]["evaluation_count"], 2)

    # -------------------------------------------------------------------------
    # 2. Cross-institution student report returns 403 Forbidden
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.report_service.get_student_by_user_id")
    def test_02_cross_institution_student_report_forbidden(self, mock_get_student):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_b1  # College B student

        res = self.client.get(f"/api/v1/teacher/students/{self.student_b1.id}/academic-report")
        self.assertEqual(res.status_code, 403)
        self.assertIn("Access forbidden", res.json()["detail"])

    # -------------------------------------------------------------------------
    # 3. Teacher can generate own cohort report
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.report_service.list_students_by_college")
    @patch("app.api.teacher.report_service.get_attempts_for_student")
    @patch("app.api.teacher.report_service.detect_learning_gaps")
    @patch("app.api.teacher.report_service.get_institution_intervention_history")
    @patch("app.api.teacher.report_service.calculate_student_intervention_outcomes")
    def test_03_teacher_can_generate_own_cohort_report(
        self,
        mock_outcomes,
        mock_inst_history,
        mock_gaps,
        mock_attempts,
        mock_list_students,
    ):
        self._setup_dependencies(self.teacher_a)
        mock_list_students.return_value = [self.student_a1, self.student_a2]

        att1 = _make_attempt(self.student_a1.id, self.inst_a.id, 62.0)
        att2 = _make_attempt(self.student_a1.id, self.inst_a.id, 65.0)
        mock_attempts.return_value = [att1, att2]

        mock_gaps.return_value = StudentLearningGapsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_gaps=0,
            high_severity_count=0,
            moderate_severity_count=0,
            low_severity_count=0,
            gaps=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_inst_history.return_value = _make_mock_inst_history(self.inst_a.id)
        mock_outcomes.return_value = _make_mock_outcomes(self.student_a1)

        res = self.client.get("/api/v1/teacher/reports/cohort")
        self.assertEqual(res.status_code, 200)

        data = res.json()
        self.assertEqual(data["report_metadata"]["report_type"], "COHORT_ACADEMIC_REPORT")
        self.assertEqual(data["institution_id"], str(self.inst_a.id))
        self.assertEqual(data["cohort_summary"]["total_students"], 2)
        self.assertIn("learner_distribution", data)
        self.assertIn("common_learning_gaps", data)
        self.assertIn("performance_trajectory_distribution", data)
        self.assertIn("intervention_statistics", data)
        self.assertIn("intervention_outcome_summary", data)

    # -------------------------------------------------------------------------
    # 4. Cohort report strictly institution scoped (no cross-college data)
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.report_service.list_students_by_college")
    @patch("app.api.teacher.report_service.get_attempts_for_student")
    @patch("app.api.teacher.report_service.detect_learning_gaps")
    @patch("app.api.teacher.report_service.get_institution_intervention_history")
    @patch("app.api.teacher.report_service.calculate_student_intervention_outcomes")
    def test_04_cohort_report_strictly_institution_scoped(
        self,
        mock_outcomes,
        mock_inst_history,
        mock_gaps,
        mock_attempts,
        mock_list_students,
    ):
        self._setup_dependencies(self.teacher_a)
        mock_list_students.return_value = [self.student_a1]
        mock_attempts.return_value = []
        mock_gaps.return_value = StudentLearningGapsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_gaps=0,
            high_severity_count=0,
            moderate_severity_count=0,
            low_severity_count=0,
            gaps=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_inst_history.return_value = _make_mock_inst_history(self.inst_a.id)

        res = self.client.get("/api/v1/teacher/reports/cohort")
        self.assertEqual(res.status_code, 200)

        # Assert list_students_by_college was called with teacher_a college_id
        mock_list_students.assert_called_once_with(self.mock_db, self.inst_a.id)

        data = res.json()
        self.assertEqual(data["institution_id"], str(self.inst_a.id))
        self.assertEqual(data["cohort_summary"]["total_students"], 1)

    # -------------------------------------------------------------------------
    # 5. Student role cannot access reporting endpoints (403 Forbidden)
    # -------------------------------------------------------------------------
    def test_05_student_role_cannot_access_reporting_endpoints(self):
        self.app.dependency_overrides[get_db] = lambda: self.mock_db
        self.app.dependency_overrides[get_current_active_user] = lambda: self.student_a1

        res1 = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/academic-report")
        self.assertEqual(res1.status_code, 403)

        res2 = self.client.get("/api/v1/teacher/reports/cohort")
        self.assertEqual(res2.status_code, 403)

    # -------------------------------------------------------------------------
    # 6. Unauthenticated access returns 401 Unauthorized
    # -------------------------------------------------------------------------
    def test_06_unauthenticated_access_returns_401(self):
        self._setup_dependencies(None)

        res1 = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/academic-report")
        self.assertEqual(res1.status_code, 401)

        res2 = self.client.get("/api/v1/teacher/reports/cohort")
        self.assertEqual(res2.status_code, 401)

    # -------------------------------------------------------------------------
    # 7. Student report contains Phase 33–39 intelligence
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.report_service.get_student_by_user_id")
    @patch("app.api.teacher.report_service.get_attempts_for_student")
    @patch("app.api.teacher.report_service.detect_learning_gaps")
    @patch("app.api.teacher.report_service.generate_recommendations")
    @patch("app.api.teacher.report_service.derive_student_interventions")
    @patch("app.api.teacher.report_service.get_student_intervention_history")
    @patch("app.api.teacher.report_service.calculate_student_intervention_outcomes")
    def test_07_student_report_contains_phases_33_to_39_intelligence(
        self,
        mock_outcomes,
        mock_history,
        mock_derive_invs,
        mock_recs,
        mock_gaps,
        mock_attempts,
        mock_get_student,
    ):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        att1 = _make_attempt(self.student_a1.id, self.inst_a.id, 70.0, created_at=datetime.now(timezone.utc) - timedelta(days=12))
        att2 = _make_attempt(self.student_a1.id, self.inst_a.id, 82.0, created_at=datetime.now(timezone.utc) - timedelta(days=2))
        mock_attempts.return_value = [att1, att2]

        mock_gaps.return_value = StudentLearningGapsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_gaps=0,
            high_severity_count=0,
            moderate_severity_count=0,
            low_severity_count=0,
            gaps=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_recs.return_value = StudentRecommendationsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            learner_state="GOOD",
            total_recommendations=0,
            recommendations=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_derive_invs.return_value = []
        mock_history.return_value = _make_mock_history(self.student_a1)
        mock_outcomes.return_value = _make_mock_outcomes(self.student_a1)

        res = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/academic-report")
        self.assertEqual(res.status_code, 200)

        data = res.json()
        # Phase 33 metrics
        self.assertIsNotNone(data["performance_summary"]["overall_score"])
        self.assertIsNotNone(data["performance_summary"]["recent_score"])
        self.assertIn(data["performance_summary"]["trend"], ["improving", "stable", "declining"])

        # Phase 34 classification
        self.assertIn("classification", data["learner_classification"])
        self.assertIn("confidence", data["learner_classification"])
        self.assertIn("rationale", data["learner_classification"])

        # Phase 35, 36, 38, 39 structures
        self.assertIsInstance(data["learning_gaps"], list)
        self.assertIsInstance(data["personalized_recommendations"], list)
        self.assertIsInstance(data["faculty_interventions"], list)
        self.assertIsInstance(data["intervention_history"], list)

    # -------------------------------------------------------------------------
    # 8. Insufficient-data students handled correctly (no fabricated zeros)
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.report_service.get_student_by_user_id")
    @patch("app.api.teacher.report_service.get_attempts_for_student")
    @patch("app.api.teacher.report_service.detect_learning_gaps")
    @patch("app.api.teacher.report_service.generate_recommendations")
    @patch("app.api.teacher.report_service.derive_student_interventions")
    @patch("app.api.teacher.report_service.get_student_intervention_history")
    def test_08_insufficient_data_students_represented_correctly(
        self,
        mock_history,
        mock_derive_invs,
        mock_recs,
        mock_gaps,
        mock_attempts,
        mock_get_student,
    ):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        # 0 evaluation attempts
        mock_attempts.return_value = []
        mock_gaps.return_value = StudentLearningGapsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_gaps=0,
            high_severity_count=0,
            moderate_severity_count=0,
            low_severity_count=0,
            gaps=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_recs.return_value = StudentRecommendationsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            learner_state="INSUFFICIENT_DATA",
            total_recommendations=0,
            recommendations=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_derive_invs.return_value = []
        mock_history.return_value = _make_mock_history(self.student_a1)

        res = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/academic-report")
        self.assertEqual(res.status_code, 200)

        data = res.json()
        self.assertEqual(data["report_metadata"]["data_sufficiency"], "insufficient")
        self.assertIsNone(data["performance_summary"]["overall_score"])
        self.assertIsNone(data["performance_summary"]["recent_score"])
        self.assertEqual(data["performance_summary"]["trend"], "insufficient_data")
        self.assertEqual(data["learner_classification"]["classification"], "INSUFFICIENT_DATA")

    # -------------------------------------------------------------------------
    # 9. Cohort filters remain strictly institution scoped
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.report_service.list_students_by_college")
    @patch("app.api.teacher.report_service.get_attempts_for_student")
    @patch("app.api.teacher.report_service.detect_learning_gaps")
    @patch("app.api.teacher.report_service.get_institution_intervention_history")
    @patch("app.api.teacher.report_service.calculate_student_intervention_outcomes")
    def test_09_cohort_filters_remain_institution_scoped(
        self,
        mock_outcomes,
        mock_inst_history,
        mock_gaps,
        mock_attempts,
        mock_list_students,
    ):
        self._setup_dependencies(self.teacher_a)
        mock_list_students.return_value = [self.student_a1]
        mock_attempts.return_value = []
        mock_gaps.return_value = StudentLearningGapsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_gaps=0,
            high_severity_count=0,
            moderate_severity_count=0,
            low_severity_count=0,
            gaps=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_inst_history.return_value = _make_mock_inst_history(self.inst_a.id)

        res = self.client.get("/api/v1/teacher/reports/cohort?branch=CSE&semester=6&section=A")
        self.assertEqual(res.status_code, 200)

        data = res.json()
        self.assertEqual(data["filters_applied"]["branch"], "CSE")
        self.assertEqual(data["filters_applied"]["semester"], 6)
        self.assertEqual(data["filters_applied"]["section"], "A")
        self.assertEqual(data["institution_id"], str(self.inst_a.id))

    # -------------------------------------------------------------------------
    # 10. Date filters work correctly
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.report_service.get_student_by_user_id")
    @patch("app.api.teacher.report_service.get_attempts_for_student")
    @patch("app.api.teacher.report_service.detect_learning_gaps")
    @patch("app.api.teacher.report_service.generate_recommendations")
    @patch("app.api.teacher.report_service.derive_student_interventions")
    @patch("app.api.teacher.report_service.get_student_intervention_history")
    @patch("app.api.teacher.report_service.calculate_student_intervention_outcomes")
    def test_10_date_filters_applied_correctly(
        self,
        mock_outcomes,
        mock_history,
        mock_derive_invs,
        mock_recs,
        mock_gaps,
        mock_attempts,
        mock_get_student,
    ):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        att1 = _make_attempt(self.student_a1.id, self.inst_a.id, 75.0, created_at=datetime(2026, 8, 15, tzinfo=timezone.utc))
        att2 = _make_attempt(self.student_a1.id, self.inst_a.id, 85.0, created_at=datetime(2026, 9, 5, tzinfo=timezone.utc))
        mock_attempts.return_value = [att1, att2]

        mock_gaps.return_value = StudentLearningGapsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_gaps=0,
            high_severity_count=0,
            moderate_severity_count=0,
            low_severity_count=0,
            gaps=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_recs.return_value = StudentRecommendationsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            learner_state="GOOD",
            total_recommendations=0,
            recommendations=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_derive_invs.return_value = []
        mock_history.return_value = _make_mock_history(self.student_a1)
        mock_outcomes.return_value = _make_mock_outcomes(self.student_a1)

        res = self.client.get(
            f"/api/v1/teacher/students/{self.student_a1.id}/academic-report?from_date=2026-09-01&to_date=2026-09-30"
        )
        self.assertEqual(res.status_code, 200)

        data = res.json()
        self.assertEqual(data["report_metadata"]["from_date"], "2026-09-01")
        self.assertEqual(data["report_metadata"]["to_date"], "2026-09-30")
        self.assertEqual(data["report_metadata"]["evaluation_count"], 1)

    # -------------------------------------------------------------------------
    # 11. JSON export endpoints return downloadable attachment with safe filenames
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.report_service.get_student_by_user_id")
    @patch("app.api.teacher.report_service.get_attempts_for_student")
    @patch("app.api.teacher.report_service.detect_learning_gaps")
    @patch("app.api.teacher.report_service.generate_recommendations")
    @patch("app.api.teacher.report_service.derive_student_interventions")
    @patch("app.api.teacher.report_service.get_student_intervention_history")
    @patch("app.api.teacher.report_service.list_students_by_college")
    @patch("app.api.teacher.report_service.get_institution_intervention_history")
    def test_11_json_export_endpoints_return_attachment(
        self,
        mock_inst_history,
        mock_list_students,
        mock_history,
        mock_derive_invs,
        mock_recs,
        mock_gaps,
        mock_attempts,
        mock_get_student,
    ):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1
        mock_attempts.return_value = []
        mock_gaps.return_value = StudentLearningGapsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_gaps=0,
            high_severity_count=0,
            moderate_severity_count=0,
            low_severity_count=0,
            gaps=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_recs.return_value = StudentRecommendationsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            learner_state="INSUFFICIENT_DATA",
            total_recommendations=0,
            recommendations=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_derive_invs.return_value = []
        mock_history.return_value = _make_mock_history(self.student_a1)

        # Student export
        res1 = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/academic-report/export")
        self.assertEqual(res1.status_code, 200)
        self.assertEqual(res1.headers["content-type"], "application/json")
        disposition1 = res1.headers.get("content-disposition", "")
        self.assertIn("attachment", disposition1)
        self.assertIn("academic_report_1AI21CS001_", disposition1)

        # Cohort export
        mock_list_students.return_value = [self.student_a1]
        mock_inst_history.return_value = _make_mock_inst_history(self.inst_a.id)

        res2 = self.client.get("/api/v1/teacher/reports/cohort/export")
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(res2.headers["content-type"], "application/json")
        disposition2 = res2.headers.get("content-disposition", "")
        self.assertIn("attachment", disposition2)
        self.assertIn("cohort_report_", disposition2)

    # -------------------------------------------------------------------------
    # 12. Authentication secrets never appear in report payloads or exports
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.report_service.get_student_by_user_id")
    @patch("app.api.teacher.report_service.get_attempts_for_student")
    @patch("app.api.teacher.report_service.detect_learning_gaps")
    @patch("app.api.teacher.report_service.generate_recommendations")
    @patch("app.api.teacher.report_service.derive_student_interventions")
    @patch("app.api.teacher.report_service.get_student_intervention_history")
    def test_12_zero_credential_leakage(
        self,
        mock_history,
        mock_derive_invs,
        mock_recs,
        mock_gaps,
        mock_attempts,
        mock_get_student,
    ):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1
        mock_attempts.return_value = []
        mock_gaps.return_value = StudentLearningGapsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_gaps=0,
            high_severity_count=0,
            moderate_severity_count=0,
            low_severity_count=0,
            gaps=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_recs.return_value = StudentRecommendationsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            learner_state="INSUFFICIENT_DATA",
            total_recommendations=0,
            recommendations=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_derive_invs.return_value = []
        mock_history.return_value = _make_mock_history(self.student_a1)

        res = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/academic-report")
        body_text = res.text
        self.assertNotIn("hashed_password", body_text)
        self.assertNotIn("secret_verification_token", body_text)
        self.assertNotIn("secret_reset_token", body_text)
        self.assertNotIn("hashed_secret_password_super_secure_999", body_text)

        res_export = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/academic-report/export")
        export_text = res_export.text
        self.assertNotIn("hashed_password", export_text)
        self.assertNotIn("secret_verification_token", export_text)

    # -------------------------------------------------------------------------
    # 13. High-performing students appear correctly for enrichment
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.report_service.list_students_by_college")
    @patch("app.api.teacher.report_service.get_attempts_for_student")
    @patch("app.api.teacher.report_service.detect_learning_gaps")
    @patch("app.api.teacher.report_service.get_institution_intervention_history")
    @patch("app.api.teacher.report_service.calculate_student_intervention_outcomes")
    def test_13_high_performing_students_appear_for_enrichment(
        self,
        mock_outcomes,
        mock_inst_history,
        mock_gaps,
        mock_attempts,
        mock_list_students,
    ):
        self._setup_dependencies(self.teacher_a)
        mock_list_students.return_value = [self.student_a2]

        att1 = _make_attempt(self.student_a2.id, self.inst_a.id, 88.0, created_at=datetime.now(timezone.utc) - timedelta(days=10))
        att2 = _make_attempt(self.student_a2.id, self.inst_a.id, 92.0, created_at=datetime.now(timezone.utc) - timedelta(days=1))
        mock_attempts.return_value = [att1, att2]

        mock_gaps.return_value = StudentLearningGapsResponse(
            student_id=str(self.student_a2.id),
            full_name=self.student_a2.full_name,
            total_gaps=0,
            high_severity_count=0,
            moderate_severity_count=0,
            low_severity_count=0,
            gaps=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_inst_history.return_value = _make_mock_inst_history(self.inst_a.id)
        mock_outcomes.return_value = _make_mock_outcomes(self.student_a2)

        res = self.client.get("/api/v1/teacher/reports/cohort")
        self.assertEqual(res.status_code, 200)

        data = res.json()
        high_performers = data["high_performing_students"]
        self.assertTrue(len(high_performers) >= 1)
        self.assertEqual(high_performers[0]["student_id"], str(self.student_a2.id))
        self.assertIn("enrichment_opportunity", high_performers[0])
        self.assertTrue(len(high_performers[0]["enrichment_opportunity"]) > 0)

    # -------------------------------------------------------------------------
    # 14. Intervention outcomes represented without causal claims
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.report_service.get_student_by_user_id")
    @patch("app.api.teacher.report_service.get_attempts_for_student")
    @patch("app.api.teacher.report_service.detect_learning_gaps")
    @patch("app.api.teacher.report_service.generate_recommendations")
    @patch("app.api.teacher.report_service.derive_student_interventions")
    @patch("app.api.teacher.report_service.get_student_intervention_history")
    @patch("app.api.teacher.report_service.calculate_student_intervention_outcomes")
    def test_14_intervention_outcomes_represented_non_causally(
        self,
        mock_outcomes,
        mock_history,
        mock_derive_invs,
        mock_recs,
        mock_gaps,
        mock_attempts,
        mock_get_student,
    ):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        att1 = _make_attempt(self.student_a1.id, self.inst_a.id, 50.0)
        att2 = _make_attempt(self.student_a1.id, self.inst_a.id, 75.0)
        mock_attempts.return_value = [att1, att2]

        mock_gaps.return_value = StudentLearningGapsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            total_gaps=0,
            high_severity_count=0,
            moderate_severity_count=0,
            low_severity_count=0,
            gaps=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_recs.return_value = StudentRecommendationsResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            learner_state="DEVELOPING",
            total_recommendations=0,
            recommendations=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        mock_derive_invs.return_value = []
        mock_history.return_value = _make_mock_history(self.student_a1)

        outcome_item = InterventionOutcomeItem(
            intervention_id=str(uuid.uuid4()),
            intervention_type="CONCEPT_REMEDY",
            topic="Morphological Transforms",
            severity="HIGH",
            status="COMPLETED",
            completed_at=datetime.now(timezone.utc).isoformat(),
            attempts_before_count=1,
            attempts_after_count=1,
            average_score_before=50.0,
            average_score_after=75.0,
            score_delta=25.0,
            outcome_category="IMPROVED",
            trajectory_change="improving",
            topic_score_before=50.0,
            topic_score_after=75.0,
            topic_delta=25.0,
            explanation="Observational shift detected following pedagogical remediation.",
        )
        mock_outcomes.return_value = StudentInterventionOutcomesResponse(
            student_id=str(self.student_a1.id),
            full_name=self.student_a1.full_name,
            usn="1AI21CS001",
            completed_intervention_count=1,
            improved_count=1,
            stable_count=0,
            declined_count=0,
            insufficient_data_count=0,
            average_score_before=50.0,
            average_score_after=75.0,
            average_delta=25.0,
            outcome_confidence="HIGH",
            data_sufficiency="sufficient",
            outcomes=[outcome_item],
            evaluated_at=datetime.now(timezone.utc).isoformat(),
        )

        res = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/academic-report")
        self.assertEqual(res.status_code, 200)

        data = res.json()
        outcomes = data.get("intervention_outcomes")
        self.assertIsNotNone(outcomes)
        self.assertEqual(len(outcomes["outcomes"]), 1)

        first_outcome = outcomes["outcomes"][0]
        self.assertEqual(first_outcome["outcome_category"], "IMPROVED")
        self.assertAlmostEqual(first_outcome["score_delta"], 25.0, places=1)

        outcomes_json = json.dumps(outcomes)
        self.assertNotIn("caused by intervention", outcomes_json.lower())
        self.assertNotIn("intervention guaranteed", outcomes_json.lower())

    # -------------------------------------------------------------------------
    # 15. Existing Phase 37–39 endpoints remain functional
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.service.list_students_by_college")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    @patch("app.api.teacher.intervention_service.list_students_by_college")
    @patch("app.api.teacher.tracking_service.get_institution_intervention_history")
    def test_15_existing_phase37_to_39_endpoints_remain_functional(
        self,
        mock_tracking_hist,
        mock_int_students,
        mock_ra,
        mock_ga,
        mock_pa,
        mock_svc_students,
    ):
        self._setup_dependencies(self.teacher_a)

        mock_svc_students.return_value = [self.student_a1]
        mock_int_students.return_value = [self.student_a1]
        att = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=80.0)
        mock_pa.return_value = [att]
        mock_ga.return_value = [att]
        mock_ra.return_value = [att]

        mock_tracking_hist.return_value = InstitutionInterventionHistoryResponse(
            institution_id=str(self.inst_a.id),
            total_count=0,
            filtered_count=0,
            interventions=[],
        )

        # Phase 37
        res37 = self.client.get("/api/v1/teacher/dashboard/summary")
        self.assertEqual(res37.status_code, 200)
        data37 = res37.json()
        self.assertIn("learner_distribution", data37)
        self.assertIn("institution_name", data37)

        # Phase 38
        res38 = self.client.get("/api/v1/teacher/interventions")
        self.assertEqual(res38.status_code, 200)
        data38 = res38.json()
        self.assertIn("summary", data38)
        self.assertIn("interventions", data38)

        # Phase 39
        res39 = self.client.get("/api/v1/teacher/interventions/history")
        self.assertEqual(res39.status_code, 200)
        data39 = res39.json()
        self.assertIn("interventions", data39)


if __name__ == "__main__":
    unittest.main()
