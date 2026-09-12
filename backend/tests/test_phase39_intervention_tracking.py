"""
tests/test_phase39_intervention_tracking.py
---------------------------------------------
Phase 39 — Faculty Intervention Tracking & Student Progress Loop Test Suite.

Comprehensive verification of:
  1.  Teacher can create intervention for own institution student
  2.  Teacher cannot create intervention for another institution student (403)
  3.  Student cannot access intervention tracking endpoints (403)
  4.  Unauthenticated access returns 401
  5.  Teacher can retrieve intervention history for own institution
  6.  Intervention history remains strictly institution scoped (403 for cross-institution student)
  7.  Valid status transitions work (RECOMMENDED -> ACKNOWLEDGED -> IN_PROGRESS -> COMPLETED)
  8.  Invalid status transitions are rejected (400)
  9.  Faculty notes are stored and retrieved safely
  10. Duplicate active intervention is prevented (409)
  11. Historical completed interventions are preserved and allow new interventions
  12. Outcome calculation works with sufficient post-intervention data
  13. Insufficient post-intervention data does not produce artificial zeros
  14. Improved, stable, and declined outcome classification works (+3% threshold)
  15. Authentication secrets never appear in intervention tracking payloads
  16. Existing Phase 38 endpoints remain functional
  17. Existing Phase 37 endpoints remain functional
"""

from __future__ import annotations

import unittest
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, List, Optional
from unittest.mock import MagicMock, patch

from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.api.auth.dependencies import get_current_active_user, require_teacher
from app.api.teacher.router import router as teacher_router
from app.api.teacher.tracking_service import (
    VALID_TRANSITIONS,
    calculate_student_intervention_outcomes,
    create_faculty_intervention,
    get_faculty_tracking_kpis,
    get_institution_intervention_history,
    get_student_intervention_history,
    update_faculty_intervention,
)
from app.core.roles import AccountStatus, UserRole
from app.database.database import get_db
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.faculty_intervention import FacultyIntervention
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User
from app.database.schemas.faculty_intervention import (
    CreateInterventionRequest,
    InterventionSeverityEnum,
    InterventionStatusEnum,
    InterventionTypeEnum,
    UpdateInterventionRequest,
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
    u.verification_token = "secret_verification_token_phase39"
    u.reset_token = "secret_reset_token_phase39"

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
    return att


def _make_intervention_model(
    student_id: uuid.UUID,
    college_id: uuid.UUID,
    created_by: uuid.UUID,
    intervention_type: str = "CONCEPT_REMEDY",
    topic: str = "Morphology",
    status: str = "RECOMMENDED",
    created_at: datetime | None = None,
    completed_at: datetime | None = None,
    notes: str | None = None,
) -> FacultyIntervention:
    item = MagicMock(spec=FacultyIntervention)
    item.id = uuid.uuid4()
    item.student_id = student_id
    item.college_id = college_id
    item.created_by = created_by
    item.intervention_type = intervention_type
    item.severity = "HIGH"
    item.priority = 1
    item.topic = topic
    item.reason = "Persistent low scores detected in morphology operations"
    item.evidence = ["Scored 42% on erosion and dilation queries"]
    item.recommended_action = "Assign remedial tutorial and visual step practice"
    item.expected_outcome = "Student reaches >= 65% understanding"
    item.status = status
    item.faculty_note = notes
    now = created_at or datetime.now(timezone.utc)
    item.created_at = now
    item.acknowledged_at = now if status in ["ACKNOWLEDGED", "IN_PROGRESS", "COMPLETED"] else None
    item.completed_at = completed_at or (now + timedelta(days=2) if status == "COMPLETED" else None)
    item.updated_at = now
    return item


class TestPhase39InterventionTracking(unittest.TestCase):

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

        self.student_b1 = _make_student("Student B1", self.inst_b.id, "1BC21EC001", "ECE", 4, "A")
        self.student_b1.institution = self.inst_b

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
    # 1. Teacher can create intervention for own institution student
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.tracking_service.get_student_by_user_id")
    def test_01_teacher_can_create_intervention_own_institution(self, mock_get_student):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        # Mock no existing active intervention
        mock_scalar = MagicMock()
        mock_scalar.first.return_value = None
        self.mock_db.execute.return_value.scalars.return_value = mock_scalar
        self.mock_db.get.side_effect = lambda model, obj_id: self.student_a1 if model == User else None

        payload = {
            "intervention_type": "CONCEPT_REMEDY",
            "severity": "HIGH",
            "priority": 1,
            "topic": "Morphological Transforms",
            "reason": "Low score in erosion operations",
            "evidence": ["Scored 40% on Module 2 quiz"],
            "recommended_action": "Provide visual walkthrough of structuring element",
            "expected_outcome": "Reach >= 60% on morphological operations",
            "faculty_note": "Assigned remedial module in lab session",
        }

        res = self.client.post(
            f"/api/v1/teacher/students/{self.student_a1.id}/interventions",
            json=payload,
        )
        self.assertEqual(res.status_code, 201)
        data = res.json()
        self.assertEqual(data["student_id"], str(self.student_a1.id))
        self.assertEqual(data["student_name"], self.student_a1.full_name)
        self.assertEqual(data["topic"], "Morphological Transforms")
        self.assertEqual(data["status"], "RECOMMENDED")
        self.assertIn("visual walkthrough", data["recommended_action"])

    # -------------------------------------------------------------------------
    # 2. Teacher cannot create intervention for another institution student (403)
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.tracking_service.get_student_by_user_id")
    def test_02_teacher_cannot_create_intervention_another_institution(self, mock_get_student):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_b1

        payload = {
            "intervention_type": "CONCEPT_REMEDY",
            "severity": "HIGH",
            "priority": 1,
            "topic": "Signals",
            "reason": "Test cross-college violation",
            "evidence": ["Evidence test"],
            "recommended_action": "Action test",
            "expected_outcome": "Outcome test",
        }

        res = self.client.post(
            f"/api/v1/teacher/students/{self.student_b1.id}/interventions",
            json=payload,
        )
        self.assertEqual(res.status_code, 403)
        self.assertIn("institution", res.json()["detail"].lower())

    # -------------------------------------------------------------------------
    # 3. Student cannot access intervention tracking endpoints (403)
    # -------------------------------------------------------------------------
    def test_03_student_cannot_access_intervention_tracking_endpoints(self):
        self._setup_dependencies(self.student_a1)

        valid_payload = {
            "intervention_type": "CONCEPT_REMEDY",
            "severity": "HIGH",
            "priority": 1,
            "topic": "Morphology",
            "reason": "Test reason",
            "evidence": ["Test evidence"],
            "recommended_action": "Test action",
            "expected_outcome": "Test outcome",
        }

        # POST create
        res1 = self.client.post(
            f"/api/v1/teacher/students/{self.student_a1.id}/interventions",
            json=valid_payload,
        )
        self.assertEqual(res1.status_code, 403)

        # PATCH update
        res2 = self.client.patch(
            f"/api/v1/teacher/interventions/{uuid.uuid4()}",
            json={"status": "ACKNOWLEDGED"},
        )
        self.assertEqual(res2.status_code, 403)

        # GET history
        res3 = self.client.get("/api/v1/teacher/interventions/history")
        self.assertEqual(res3.status_code, 403)

        # GET student outcomes
        res4 = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/intervention-outcomes")
        self.assertEqual(res4.status_code, 403)

        # GET tracking KPIs
        res5 = self.client.get("/api/v1/teacher/interventions/tracking-kpis")
        self.assertEqual(res5.status_code, 403)

    # -------------------------------------------------------------------------
    # 4. Unauthenticated access returns 401
    # -------------------------------------------------------------------------
    def test_04_unauthenticated_access_returns_401(self):
        self._setup_dependencies(None)

        valid_payload = {
            "intervention_type": "CONCEPT_REMEDY",
            "severity": "HIGH",
            "priority": 1,
            "topic": "Morphology",
            "reason": "Test reason",
            "evidence": ["Test evidence"],
            "recommended_action": "Test action",
            "expected_outcome": "Test outcome",
        }

        res1 = self.client.get("/api/v1/teacher/interventions/history")
        self.assertEqual(res1.status_code, 401)

        res2 = self.client.post(
            f"/api/v1/teacher/students/{self.student_a1.id}/interventions",
            json=valid_payload,
        )
        self.assertEqual(res2.status_code, 401)

    # -------------------------------------------------------------------------
    # 5. Teacher can retrieve intervention history for own institution
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.tracking_service.get_student_by_user_id")
    def test_05_teacher_can_retrieve_intervention_history_own_institution(self, mock_get_student):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        item = _make_intervention_model(
            student_id=self.student_a1.id,
            college_id=self.inst_a.id,
            created_by=self.teacher_a.id,
            topic="Edge Detection",
        )
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [item]
        self.mock_db.execute.return_value.scalars.return_value = mock_scalars
        self.mock_db.get.side_effect = lambda model, obj_id: self.student_a1 if model == User else None

        res = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/interventions/history")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["student_id"], str(self.student_a1.id))
        self.assertEqual(data["total_interventions"], 1)
        self.assertEqual(data["interventions"][0]["topic"], "Edge Detection")

    # -------------------------------------------------------------------------
    # 6. Intervention history remains strictly institution scoped (403 for cross-institution student)
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.tracking_service.get_student_by_user_id")
    def test_06_intervention_history_remains_strictly_institution_scoped(self, mock_get_student):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_b1

        res = self.client.get(f"/api/v1/teacher/students/{self.student_b1.id}/interventions/history")
        self.assertEqual(res.status_code, 403)
        self.assertIn("institution", res.json()["detail"].lower())

    # -------------------------------------------------------------------------
    # 7. Valid status transitions work
    # -------------------------------------------------------------------------
    def test_07_valid_status_transitions_work(self):
        self._setup_dependencies(self.teacher_a)

        item = _make_intervention_model(
            student_id=self.student_a1.id,
            college_id=self.inst_a.id,
            created_by=self.teacher_a.id,
            status="RECOMMENDED",
        )
        self.mock_db.get.side_effect = lambda model, obj_id: item if model == FacultyIntervention else self.student_a1

        # Transition 1: RECOMMENDED -> ACKNOWLEDGED
        payload1 = {"status": "ACKNOWLEDGED", "faculty_note": "Acknowledged review"}
        res1 = self.client.patch(f"/api/v1/teacher/interventions/{item.id}", json=payload1)
        self.assertEqual(res1.status_code, 200)
        self.assertEqual(item.status, "ACKNOWLEDGED")
        self.assertIsNotNone(item.acknowledged_at)

        # Transition 2: ACKNOWLEDGED -> IN_PROGRESS
        payload2 = {"status": "IN_PROGRESS", "faculty_note": "Session in progress"}
        res2 = self.client.patch(f"/api/v1/teacher/interventions/{item.id}", json=payload2)
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(item.status, "IN_PROGRESS")

        # Transition 3: IN_PROGRESS -> COMPLETED
        payload3 = {"status": "COMPLETED", "faculty_note": "Completed remedial practice"}
        res3 = self.client.patch(f"/api/v1/teacher/interventions/{item.id}", json=payload3)
        self.assertEqual(res3.status_code, 200)
        self.assertEqual(item.status, "COMPLETED")
        self.assertIsNotNone(item.completed_at)

    # -------------------------------------------------------------------------
    # 8. Invalid status transitions are rejected (400)
    # -------------------------------------------------------------------------
    def test_08_invalid_status_transitions_rejected(self):
        self._setup_dependencies(self.teacher_a)

        # Terminal COMPLETED cannot transition to IN_PROGRESS
        item = _make_intervention_model(
            student_id=self.student_a1.id,
            college_id=self.inst_a.id,
            created_by=self.teacher_a.id,
            status="COMPLETED",
        )
        self.mock_db.get.side_effect = lambda model, obj_id: item if model == FacultyIntervention else self.student_a1

        payload = {"status": "IN_PROGRESS"}
        res = self.client.patch(f"/api/v1/teacher/interventions/{item.id}", json=payload)
        self.assertEqual(res.status_code, 400)
        self.assertIn("invalid status transition", res.json()["detail"].lower())

    # -------------------------------------------------------------------------
    # 9. Faculty notes are stored and retrieved safely
    # -------------------------------------------------------------------------
    def test_09_faculty_notes_stored_and_retrieved_safely(self):
        self._setup_dependencies(self.teacher_a)

        item = _make_intervention_model(
            student_id=self.student_a1.id,
            college_id=self.inst_a.id,
            created_by=self.teacher_a.id,
            status="IN_PROGRESS",
            notes="Initial note",
        )
        self.mock_db.get.side_effect = lambda model, obj_id: item if model == FacultyIntervention else self.student_a1

        payload = {"faculty_note": "Updated pedagogical note regarding student visual aids."}
        res = self.client.patch(f"/api/v1/teacher/interventions/{item.id}", json=payload)
        self.assertEqual(res.status_code, 200)
        self.assertIn("Updated pedagogical note", item.faculty_note)

    # -------------------------------------------------------------------------
    # 10. Duplicate active intervention is prevented (409)
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.tracking_service.get_student_by_user_id")
    def test_10_duplicate_active_intervention_prevented(self, mock_get_student):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        existing = _make_intervention_model(
            student_id=self.student_a1.id,
            college_id=self.inst_a.id,
            created_by=self.teacher_a.id,
            intervention_type="CONCEPT_REMEDY",
            topic="Morphology",
            status="IN_PROGRESS",
        )

        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [existing]
        self.mock_db.execute.return_value.scalars.return_value = mock_scalars

        payload = {
            "intervention_type": "CONCEPT_REMEDY",
            "severity": "HIGH",
            "priority": 1,
            "topic": "Morphology",
            "reason": "Duplicate test",
            "evidence": ["Duplicate evidence"],
            "recommended_action": "Action test",
            "expected_outcome": "Outcome test",
        }

        res = self.client.post(
            f"/api/v1/teacher/students/{self.student_a1.id}/interventions",
            json=payload,
        )
        self.assertEqual(res.status_code, 409)
        self.assertIn("already exists", res.json()["detail"].lower())
        self.assertIn("active intervention", res.json()["detail"].lower())

    # -------------------------------------------------------------------------
    # 11. Historical completed interventions are preserved and allow new interventions
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.tracking_service.get_student_by_user_id")
    def test_11_historical_completed_interventions_preserved(self, mock_get_student):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        # If previous intervention on Morphology is COMPLETED, existing_active query returns None
        mock_scalar = MagicMock()
        mock_scalar.first.return_value = None
        self.mock_db.execute.return_value.scalars.return_value = mock_scalar
        self.mock_db.get.side_effect = lambda model, obj_id: self.student_a1 if model == User else None

        payload = {
            "intervention_type": "CONCEPT_REMEDY",
            "severity": "MODERATE",
            "priority": 2,
            "topic": "Morphology",
            "reason": "Second follow-up phase after completed first intervention",
            "evidence": ["Evidence of progression"],
            "recommended_action": "Advanced opening and closing exercises",
            "expected_outcome": "Mastery of structuring elements",
        }

        res = self.client.post(
            f"/api/v1/teacher/students/{self.student_a1.id}/interventions",
            json=payload,
        )
        self.assertEqual(res.status_code, 201)

    # -------------------------------------------------------------------------
    # 12. Outcome calculation works with sufficient post-intervention data
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.tracking_service.get_student_by_user_id")
    @patch("app.api.teacher.tracking_service.get_attempts_for_student")
    def test_12_outcome_calculation_sufficient_data(self, mock_get_attempts, mock_get_student):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        base_time = datetime(2026, 3, 1, 10, 0, tzinfo=timezone.utc)
        completed_time = datetime(2026, 3, 5, 10, 0, tzinfo=timezone.utc)

        intervention = _make_intervention_model(
            student_id=self.student_a1.id,
            college_id=self.inst_a.id,
            created_by=self.teacher_a.id,
            topic="Morphology",
            status="COMPLETED",
            created_at=base_time,
            completed_at=completed_time,
        )

        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [intervention]
        self.mock_db.execute.return_value.scalars.return_value = mock_scalars

        # Attempts before: 40%, 50% (avg = 45.0)
        # Attempts after: 70%, 80% (avg = 75.0) -> delta = +30.0 (IMPROVED)
        att_before_1 = _make_attempt(
            self.student_a1.id, self.inst_a.id, score_pct=40.0, topic="Morphology",
            created_at=base_time - timedelta(days=2),
        )
        att_before_2 = _make_attempt(
            self.student_a1.id, self.inst_a.id, score_pct=50.0, topic="Morphology",
            created_at=base_time - timedelta(days=1),
        )
        att_after_1 = _make_attempt(
            self.student_a1.id, self.inst_a.id, score_pct=70.0, topic="Morphology",
            created_at=completed_time + timedelta(days=1),
        )
        att_after_2 = _make_attempt(
            self.student_a1.id, self.inst_a.id, score_pct=80.0, topic="Morphology",
            created_at=completed_time + timedelta(days=2),
        )

        mock_get_attempts.return_value = [att_before_1, att_before_2, att_after_1, att_after_2]

        res = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/intervention-outcomes")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["completed_intervention_count"], 1)
        self.assertEqual(data["improved_count"], 1)

        outc = data["outcomes"][0]
        self.assertEqual(outc["average_score_before"], 45.0)
        self.assertEqual(outc["average_score_after"], 75.0)
        self.assertEqual(outc["score_delta"], 30.0)
        self.assertEqual(outc["outcome_category"], "IMPROVED")
        self.assertIn("changed from 45.0% to 75.0%", outc["explanation"])

    # -------------------------------------------------------------------------
    # 13. Insufficient post-intervention data does not produce artificial zeros
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.tracking_service.get_student_by_user_id")
    @patch("app.api.teacher.tracking_service.get_attempts_for_student")
    def test_13_insufficient_post_intervention_data_no_artificial_zeros(
        self, mock_get_attempts, mock_get_student
    ):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        base_time = datetime(2026, 3, 1, 10, 0, tzinfo=timezone.utc)
        completed_time = datetime(2026, 3, 5, 10, 0, tzinfo=timezone.utc)

        intervention = _make_intervention_model(
            student_id=self.student_a1.id,
            college_id=self.inst_a.id,
            created_by=self.teacher_a.id,
            topic="Morphology",
            status="COMPLETED",
            created_at=base_time,
            completed_at=completed_time,
        )

        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [intervention]
        self.mock_db.execute.return_value.scalars.return_value = mock_scalars

        # Only attempts BEFORE the intervention, zero attempts AFTER
        att_before = _make_attempt(
            self.student_a1.id, self.inst_a.id, score_pct=45.0, topic="Morphology",
            created_at=base_time - timedelta(days=1),
        )
        mock_get_attempts.return_value = [att_before]

        res = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/intervention-outcomes")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        outc = data["outcomes"][0]

        self.assertIsNone(outc["average_score_after"])
        self.assertIsNone(outc["score_delta"])
        self.assertEqual(outc["outcome_category"], "INSUFFICIENT_DATA")
        self.assertIn("insufficient post-intervention", outc["explanation"].lower())

    # -------------------------------------------------------------------------
    # 14. Improved, stable, and declined outcome classification works (+3% threshold)
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.tracking_service.get_student_by_user_id")
    @patch("app.api.teacher.tracking_service.get_attempts_for_student")
    def test_14_improved_stable_declined_outcome_classification(
        self, mock_get_attempts, mock_get_student
    ):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        completed_time = datetime(2026, 3, 5, 10, 0, tzinfo=timezone.utc)

        # 1. Test Stable: 60.0% -> 61.5% (+1.5%, within [-3.0, +3.0])
        int_stable = _make_intervention_model(
            self.student_a1.id, self.inst_a.id, self.teacher_a.id,
            topic="Transform", status="COMPLETED", completed_at=completed_time,
        )
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [int_stable]
        self.mock_db.execute.return_value.scalars.return_value = mock_scalars

        att_b = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=60.0, topic="Transform", created_at=completed_time - timedelta(days=2))
        att_a = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=61.5, topic="Transform", created_at=completed_time + timedelta(days=2))
        mock_get_attempts.return_value = [att_b, att_a]

        res = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/intervention-outcomes")
        self.assertEqual(res.json()["outcomes"][0]["outcome_category"], "STABLE")

        # 2. Test Declined: 70.0% -> 62.0% (-8.0%, < -3.0%)
        att_d = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=62.0, topic="Transform", created_at=completed_time + timedelta(days=2))
        mock_get_attempts.return_value = [_make_attempt(self.student_a1.id, self.inst_a.id, score_pct=70.0, topic="Transform", created_at=completed_time - timedelta(days=2)), att_d]

        res2 = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/intervention-outcomes")
        self.assertEqual(res2.json()["outcomes"][0]["outcome_category"], "DECLINED")

    # -------------------------------------------------------------------------
    # 15. Authentication secrets never appear in intervention tracking payloads
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.tracking_service.get_student_by_user_id")
    def test_15_authentication_secrets_never_appear_in_payloads(self, mock_get_student):
        self._setup_dependencies(self.teacher_a)
        mock_get_student.return_value = self.student_a1

        item = _make_intervention_model(
            student_id=self.student_a1.id,
            college_id=self.inst_a.id,
            created_by=self.teacher_a.id,
        )
        mock_scalars = MagicMock()
        mock_scalars.all.return_value = [item]
        self.mock_db.execute.return_value.scalars.return_value = mock_scalars
        self.mock_db.get.side_effect = lambda model, obj_id: self.student_a1 if model == User else None

        res = self.client.get(f"/api/v1/teacher/students/{self.student_a1.id}/interventions/history")
        self.assertEqual(res.status_code, 200)
        raw_text = res.text

        secrets = [
            "hashed_secret_password_super_secure_999",
            "secret_verification_token_phase39",
            "secret_reset_token_phase39",
            "hashed_password",
            "verification_token",
            "reset_token",
        ]
        for s in secrets:
            self.assertNotIn(s, raw_text)

    # -------------------------------------------------------------------------
    # 16. Existing Phase 38 endpoints remain functional
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.intervention_service.list_students_by_college")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    def test_16_existing_phase38_endpoints_remain_functional(
        self, mock_ra, mock_ga, mock_pa, mock_list_students
    ):
        self._setup_dependencies(self.teacher_a)
        mock_list_students.return_value = [self.student_a1]
        att = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=85.0)
        mock_pa.return_value = [att]
        mock_ga.return_value = [att]
        mock_ra.return_value = [att]

        res = self.client.get("/api/v1/teacher/interventions")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("summary", data)
        self.assertIn("interventions", data)

    # -------------------------------------------------------------------------
    # 17. Existing Phase 37 endpoints remain functional
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.service.list_students_by_college")
    @patch("app.api.students.performance_service.get_attempts_for_student")
    @patch("app.api.students.gap_service.get_attempts_for_student")
    @patch("app.api.students.recommendation_service.get_attempts_for_student")
    def test_17_existing_phase37_endpoints_remain_functional(
        self, mock_ra, mock_ga, mock_pa, mock_list_students
    ):
        self._setup_dependencies(self.teacher_a)
        mock_list_students.return_value = [self.student_a1]
        att = _make_attempt(self.student_a1.id, self.inst_a.id, score_pct=80.0)
        mock_pa.return_value = [att]
        mock_ga.return_value = [att]
        mock_ra.return_value = [att]

        res = self.client.get("/api/v1/teacher/dashboard/summary")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertIn("learner_distribution", data)
        self.assertIn("learning_gaps_distribution", data)
        self.assertIn("institution_name", data)


if __name__ == "__main__":
    unittest.main()
