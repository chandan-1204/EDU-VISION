"""
app/database/schemas/teacher_dashboard.py
-------------------------------------------

Phase 37 — Teacher Intelligence Dashboard Schemas.

Pydantic schemas for institution-scoped teacher intelligence, cohort analytics,
student directories, and student progress tracking.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field

from app.database.schemas.learner_profile import LearnerProfileResponse
from app.database.schemas.learning_gaps import StudentLearningGapsResponse
from app.database.schemas.performance_profile import StudentPerformanceProfile
from app.database.schemas.recommendations import StudentRecommendationsResponse


# ---------------------------------------------------------------------------
# Aggregated Distribution Models
# ---------------------------------------------------------------------------

class LearnerDistribution(BaseModel):
    """Distribution of learner classifications across the institution."""
    needs_improvement: int = 0
    developing: int = 0
    good: int = 0
    high_performing: int = 0
    insufficient_data: int = 0


class LearningGapsDistribution(BaseModel):
    """Distribution of active diagnosed learning gaps across the institution."""
    concept_gaps: int = 0
    answer_writing_gaps: int = 0
    scheme_alignment_gaps: int = 0
    application_gaps: int = 0
    revision_gaps: int = 0
    consistency_gaps: int = 0
    total_active_gaps: int = 0


class TrendDistribution(BaseModel):
    """Distribution of student performance trends across the institution."""
    improving: int = 0
    stable: int = 0
    declining: int = 0
    insufficient_data: int = 0


# ---------------------------------------------------------------------------
# Highlighted Student Items
# ---------------------------------------------------------------------------

class TeacherStudentAttentionItem(BaseModel):
    """A student requiring academic support or attention (non-judgmental framing)."""
    id: str
    full_name: str
    usn: str
    branch: Optional[str] = None
    semester: Optional[int] = None
    section: Optional[str] = None
    classification: str
    overall_score: Optional[float] = None
    recent_score: Optional[float] = None
    improvement_trend: str
    high_severity_gaps_count: int
    support_reason: str = Field(description="Supportive, evidence-grounded reason for attention.")


class TeacherHighPerformingStudentItem(BaseModel):
    """A student demonstrating high academic performance candidate for enrichment."""
    id: str
    full_name: str
    usn: str
    branch: Optional[str] = None
    semester: Optional[int] = None
    section: Optional[str] = None
    overall_score: Optional[float] = None
    recent_score: Optional[float] = None
    strength_summary: str = Field(description="Summary of academic strengths and enrichment suitability.")


# ---------------------------------------------------------------------------
# Dashboard Overview Response
# ---------------------------------------------------------------------------

class TeacherDashboardSummaryResponse(BaseModel):
    """Overview payload for the teacher intelligence dashboard."""
    institution_id: Optional[str] = None
    institution_name: Optional[str] = None
    total_students: int
    students_with_sufficient_data: int
    students_with_insufficient_data: int
    learner_distribution: LearnerDistribution
    learning_gaps_distribution: LearningGapsDistribution
    performance_trends: TrendDistribution
    students_needing_attention: List[TeacherStudentAttentionItem] = Field(default_factory=list)
    high_performing_students: List[TeacherHighPerformingStudentItem] = Field(default_factory=list)
    generated_at: str


# ---------------------------------------------------------------------------
# Student List & Directory Models
# ---------------------------------------------------------------------------

class TeacherStudentListItem(BaseModel):
    """A single student row in the teacher's institution directory."""
    id: str
    full_name: str
    email: str
    usn: str
    branch: Optional[str] = None
    semester: Optional[int] = None
    section: Optional[str] = None
    academic_year: Optional[str] = None
    learner_classification: str
    confidence: str
    data_sufficiency: str
    overall_performance: Optional[float] = None
    recent_performance: Optional[float] = None
    improvement_trend: str
    learning_gap_count: int = 0
    primary_gap: Optional[str] = None
    total_attempts: int = 0


class TeacherStudentListResponse(BaseModel):
    """Paginated list of students in the institution with academic intelligence."""
    total_count: int
    filtered_count: int
    students: List[TeacherStudentListItem] = Field(default_factory=list)


# ---------------------------------------------------------------------------
# Single Student Intelligence Detail Models
# ---------------------------------------------------------------------------

class AcademicProfileData(BaseModel):
    """Basic academic identity for a student."""
    id: str
    full_name: str
    email: str
    usn: str
    branch: Optional[str] = None
    semester: Optional[int] = None
    section: Optional[str] = None
    academic_year: Optional[str] = None
    college_id: Optional[str] = None
    college_name: Optional[str] = None


class ProgressMetrics(BaseModel):
    """Longitudinal score progression and gap resolution metrics."""
    previous_score: Optional[float] = None
    recent_score: Optional[float] = None
    score_change: Optional[float] = None
    total_evaluations: int = 0
    active_gaps_count: int = 0
    high_priority_actions_count: int = 0


class TeacherStudentDetailResponse(BaseModel):
    """Comprehensive 360° academic intelligence view for an individual student."""
    academic_profile: AcademicProfileData
    performance_profile: StudentPerformanceProfile
    learner_profile: LearnerProfileResponse
    learning_gaps: StudentLearningGapsResponse
    recommendations: StudentRecommendationsResponse
    progress: ProgressMetrics
    generated_at: str
