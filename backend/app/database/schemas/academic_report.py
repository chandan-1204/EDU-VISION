"""
app/database/schemas/academic_report.py
----------------------------------------

Phase 40 — Academic Reporting & Intelligence Export Schemas.

Pydantic schemas for institution-scoped 360° student reports, cohort intelligence
summaries, metadata tracking, and structured JSON exports.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.database.schemas.faculty_intervention import (
    StudentInterventionOutcomesResponse,
    TrackedInterventionItem,
)


class ReportMetadata(BaseModel):
    """Auditable metadata describing report scope, generation, and data sufficiency."""
    report_type: str = Field(description="STUDENT_360_ACADEMIC_REPORT or COHORT_ACADEMIC_REPORT")
    generated_at: str = Field(description="ISO-8601 generation timestamp")
    reporting_period: str = Field(description="Human-readable reporting period or date range")
    from_date: Optional[str] = Field(None, description="Start date filter applied")
    to_date: Optional[str] = Field(None, description="End date filter applied")
    data_sufficiency: str = Field(description="sufficient, moderate, or insufficient")
    evaluation_count: int = Field(default=0, description="Total evaluations evaluated in report")


class StudentAcademicIdentity(BaseModel):
    """Institutional academic identity of the student."""
    id: str
    full_name: str
    institution_id: Optional[str] = None
    institution_name: Optional[str] = None
    usn: str
    branch: Optional[str] = None
    semester: Optional[int] = None
    section: Optional[str] = None
    academic_year: Optional[str] = None


class StudentPerformanceSummary(BaseModel):
    """Aggregated Phase 33 performance metrics."""
    overall_score: Optional[float] = None
    recent_score: Optional[float] = None
    trend: str = "insufficient_data"
    evaluations_count: int = 0
    topic_mastery: Dict[str, Any] = Field(default_factory=dict)
    strengths: List[str] = Field(default_factory=list)
    attention_areas: List[str] = Field(default_factory=list)


class LearnerClassificationReport(BaseModel):
    """Phase 34 learner classification diagnostic."""
    classification: str
    classification_label: str
    confidence: float
    rationale: str


class StudentAcademicReportResponse(BaseModel):
    """Comprehensive 360° academic report dossier for an individual student."""
    report_metadata: ReportMetadata
    student_identity: StudentAcademicIdentity
    performance_summary: StudentPerformanceSummary
    learner_classification: LearnerClassificationReport
    learning_gaps: List[Dict[str, Any]] = Field(default_factory=list)
    personalized_recommendations: List[Dict[str, Any]] = Field(default_factory=list)
    faculty_interventions: List[Dict[str, Any]] = Field(default_factory=list)
    intervention_history: List[TrackedInterventionItem] = Field(default_factory=list)
    intervention_outcomes: Optional[StudentInterventionOutcomesResponse] = None


class CohortAcademicReportResponse(BaseModel):
    """Institution-scoped cohort intelligence report aggregating Phases 33-39."""
    report_metadata: ReportMetadata
    institution_id: str
    institution_name: str
    filters_applied: Dict[str, Any] = Field(default_factory=dict)
    cohort_summary: Dict[str, Any] = Field(
        default_factory=lambda: {
            "total_students": 0,
            "students_with_sufficient_data": 0,
            "students_with_insufficient_data": 0,
        }
    )
    learner_distribution: Dict[str, int] = Field(default_factory=dict)
    common_learning_gaps: List[Dict[str, Any]] = Field(default_factory=list)
    performance_trajectory_distribution: Dict[str, int] = Field(default_factory=dict)
    intervention_statistics: Dict[str, Any] = Field(default_factory=dict)
    students_needing_attention: List[Dict[str, Any]] = Field(default_factory=list)
    high_performing_students: List[Dict[str, Any]] = Field(default_factory=list)
    intervention_outcome_summary: Dict[str, Any] = Field(default_factory=dict)
