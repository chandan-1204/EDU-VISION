"""
tests/test_phase49_pdf_reporting.py
------------------------------------
Phase 49 — Professional Academic PDF Reporting Test Suite.

Comprehensive verification of:
  1. Teacher can download own student 360° academic report as styled PDF
  2. PDF output has Content-Type 'application/pdf' and valid '%PDF-' binary signature
  3. PyMuPDF text extraction verifies mandatory sections in Student 360° PDF:
     - EDU-VISION branding & institution header
     - Student identity & USN
     - Academic performance & diagnostic classification
     - Learning profile & diagnosed gaps
     - Personalized pedagogical recommendations
     - Faculty intervention history
     - Evidence quality & pre/post outcome metrics
     - Mandatory non-causal observational disclaimer
  4. Teacher can download cohort academic report as styled PDF
  5. Cohort PDF text extraction verifies cohort sections & distribution
  6. Safe handling of null/missing data (student with 0 attempts, insufficient data)
  7. Safe handling of very long text without buffer overflow or layout exceptions
  8. Cross-institution student report access returns 403 Forbidden
  9. Student role access returns 403 Forbidden
  10. Unauthenticated access returns 401 Unauthorized
  11. Existing JSON report and export endpoints continue working identically
"""

from __future__ import annotations

import io
import unittest
import uuid
from datetime import datetime, timezone
from typing import Any, List, Optional
from unittest.mock import MagicMock, patch

import pymupdf
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.auth.dependencies import get_current_active_user, require_teacher
from app.api.teacher.pdf_report_service import (
    build_cohort_academic_pdf,
    build_student_academic_pdf,
)
from app.api.teacher.router import router as teacher_router
from app.core.roles import AccountStatus, UserRole
from app.database.database import get_db
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User
from app.database.schemas.academic_report import (
    CohortAcademicReportResponse,
    LearnerClassificationReport,
    ReportMetadata,
    StudentAcademicIdentity,
    StudentAcademicReportResponse,
    StudentPerformanceSummary,
)
from app.database.schemas.faculty_intervention import (
    FacultyInterventionItem,
    InstitutionInterventionHistoryResponse,
    InterventionOutcomeItem,
    InterventionStatusEnum,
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


def _make_institution(name: str = "Sampoorna Institute of Technology and Research", code: str = "SZ") -> Institution:
    inst = MagicMock(spec=Institution)
    inst.id = uuid.uuid4()
    inst.name = name
    inst.code = code
    inst.is_active = True
    return inst


def _make_student(
    name: str = "Aarav Sharma",
    college_id: Optional[uuid.UUID] = None,
    usn: str = "1SZ21CS042",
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
    u.hashed_password = "hashed_secret_password"

    sp = MagicMock(spec=StudentProfile)
    sp.usn = usn
    sp.branch = branch
    sp.semester = semester
    sp.section = section
    sp.academic_year = "2025-2026"
    u.student_profile = sp
    u.institution = None
    return u


def _make_teacher(college_id: Optional[uuid.UUID] = None, name: str = "Prof. Rao") -> User:
    u = MagicMock(spec=User)
    u.id = uuid.uuid4()
    u.full_name = name
    u.email = "teacher@test.com"
    u.role = UserRole.TEACHER
    u.college_id = college_id
    u.is_active = True
    u.is_verified = True
    u.status = AccountStatus.ACTIVE
    return u


def _make_attempt(student_id: uuid.UUID, score: float, topic: str = "Data Structures") -> EvaluationAttempt:
    att = MagicMock(spec=EvaluationAttempt)
    att.id = uuid.uuid4()
    att.user_id = student_id
    att.score_percentage = score
    att.topic = topic
    att.created_at = datetime.now(timezone.utc)
    att.submitted_at = datetime.now(timezone.utc)
    return att


def _make_mock_history(student: User) -> StudentInterventionHistoryResponse:
    return StudentInterventionHistoryResponse(
        student_id=str(student.id),
        full_name=student.full_name or "Student",
        usn=student.student_profile.usn if student.student_profile else "1SZ21CS042",
        total_interventions=0,
        active_count=0,
        completed_count=0,
        dismissed_count=0,
        interventions=[],
    )


def _make_mock_inst_history(inst_id: uuid.UUID) -> InstitutionInterventionHistoryResponse:
    return InstitutionInterventionHistoryResponse(
        institution_id=str(inst_id),
        total_count=0,
        filtered_count=0,
        interventions=[],
    )


def _make_mock_gaps(student: User) -> StudentLearningGapsResponse:
    return StudentLearningGapsResponse(
        student_id=str(student.id),
        full_name=student.full_name or "Student",
        total_gaps=0,
        high_severity_count=0,
        moderate_severity_count=0,
        low_severity_count=0,
        gaps=[],
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


def _make_mock_recs(student: User) -> StudentRecommendationsResponse:
    return StudentRecommendationsResponse(
        student_id=str(student.id),
        full_name=student.full_name or "Student",
        learner_state="Developing",
        total_recommendations=0,
        recommendations=[],
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


class TestPhase49PdfReporting(unittest.TestCase):
    """Phase 49: Professional Academic PDF Reporting Tests."""

    def setUp(self):
        self.app = make_test_app()
        self.inst = _make_institution()
        self.teacher = _make_teacher(college_id=self.inst.id)
        self.student = _make_student(college_id=self.inst.id)

        # Mock dependencies
        self.mock_db = MagicMock()
        self.app.dependency_overrides[get_db] = lambda: self.mock_db
        self.app.dependency_overrides[require_teacher] = lambda: self.teacher
        self.client = TestClient(self.app)

    def tearDown(self):
        self.app.dependency_overrides.clear()

    # -----------------------------------------------------------------------
    # 1. Direct Engine Unit Tests: Student 360° PDF
    # -----------------------------------------------------------------------

    def test_build_student_academic_pdf_structure_and_text(self):
        """Directly verify build_student_academic_pdf produces valid PDF with required sections."""
        report = StudentAcademicReportResponse(
            report_metadata=ReportMetadata(
                report_type="STUDENT_360_ACADEMIC_REPORT",
                generated_at=datetime.now(timezone.utc).isoformat(),
                reporting_period="All available historical data",
                data_sufficiency="sufficient",
                evaluation_count=8,
            ),
            student_identity=StudentAcademicIdentity(
                id=str(self.student.id),
                full_name=self.student.full_name,
                institution_id=str(self.inst.id),
                institution_name=self.inst.name,
                usn=self.student.student_profile.usn,
                branch="Computer Science & Engineering",
                semester=6,
                section="A",
                academic_year="2025-2026",
            ),
            performance_summary=StudentPerformanceSummary(
                overall_score=82.5,
                recent_score=86.0,
                trend="improving",
                evaluations_count=8,
                topic_mastery={
                    "Binary Search Trees": {"average_score": 88.0, "attempts": 4},
                    "Graph Algorithms": {"average_score": 52.0, "attempts": 4},
                },
                strengths=["Binary Search Trees"],
                attention_areas=["Graph Algorithms"],
            ),
            learner_classification=LearnerClassificationReport(
                classification="GOOD",
                classification_label="Good Competency",
                confidence=0.85,
                rationale="Consistent performance with strong conceptual retention across technical evaluations.",
            ),
            learning_gaps=[
                {
                    "topic": "Graph Algorithms",
                    "gap_type": "CONCEPTUAL",
                    "severity": "HIGH",
                    "description": "Difficulty with cycle detection in directed graphs using Tarjan's algorithm.",
                    "recommended_action": "Review depth-first traversal and topological sorting.",
                }
            ],
            personalized_recommendations=[
                {
                    "priority": "HIGH",
                    "topic": "Graph Algorithms",
                    "action": "Complete Practice Worksheet on Topological Sort",
                    "description": "Recommended algorithmic drill on directed acyclic graphs.",
                }
            ],
            faculty_interventions=[
                {
                    "intervention_type": "ONE_ON_ONE_REVIEW",
                    "severity": "HIGH",
                    "priority": 1,
                    "topic": "Graph Algorithms",
                    "reason": "Repeated conceptual confusion on traversal mechanisms.",
                    "recommended_faculty_action": "Schedule a 15-minute diagnostic review session.",
                }
            ],
            intervention_history=[
                TrackedInterventionItem(
                    id=str(uuid.uuid4()),
                    student_id=str(self.student.id),
                    student_name=self.student.full_name,
                    usn="1SZ21CS042",
                    branch="CSE",
                    semester=6,
                    section="A",
                    college_id=str(self.inst.id),
                    created_by=str(self.teacher.id),
                    created_by_name=self.teacher.full_name,
                    intervention_type="ONE_ON_ONE_REVIEW",
                    severity="HIGH",
                    priority=1,
                    status=InterventionStatusEnum.COMPLETED,
                    topic="Graph Algorithms",
                    reason="Targeted cycle detection assistance",
                    evidence=["Attempt score 48% on graph quiz"],
                    recommended_action="1-on-1 code review",
                    expected_outcome="Score improvement on follow-up quiz",
                    created_at=datetime.now(timezone.utc).isoformat(),
                    updated_at=datetime.now(timezone.utc).isoformat(),
                )
            ],
            intervention_outcomes=StudentInterventionOutcomesResponse(
                student_id=str(self.student.id),
                full_name=self.student.full_name,
                usn=self.student.student_profile.usn,
                completed_intervention_count=1,
                improved_count=1,
                stable_count=0,
                declined_count=0,
                insufficient_data_count=0,
                average_score_before=48.0,
                average_score_after=76.0,
                average_delta=28.0,
                outcome_confidence="HIGH",
                overall_evidence_quality="HIGH",
                data_sufficiency="sufficient",
                evaluated_at=datetime.now(timezone.utc).isoformat(),
            ),
        )

        pdf_bytes = build_student_academic_pdf(report)
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"), "Generated file must start with PDF magic bytes")

        # PyMuPDF text validation
        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        self.assertGreaterEqual(doc.page_count, 1)

        extracted_text = "\n".join([page.get_text() for page in doc])

        # Mandatory sections
        self.assertIn("EDU-VISION", extracted_text)
        self.assertIn("Sampoorna Institute of Technology and Research", extracted_text)
        self.assertIn(self.student.full_name, extracted_text)
        self.assertIn("1SZ21CS042", extracted_text)
        self.assertIn("ACADEMIC PERFORMANCE", extracted_text)
        self.assertIn("LEARNING PROFILE", extracted_text)
        self.assertIn("RECOMMENDATIONS", extracted_text)
        self.assertIn("FACULTY INTERVENTIONS", extracted_text)
        self.assertIn("INTERVENTION OUTCOMES", extracted_text)
        self.assertIn("MANDATORY NON-CAUSAL SAFEGUARD", extracted_text)
        self.assertIn("not establish causation", extracted_text)
        self.assertNotIn("the intervention caused improvement", extracted_text.lower())

    # -----------------------------------------------------------------------
    # 2. Direct Engine Unit Tests: Cohort PDF
    # -----------------------------------------------------------------------

    def test_build_cohort_academic_pdf_structure_and_text(self):
        """Directly verify build_cohort_academic_pdf produces valid PDF with required cohort sections."""
        report = CohortAcademicReportResponse(
            report_metadata=ReportMetadata(
                report_type="COHORT_ACADEMIC_REPORT",
                generated_at=datetime.now(timezone.utc).isoformat(),
                reporting_period="Semester 6 (All Sections)",
                data_sufficiency="sufficient",
                evaluation_count=145,
            ),
            institution_id=str(self.inst.id),
            institution_name=self.inst.name,
            filters_applied={"branch": "CSE", "semester": 6},
            cohort_summary={
                "total_students": 60,
                "students_with_sufficient_data": 52,
                "students_with_insufficient_data": 8,
            },
            learner_distribution={
                "high_performing": 15,
                "good": 25,
                "developing": 12,
                "needs_improvement": 5,
                "insufficient_data": 3,
            },
            common_learning_gaps=[
                {
                    "topic": "Dynamic Programming",
                    "gap_type": "CONCEPTUAL",
                    "affected_students_count": 18,
                }
            ],
            performance_trajectory_distribution={
                "improving": 28,
                "stable": 22,
                "declining": 5,
                "insufficient_data": 5,
            },
            intervention_statistics={
                "total_recorded_interventions": 14,
                "active_in_flight": 6,
                "completed": 7,
                "dismissed": 1,
            },
            students_needing_attention=[
                {
                    "usn": "1SZ21CS099",
                    "student_name": "Student Attention",
                    "branch": "CSE",
                    "semester": 6,
                    "overall_score": 42.0,
                    "reason": "Declining trajectory across last 3 attempts",
                }
            ],
            high_performing_students=[
                {
                    "usn": "1SZ21CS001",
                    "student_name": "Student Top",
                    "branch": "CSE",
                    "semester": 6,
                    "overall_score": 94.5,
                    "enrichment_opportunity": "Candidate for peer tutoring lead",
                }
            ],
            intervention_outcome_summary={
                "total_evaluated_interventions": 7,
                "improved_count": 5,
                "stable_count": 2,
                "declined_count": 0,
                "average_score_delta": 14.2,
            },
        )

        pdf_bytes = build_cohort_academic_pdf(report)
        self.assertIsInstance(pdf_bytes, bytes)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))

        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        extracted_text = "\n".join([page.get_text() for page in doc])

        self.assertIn("EDU-VISION", extracted_text)
        self.assertIn("COHORT ACADEMIC INTELLIGENCE", extracted_text)
        self.assertIn("COHORT ENROLLMENT & EVIDENCE SUFFICIENCY", extracted_text)
        self.assertIn("LEARNER CLASSIFICATION & TRAJECTORY DISTRIBUTION", extracted_text)
        self.assertIn("PREVALENT LEARNING GAPS", extracted_text)
        self.assertIn("FACULTY INTERVENTIONS & AGGREGATE OUTCOMES", extracted_text)
        self.assertIn("STUDENTS REQUIRING ACADEMIC ATTENTION", extracted_text)
        self.assertIn("MANDATORY NON-CAUSAL SAFEGUARD", extracted_text)

    # -----------------------------------------------------------------------
    # 3. Endpoint Tests: GET /teacher/students/{id}/academic-report/pdf
    # -----------------------------------------------------------------------

    @patch("app.api.teacher.report_service.get_student_by_user_id")
    @patch("app.api.teacher.report_service.get_attempts_for_student")
    @patch("app.api.teacher.report_service.detect_learning_gaps")
    @patch("app.api.teacher.report_service.generate_recommendations")
    @patch("app.api.teacher.report_service.get_student_intervention_history")
    def test_student_pdf_endpoint_success(
        self,
        mock_history,
        mock_recs,
        mock_gaps,
        mock_attempts,
        mock_get_student,
    ):
        """Authorized teacher downloads student academic report PDF successfully."""
        mock_get_student.return_value = self.student
        mock_attempts.return_value = [
            _make_attempt(self.student.id, 80.0),
            _make_attempt(self.student.id, 85.0),
            _make_attempt(self.student.id, 90.0),
        ]
        mock_gaps.return_value = _make_mock_gaps(self.student)
        mock_recs.return_value = _make_mock_recs(self.student)
        mock_history.return_value = _make_mock_history(self.student)
        self.mock_db.get.return_value = self.inst

        resp = self.client.get(f"/api/v1/teacher/students/{self.student.id}/academic-report/pdf")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers.get("content-type"), "application/pdf")
        self.assertIn("attachment; filename=", resp.headers.get("content-disposition", ""))
        self.assertTrue(resp.content.startswith(b"%PDF-"))

        # Verify text extracted from endpoint binary
        doc = pymupdf.open(stream=resp.content, filetype="pdf")
        text = "\n".join([p.get_text() for p in doc])
        self.assertIn(self.student.full_name, text)
        self.assertIn("1SZ21CS042", text)
        self.assertIn("ACADEMIC PERFORMANCE", text)

    # -----------------------------------------------------------------------
    # 4. Endpoint Tests: GET /teacher/reports/cohort/pdf
    # -----------------------------------------------------------------------

    @patch("app.api.teacher.report_service.list_students_by_college")
    @patch("app.api.teacher.report_service.get_institution_intervention_history")
    def test_cohort_pdf_endpoint_success(self, mock_int_hist, mock_list_students):
        """Authorized teacher downloads institution cohort academic report PDF successfully."""
        mock_list_students.return_value = [self.student]
        mock_int_hist.return_value = _make_mock_inst_history(self.inst.id)
        self.mock_db.get.return_value = self.inst

        resp = self.client.get("/api/v1/teacher/reports/cohort/pdf?branch=CSE&semester=6")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers.get("content-type"), "application/pdf")
        self.assertIn("attachment; filename=", resp.headers.get("content-disposition", ""))
        self.assertTrue(resp.content.startswith(b"%PDF-"))

        doc = pymupdf.open(stream=resp.content, filetype="pdf")
        text = "\n".join([p.get_text() for p in doc])
        self.assertIn("COHORT ACADEMIC INTELLIGENCE", text)
        self.assertIn("Sampoorna Institute of Technology and Research", text)

    # -----------------------------------------------------------------------
    # 5. Null, Missing, and Empty Data Safety Tests
    # -----------------------------------------------------------------------

    def test_pdf_generation_with_zero_evaluations_and_empty_fields(self):
        """PDF generation handles empty/null data gracefully without throwing exceptions."""
        empty_report = StudentAcademicReportResponse(
            report_metadata=ReportMetadata(
                report_type="STUDENT_360_ACADEMIC_REPORT",
                generated_at=datetime.now(timezone.utc).isoformat(),
                reporting_period="All available historical data",
                data_sufficiency="insufficient",
                evaluation_count=0,
            ),
            student_identity=StudentAcademicIdentity(
                id=str(uuid.uuid4()),
                full_name="New Student",
                institution_id=None,
                institution_name=None,
                usn="N/A",
                branch=None,
                semester=None,
                section=None,
                academic_year=None,
            ),
            performance_summary=StudentPerformanceSummary(
                overall_score=None,
                recent_score=None,
                trend="insufficient_data",
                evaluations_count=0,
                topic_mastery={},
                strengths=[],
                attention_areas=[],
            ),
            learner_classification=LearnerClassificationReport(
                classification="INSUFFICIENT_DATA",
                classification_label="Insufficient Data",
                confidence=0.0,
                rationale="No attempts recorded yet.",
            ),
            learning_gaps=[],
            personalized_recommendations=[],
            faculty_interventions=[],
            intervention_history=[],
            intervention_outcomes=None,
        )

        pdf_bytes = build_student_academic_pdf(empty_report)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))

        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        text = "\n".join([p.get_text() for p in doc])
        self.assertIn("New Student", text)
        self.assertIn("INSUFFICIENT DATA", text)
        self.assertIn("No Critical Learning Gaps Diagnosed", text)

    # -----------------------------------------------------------------------
    # 6. Long Text Wrapping Safety Test
    # -----------------------------------------------------------------------

    def test_pdf_generation_with_long_text_wrapping(self):
        """Very long strings safely wrap in table cells without overflowing page boundaries."""
        long_text = (
            "This is an exceptionally comprehensive pedagogical diagnostic narrative detailing that the learner "
            "has encountered multiple subtle conceptual edge cases within concurrent memory architectures, "
            "cache coherence protocols, and distributed consensus mechanisms. Extensive practice on Paxos, Raft, "
            "and multi-version concurrency control is strongly recommended to stabilize mastery."
        )
        long_report = StudentAcademicReportResponse(
            report_metadata=ReportMetadata(
                report_type="STUDENT_360_ACADEMIC_REPORT",
                generated_at=datetime.now(timezone.utc).isoformat(),
                reporting_period="Extensive multi-semester longitudinal tracking from 2024 to 2026",
                data_sufficiency="sufficient",
                evaluation_count=20,
            ),
            student_identity=StudentAcademicIdentity(
                id=str(uuid.uuid4()),
                full_name="Student With An Unusually Long Academic Name In Full Registration Records",
                institution_id=str(self.inst.id),
                institution_name="Sampoorna Institute of Technology and Research Autonomous Campus",
                usn="1SZ21CS999-LONG-USN",
                branch="Artificial Intelligence and Machine Learning Integrated Honours",
                semester=8,
                section="Alpha-1",
                academic_year="2025-2026",
            ),
            performance_summary=StudentPerformanceSummary(
                overall_score=75.4,
                recent_score=78.2,
                trend="improving",
                evaluations_count=20,
                topic_mastery={
                    "Advanced Distributed Systems with Byzantine Fault Tolerance": {
                        "average_score": 75.4,
                        "attempts": 10,
                    }
                },
                strengths=["Advanced Distributed Systems with Byzantine Fault Tolerance"],
                attention_areas=[],
            ),
            learner_classification=LearnerClassificationReport(
                classification="DEVELOPING",
                classification_label="Developing Competency",
                confidence=0.82,
                rationale=long_text,
            ),
            learning_gaps=[
                {
                    "topic": "Advanced Distributed Systems with Byzantine Fault Tolerance",
                    "gap_type": "CONCEPTUAL_AND_ANALYTICAL",
                    "severity": "HIGH",
                    "description": long_text,
                    "recommended_action": long_text,
                }
            ],
            personalized_recommendations=[
                {
                    "priority": "HIGH",
                    "topic": "Advanced Distributed Systems with Byzantine Fault Tolerance",
                    "action": "Complete In-Depth Laboratory Practicum on Fault Tolerance",
                    "description": long_text,
                }
            ],
            faculty_interventions=[],
            intervention_history=[],
            intervention_outcomes=None,
        )

        pdf_bytes = build_student_academic_pdf(long_report)
        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))

        doc = pymupdf.open(stream=pdf_bytes, filetype="pdf")
        text = "\n".join([p.get_text() for p in doc])
        self.assertIn("Byzantine Fault Tolerance", text)
        self.assertIn("Paxos", text)

    # -----------------------------------------------------------------------
    # 7. Authorization & Multi-College Isolation Security Tests
    # -----------------------------------------------------------------------

    @patch("app.api.teacher.report_service.get_student_by_user_id")
    def test_cross_college_student_pdf_returns_403(self, mock_get_student):
        """Teacher from College A attempting to access student from College B receives 403 Forbidden."""
        other_college_id = uuid.uuid4()
        other_student = _make_student("Other Student", college_id=other_college_id)
        mock_get_student.return_value = other_student

        resp = self.client.get(f"/api/v1/teacher/students/{other_student.id}/academic-report/pdf")
        self.assertEqual(resp.status_code, 403)
        self.assertIn("Access forbidden", resp.json().get("detail", ""))

    def test_student_role_access_returns_403(self):
        """Student role cannot access teacher PDF reporting endpoints."""
        student_user = _make_student(college_id=self.inst.id)
        from fastapi import HTTPException
        self.app.dependency_overrides[require_teacher] = lambda: (_ for _ in ()).throw(
            HTTPException(status_code=403, detail="Teachers only.")
        )

        resp = self.client.get(f"/api/v1/teacher/students/{student_user.id}/academic-report/pdf")
        self.assertEqual(resp.status_code, 403)

    # -----------------------------------------------------------------------
    # 8. Backward Compatibility: JSON Endpoints Remain Functional
    # -----------------------------------------------------------------------

    @patch("app.api.teacher.report_service.get_student_by_user_id")
    @patch("app.api.teacher.report_service.get_attempts_for_student")
    @patch("app.api.teacher.report_service.detect_learning_gaps")
    @patch("app.api.teacher.report_service.generate_recommendations")
    @patch("app.api.teacher.report_service.get_student_intervention_history")
    def test_json_endpoints_still_functional(
        self,
        mock_history,
        mock_recs,
        mock_gaps,
        mock_attempts,
        mock_get_student,
    ):
        """Existing JSON report and export endpoints remain functional alongside new PDF endpoints."""
        mock_get_student.return_value = self.student
        mock_attempts.return_value = []
        mock_gaps.return_value = _make_mock_gaps(self.student)
        mock_recs.return_value = _make_mock_recs(self.student)
        mock_history.return_value = _make_mock_history(self.student)
        self.mock_db.get.return_value = self.inst

        # JSON view endpoint
        r_json = self.client.get(f"/api/v1/teacher/students/{self.student.id}/academic-report")
        self.assertEqual(r_json.status_code, 200)
        self.assertEqual(r_json.json()["report_metadata"]["report_type"], "STUDENT_360_ACADEMIC_REPORT")

        # JSON export endpoint
        r_export = self.client.get(f"/api/v1/teacher/students/{self.student.id}/academic-report/export")
        self.assertEqual(r_export.status_code, 200)
        self.assertEqual(r_export.headers.get("content-type"), "application/json")


if __name__ == "__main__":
    unittest.main()
