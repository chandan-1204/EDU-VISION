"""
app/database/schemas/system_analytics.py
----------------------------------------
Phase 43 — System-Wide Analytics & Dashboard Polish Schemas.

Pydantic schemas for institution-scoped administrative analytics endpoints:
- Overview analytics
- Performance analytics
- Learning need analytics
- Intervention analytics
- Academic activity analytics

Strictly supports data fidelity (no artificial zeros) and non-causal intervention language.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class GapTypeDetail(BaseModel):
    """
    Detailed analytics for a specific learning gap category.
    """
    gap_type: str = Field(..., description="Category: CONCEPT, ANSWER_WRITING, SCHEME_ALIGNMENT, APPLICATION, REVISION, CONSISTENCY")
    total_occurrences: int = Field(default=0, description="Total occurrences detected across cohort.")
    high_severity_count: int = Field(default=0, description="Count of HIGH or CRITICAL severity occurrences.")
    moderate_severity_count: int = Field(default=0, description="Count of MODERATE severity occurrences.")
    low_severity_count: int = Field(default=0, description="Count of LOW severity occurrences.")
    affected_students_count: int = Field(default=0, description="Number of distinct students exhibiting this gap.")
    sample_topics: List[str] = Field(default_factory=list, description="Representative academic topics.")


class AnalyticsDataCoverage(BaseModel):
    """
    Phase 48: Deterministic data quality, completeness status, and evidence confidence.
    """
    total_students: int = 0
    students_with_evaluations: int = 0
    students_without_evaluations: int = 0
    evaluation_count: int = 0
    evaluation_coverage_percentage: float = 0.0
    intervention_count: int = 0
    earliest_evaluation_date: Optional[str] = None
    latest_evaluation_date: Optional[str] = None
    time_span_days: Optional[int] = None
    minimum_sample_threshold: int = 2
    data_completeness_status: str = Field(
        default="NO_DATA",
        description="Completeness tier: NO_DATA, INSUFFICIENT_DATA, LIMITED_DATA, SUFFICIENT_DATA, HIGH_COVERAGE",
    )
    analytics_confidence: str = Field(
        default="INSUFFICIENT",
        description="Deterministic confidence rating: NONE, INSUFFICIENT, LOW, MEDIUM, HIGH",
    )
    confidence_rationale: str = Field(
        default="No evaluation data recorded for this cohort or institution.",
        description="Deterministic explanation of evidence quality and data sufficiency.",
    )


class CohortLongitudinalPoint(BaseModel):
    """
    Phase 48: Longitudinal time-bucketed performance progression for cohort analytics.
    """
    period: str = Field(..., description="Calendar time bucket label, e.g. '2026-09' or '2026-W38'.")
    period_start: str = Field(..., description="ISO datetime for start of observation window.")
    period_end: str = Field(..., description="ISO datetime for end of observation window.")
    evaluations_count: int = Field(default=0, description="Evaluations submitted within this time window.")
    participating_students_count: int = Field(default=0, description="Distinct students evaluated.")
    average_score: float = Field(..., description="Mean score percentage across window.")
    min_score: float = Field(..., description="Minimum score in window.")
    max_score: float = Field(..., description="Maximum score in window.")


class AnalyticsOverviewResponse(BaseModel):
    """
    GET /api/v1/admin/analytics/overview
    High-level institution-scoped academic overview.
    """
    institution_id: Optional[str] = None
    institution_name: str = "Institution"
    data_coverage: Optional[AnalyticsDataCoverage] = Field(default_factory=AnalyticsDataCoverage)
    total_students: int = 0
    total_teachers: int = 0
    students_with_sufficient_data: int = 0
    students_with_insufficient_data: int = 0
    average_overall_performance: Optional[float] = Field(
        default=None,
        description="Average score percentage across students with sufficient data. None if unavailable.",
    )
    learner_classification_distribution: Dict[str, int] = Field(
        default_factory=lambda: {
            "high_performing": 0,
            "good": 0,
            "developing": 0,
            "needs_improvement": 0,
            "insufficient_data": 0,
        }
    )
    performance_trajectory_distribution: Dict[str, int] = Field(
        default_factory=lambda: {
            "improving": 0,
            "stable": 0,
            "declining": 0,
            "insufficient_data": 0,
        }
    )
    learning_gap_distribution: Dict[str, int] = Field(default_factory=dict)
    intervention_statistics: Dict[str, int] = Field(
        default_factory=lambda: {
            "recommended": 0,
            "acknowledged": 0,
            "in_progress": 0,
            "completed": 0,
            "dismissed": 0,
            "active_in_flight": 0,
        }
    )
    intervention_outcome_distribution: Dict[str, int] = Field(
        default_factory=lambda: {
            "improved": 0,
            "stable": 0,
            "declined": 0,
            "insufficient_followup_data": 0,
        }
    )
    notification_statistics: Dict[str, int] = Field(
        default_factory=lambda: {
            "total": 0,
            "unread": 0,
            "high_severity": 0,
            "medium_severity": 0,
            "low_severity": 0,
            "info_severity": 0,
        }
    )
    students_needing_attention: List[Dict[str, Any]] = Field(default_factory=list)
    high_performing_students: List[Dict[str, Any]] = Field(default_factory=list)
    academic_activity_summary: Dict[str, int] = Field(default_factory=dict)
    filters_applied: Dict[str, Any] = Field(default_factory=dict)


class PerformanceAnalyticsResponse(BaseModel):
    """
    GET /api/v1/admin/analytics/performance
    Comprehensive performance and trajectory distributions.
    """
    institution_id: Optional[str] = None
    institution_name: str = "Institution"
    data_coverage: Optional[AnalyticsDataCoverage] = Field(default_factory=AnalyticsDataCoverage)
    overall_performance_distribution: Dict[str, int] = Field(
        default_factory=lambda: {
            "90-100": 0,
            "75-89": 0,
            "60-74": 0,
            "40-59": 0,
            "0-39": 0,
            "insufficient_data": 0,
        }
    )
    recent_performance_distribution: Dict[str, int] = Field(
        default_factory=lambda: {
            "90-100": 0,
            "75-89": 0,
            "60-74": 0,
            "40-59": 0,
            "0-39": 0,
            "insufficient_data": 0,
        }
    )
    trajectory_distribution: Dict[str, int] = Field(
        default_factory=lambda: {
            "improving": 0,
            "stable": 0,
            "declining": 0,
            "insufficient_data": 0,
        }
    )
    topic_performance: List[Dict[str, Any]] = Field(default_factory=list)
    branch_summaries: List[Dict[str, Any]] = Field(default_factory=list)
    semester_summaries: List[Dict[str, Any]] = Field(default_factory=list)
    longitudinal_trends: List[CohortLongitudinalPoint] = Field(
        default_factory=list,
        description="Phase 48: Longitudinal time progression across evaluation windows (minimum 2 periods).",
    )
    longitudinal_status: str = Field(
        default="INSUFFICIENT_DATA",
        description="SUFFICIENT_DATA or INSUFFICIENT_DATA (requires at least 2 distinct evaluation periods).",
    )
    longitudinal_rationale: str = Field(
        default="At least 2 evaluation periods are required to compute a reliable longitudinal trend without misleading single-point lines.",
        description="Deterministic explanation of longitudinal data availability.",
    )
    filters_applied: Dict[str, Any] = Field(default_factory=dict)


class LearningNeedsAnalyticsResponse(BaseModel):
    """
    GET /api/v1/admin/analytics/learning-needs
    Institution-scoped learning gaps breakdown by frequency and severity.
    """
    institution_id: Optional[str] = None
    institution_name: str = "Institution"
    data_coverage: Optional[AnalyticsDataCoverage] = Field(default_factory=AnalyticsDataCoverage)
    total_learning_gaps: int = 0
    concept_gaps: GapTypeDetail
    answer_writing_gaps: GapTypeDetail
    scheme_alignment_gaps: GapTypeDetail
    application_gaps: GapTypeDetail
    revision_gaps: GapTypeDetail
    consistency_gaps: GapTypeDetail
    filters_applied: Dict[str, Any] = Field(default_factory=dict)


class InterventionAnalyticsResponse(BaseModel):
    """
    GET /api/v1/admin/analytics/interventions
    Intervention lifecycle counts and non-causal outcome observations.
    """
    institution_id: Optional[str] = None
    institution_name: str = "Institution"
    data_coverage: Optional[AnalyticsDataCoverage] = Field(default_factory=AnalyticsDataCoverage)
    status_counts: Dict[str, int] = Field(
        default_factory=lambda: {
            "recommended": 0,
            "acknowledged": 0,
            "in_progress": 0,
            "completed": 0,
            "dismissed": 0,
        }
    )
    outcome_counts: Dict[str, int] = Field(
        default_factory=lambda: {
            "improved_after_intervention": 0,
            "stable": 0,
            "declined": 0,
            "insufficient_followup_data": 0,
        }
    )
    average_score_delta: Optional[float] = Field(
        default=None,
        description="Average score change for evaluated interventions.",
    )
    active_count: int = 0
    completed_count: int = 0
    language_note: str = "Performance changed after intervention. Non-causal academic observation."
    causal_disclaimer: str = "Observed change following intervention — observational; does not establish causation."
    filters_applied: Dict[str, Any] = Field(default_factory=dict)


class AcademicActivityResponse(BaseModel):
    """
    GET /api/v1/admin/analytics/activity
    Institution-scoped aggregate operational counts over a reporting period.
    """
    institution_id: Optional[str] = None
    institution_name: str = "Institution"
    evaluations_count: int = 0
    interventions_count: int = 0
    recommendations_count: int = 0
    notifications_count: int = 0
    reports_generated_count: int = 0
    reporting_period: str = "All available historical data"
    from_date: Optional[str] = None
    to_date: Optional[str] = None
