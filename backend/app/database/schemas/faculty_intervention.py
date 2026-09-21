"""
app/database/schemas/faculty_intervention.py
---------------------------------------------

Phase 38 & Phase 39 — Faculty Interventions, Action Center, Lifecycle Tracking,
and Student Progress Loop Schemas.

Pydantic models for actionable faculty interventions, prioritized cohort
directives, persistent tracking, lifecycle status transitions, faculty notes,
and empirical outcome analysis.
"""

from __future__ import annotations

from enum import Enum
from typing import Any, List, Optional, Union

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Intervention Enums
# ---------------------------------------------------------------------------

class InterventionTypeEnum(str, Enum):
    """Pedagogical intervention directives available to faculty."""
    CONCEPT_SUPPORT = "CONCEPT_SUPPORT"
    ANSWER_WRITING_SUPPORT = "ANSWER_WRITING_SUPPORT"
    SCHEME_ALIGNMENT_SUPPORT = "SCHEME_ALIGNMENT_SUPPORT"
    APPLICATION_PRACTICE = "APPLICATION_PRACTICE"
    REVISION_SUPPORT = "REVISION_SUPPORT"
    CONSISTENCY_SUPPORT = "CONSISTENCY_SUPPORT"
    GENERAL_DIAGNOSTIC_ASSESSMENT = "GENERAL_DIAGNOSTIC_ASSESSMENT"
    DIAGNOSTIC_ASSESSMENT = "DIAGNOSTIC_ASSESSMENT"
    ONE_ON_ONE_REVIEW = "ONE_ON_ONE_REVIEW"
    ENRICHMENT_FOR_HIGH_PERFORMER = "ENRICHMENT_FOR_HIGH_PERFORMER"


class InterventionSeverityEnum(str, Enum):
    """Urgency / severity rating of the required academic intervention."""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MODERATE = "MODERATE"
    LOW = "LOW"


class InterventionStatusEnum(str, Enum):
    """Lifecycle tracking states for faculty interventions."""
    RECOMMENDED = "RECOMMENDED"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    IN_PROGRESS = "IN_PROGRESS"
    COMPLETED = "COMPLETED"
    DISMISSED = "DISMISSED"


# ---------------------------------------------------------------------------
# Phase 38: Action Directive Items
# ---------------------------------------------------------------------------

class FacultyInterventionItem(BaseModel):
    """
    An actionable pedagogical intervention directive for a student,
    grounded in empirical Phase 33–37 academic intelligence.
    """
    id: str
    student_id: str
    student_name: str
    usn: str
    branch: Optional[str] = None
    semester: Optional[int] = None
    section: Optional[str] = None
    learner_classification: str
    intervention_type: InterventionTypeEnum
    priority: int = Field(description="Priority ranking: 1 is highest priority.")
    severity: InterventionSeverityEnum
    reason: str = Field(description="Supportive, evidence-based reason for intervention.")
    supporting_evidence: List[str] = Field(default_factory=list, description="Specific performance and gap metrics.")
    recommended_faculty_action: str = Field(description="Specific pedagogical directive for faculty.")
    topic: Optional[str] = Field(default=None, description="Target syllabus topic if applicable.")
    related_learning_gap: Optional[str] = Field(default=None, description="Diagnosed learning gap name if applicable.")
    related_recommendation: Optional[str] = Field(default=None, description="Personalized student recommendation link.")
    expected_academic_outcome: str = Field(description="Measurable target learning outcome.")
    performance_trend: Optional[str] = Field(default=None, description="Current performance trajectory: improving, stable, declining.")
    generated_at: str


class StudentInterventionsResponse(BaseModel):
    """Full intervention dossier for an individual student."""
    student_id: str
    full_name: str
    usn: str
    learner_classification: str
    total_interventions: int
    interventions: List[FacultyInterventionItem] = Field(default_factory=list)
    generated_at: str


class CohortInterventionSummary(BaseModel):
    """Cohort-level summary of active faculty intervention demands."""
    total_active_interventions: int = 0
    immediate_attention_count: int = 0
    monitoring_count: int = 0
    enrichment_count: int = 0
    most_common_gap: Optional[str] = None
    most_common_intervention: Optional[str] = None
    declining_students_count: int = 0


class CohortInterventionsResponse(BaseModel):
    """Cohort-level prioritized list of student interventions for faculty."""
    institution_id: Optional[str] = None
    institution_name: Optional[str] = None
    summary: CohortInterventionSummary
    total_count: int
    filtered_count: int
    interventions: List[FacultyInterventionItem] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Phase 39: Persistent Tracking, Lifecycle, & Progress Loop Models
# ---------------------------------------------------------------------------

class CreateInterventionRequest(BaseModel):
    """Request payload to create/record a persistent faculty intervention."""
    intervention_type: str
    severity: str
    priority: int = 1
    topic: Optional[str] = None
    reason: str
    evidence: Optional[Union[List[str], str]] = Field(default_factory=list)
    recommended_action: str
    expected_outcome: str
    status: Optional[str] = InterventionStatusEnum.RECOMMENDED.value
    faculty_note: Optional[str] = None

    @field_validator("evidence", mode="before")
    @classmethod
    def normalize_evidence(cls, v: Any) -> List[str]:
        if v is None:
            return []
        if isinstance(v, str):
            return [v] if v.strip() else []
        if isinstance(v, (list, tuple)):
            return [str(x) for x in v]
        return []


class UpdateInterventionRequest(BaseModel):
    """Request payload to update intervention lifecycle status and faculty notes."""
    status: Optional[str] = None
    faculty_note: Optional[str] = None


class TrackedInterventionItem(BaseModel):
    """A persistent, tracked faculty intervention record."""
    id: str
    student_id: str
    student_name: str
    usn: str
    branch: Optional[str] = None
    semester: Optional[int] = None
    section: Optional[str] = None
    college_id: Optional[str] = None
    created_by: Optional[str] = None
    created_by_name: Optional[str] = None
    intervention_type: str
    severity: str
    priority: int
    topic: Optional[str] = None
    reason: str
    evidence: Optional[List[str]] = Field(default_factory=list)
    recommended_action: str
    expected_outcome: str
    status: str
    faculty_note: Optional[str] = None
    created_at: str
    acknowledged_at: Optional[str] = None
    completed_at: Optional[str] = None
    updated_at: Optional[str] = None


class StudentInterventionHistoryResponse(BaseModel):
    """Intervention history dossier for a specific student."""
    student_id: str
    full_name: str
    usn: str
    total_interventions: int
    active_count: int
    completed_count: int
    dismissed_count: int
    interventions: List[TrackedInterventionItem] = Field(default_factory=list)


class InstitutionInterventionHistoryResponse(BaseModel):
    """Institution-scoped intervention history list with filter metrics."""
    institution_id: Optional[str] = None
    total_count: int
    filtered_count: int
    interventions: List[TrackedInterventionItem] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Phase 39: Outcome Evaluation & Progress Loop Models
# ---------------------------------------------------------------------------

class InterventionOutcomeItem(BaseModel):
    """
    Phase 39 & Phase 48: Outcome comparison for an individual completed faculty intervention.
    Distinguishes baseline, intervention, and follow-up evidence dimensions.
    Non-causal and observational by design.
    """
    intervention_id: str
    intervention_type: str
    topic: Optional[str] = None
    severity: str
    status: str
    completed_at: Optional[str] = None
    attempts_before_count: int = 0
    attempts_after_count: int = 0
    baseline_evaluations_count: int = 0
    followup_evaluations_count: int = 0
    average_score_before: Optional[float] = None
    average_score_after: Optional[float] = None
    score_delta: Optional[float] = None
    percentage_point_delta: Optional[float] = None
    days_between_baseline_and_followup: Optional[int] = None
    evidence_quality: str = Field(
        default="INSUFFICIENT",
        description="HIGH, MODERATE, LIMITED, or INSUFFICIENT based on sample size and observation count.",
    )
    target_gap_resolved: Optional[bool] = None
    comparison_non_target_delta: Optional[float] = Field(
        default=None,
        description="Observational score change on non-target topics for comparative reference.",
    )
    outcome_category: str = Field(description="IMPROVED, STABLE, DECLINED, or INSUFFICIENT_DATA")
    trajectory_change: Optional[str] = None
    topic_score_before: Optional[float] = None
    topic_score_after: Optional[float] = None
    topic_delta: Optional[float] = None
    explanation: str = Field(description="Non-causal objective description of performance changes.")
    causal_disclaimer: str = Field(
        default="Observed change following intervention — observational; does not establish causation.",
        description="Mandatory non-causal safeguard.",
    )
    methodology_note: str = Field(
        default="Observational pre/post comparison. External factors such as curriculum progression, student self-study, and general practice are not controlled.",
        description="Methodological transparency disclosure.",
    )


class StudentInterventionOutcomesResponse(BaseModel):
    """Aggregated academic progress evaluation across completed student interventions."""
    student_id: str
    full_name: str
    usn: str
    completed_intervention_count: int
    improved_count: int
    stable_count: int
    declined_count: int
    insufficient_data_count: int
    average_score_before: Optional[float] = None
    average_score_after: Optional[float] = None
    average_delta: Optional[float] = None
    outcome_confidence: str = Field(description="HIGH, MEDIUM, LOW, or INSUFFICIENT_DATA")
    overall_evidence_quality: str = Field(
        default="INSUFFICIENT",
        description="HIGH, MODERATE, LIMITED, or INSUFFICIENT",
    )
    data_sufficiency: str = Field(description="sufficient, moderate, or insufficient")
    causal_disclaimer: str = Field(
        default="Observed change following intervention — observational; does not establish causation.",
        description="Mandatory non-causal safeguard.",
    )
    methodology_note: str = Field(
        default="Observational pre/post comparison. External factors such as curriculum progression, student self-study, and general practice are not controlled.",
        description="Methodological transparency disclosure.",
    )
    outcomes: List[InterventionOutcomeItem] = Field(default_factory=list)
    evaluated_at: str


class FacultyTrackingKpisResponse(BaseModel):
    """Cohort-level summary of intervention tracking KPIs."""
    active_interventions_count: int = 0
    completed_count: int = 0
    students_improved_count: int = 0
    students_requiring_followup_count: int = 0
    insufficient_followup_count: int = 0
    causal_disclaimer: str = Field(
        default="Cohort intervention outcomes are observational; changes following interventions do not establish causation.",
        description="Mandatory non-causal safeguard.",
    )
