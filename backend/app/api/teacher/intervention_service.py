"""
app/api/teacher/intervention_service.py
-----------------------------------------

Phase 38 — Academic Intervention & Faculty Action Center Service Layer.

Converts verified student academic intelligence (Phases 33–37) into deterministic,
evidence-grounded faculty interventions and prioritized cohort action feeds.

Guiding Principles:
1. 100% Deterministic: Derives interventions strictly from verified evaluation data,
   learning gaps, and learner profiles. No black-box ML.
2. Supportive & Actionable: Replaces punitive labels with constructive pedagogical
   directives for faculty.
3. Strict Institution Isolation: Scoped exclusively to current_user.college_id.
4. Zero Storage Overhead: Derives interventions on demand with zero database migrations.
"""

from __future__ import annotations

import collections
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.api.academic.assignment_service import (
    get_teacher_assigned_student_ids,
    verify_teacher_student_access,
)
from app.api.auth.dependencies import verify_student_access
from app.api.student.services import get_student_by_user_id, list_students_by_college
from app.api.students.classification_service import classify_learner
from app.api.students.gap_service import detect_learning_gaps
from app.api.students.performance_service import build_performance_profile
from app.api.students.recommendation_service import generate_recommendations
from app.api.teacher.service import _get_authorized_college_id
from app.core.roles import UserRole
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User
from app.database.schemas.faculty_intervention import (
    CohortInterventionsResponse,
    CohortInterventionSummary,
    FacultyInterventionItem,
    InterventionSeverityEnum,
    InterventionTypeEnum,
    StudentInterventionsResponse,
)
from app.database.schemas.learner_profile import (
    LearnerClassificationEnum,
    LearnerProfileResponse,
)
from app.database.schemas.learning_gaps import (
    GapSeverityEnum,
    GapTypeEnum,
    StudentLearningGapsResponse,
)
from app.database.schemas.performance_profile import StudentPerformanceProfile
from app.database.schemas.recommendations import StudentRecommendationsResponse


# ---------------------------------------------------------------------------
# Helpers: Deterministic ID Generation
# ---------------------------------------------------------------------------

def _make_intervention_id(student_id: uuid.UUID, itype: str, key: str) -> str:
    """Generate deterministic UUIDv5 for an intervention directive."""
    seed = f"{student_id}:{itype}:{key}"
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, seed))


# ---------------------------------------------------------------------------
# Core Engine: Derive Interventions for a Student
# ---------------------------------------------------------------------------

def derive_student_interventions(
    db: Session,
    student_user: User,
    perf: Optional[StudentPerformanceProfile] = None,
    learner: Optional[LearnerProfileResponse] = None,
    gaps: Optional[StudentLearningGapsResponse] = None,
    recs: Optional[StudentRecommendationsResponse] = None,
) -> List[FacultyInterventionItem]:
    """
    Derive prioritized faculty intervention directives for an individual student
    based on verified Phase 33–36 academic signals.
    """
    if perf is None:
        perf = build_performance_profile(db, student_user)
    if learner is None:
        learner = classify_learner(perf)
    if gaps is None:
        gaps = detect_learning_gaps(db, student_user)
    if recs is None:
        recs = generate_recommendations(db, student_user)

    now_iso = datetime.now(timezone.utc).isoformat()
    student_id_str = str(student_user.id)
    student_name = student_user.full_name or "Student"

    sp = getattr(student_user, "student_profile", None)
    usn = sp.usn if sp and sp.usn else "N/A"
    branch = sp.branch if sp else None
    sem = sp.semester if sp else None
    sec = sp.section if sp else None

    cls_val = learner.classification
    trend = perf.improvement_trend
    score_val = perf.overall_performance_score
    recent_val = perf.recent_performance_score

    interventions: List[FacultyInterventionItem] = []

    # ─────────────────────────────────────────────────────────────────────────
    # RULE 1: Insufficient Performance Data -> GENERAL_DIAGNOSTIC_ASSESSMENT
    # ─────────────────────────────────────────────────────────────────────────
    if perf.total_attempts < 2 or cls_val == LearnerClassificationEnum.INSUFFICIENT_DATA:
        interventions.append(
            FacultyInterventionItem(
                id=_make_intervention_id(student_user.id, "DIAGNOSTIC", "baseline"),
                student_id=student_id_str,
                student_name=student_name,
                usn=usn,
                branch=branch,
                semester=sem,
                section=sec,
                learner_classification=cls_val.value,
                intervention_type=InterventionTypeEnum.GENERAL_DIAGNOSTIC_ASSESSMENT,
                priority=1,
                severity=InterventionSeverityEnum.MODERATE,
                reason="Student has fewer than 2 evaluation attempts recorded. Baseline diagnostic evaluation needed.",
                supporting_evidence=[
                    f"Current evaluation attempts: {perf.total_attempts}",
                    "Data sufficiency: insufficient for empirical gap diagnosis",
                ],
                recommended_faculty_action=(
                    "Assign an introductory diagnostic assessment or syllabus baseline mock exam "
                    "(10–15 marks) to measure initial conceptual understanding."
                ),
                related_learning_gap=None,
                related_recommendation="Establish Diagnostic Baseline Profile",
                expected_academic_outcome=(
                    "Establish a verified diagnostic baseline and populate the topic performance matrix."
                ),
                performance_trend=trend,
                generated_at=now_iso,
            )
        )
        return interventions

    # ─────────────────────────────────────────────────────────────────────────
    # RULE 2: Declining Performance Trajectory Check
    # ─────────────────────────────────────────────────────────────────────────
    is_declining = trend == "declining"
    if is_declining:
        declining_sev = (
            InterventionSeverityEnum.CRITICAL
            if recent_val is not None and recent_val < 45.0
            else InterventionSeverityEnum.HIGH
        )
        interventions.append(
            FacultyInterventionItem(
                id=_make_intervention_id(student_user.id, "DECLINE", "trend"),
                student_id=student_id_str,
                student_name=student_name,
                usn=usn,
                branch=branch,
                semester=sem,
                section=sec,
                learner_classification=cls_val.value,
                intervention_type=InterventionTypeEnum.CONSISTENCY_SUPPORT,
                priority=1,
                severity=declining_sev,
                reason=f"Student exhibits a declining score trajectory across recent evaluations (recent score: {recent_val}%).",
                supporting_evidence=[
                    f"Overall cohort average: {score_val}%",
                    f"Recent evaluation score: {recent_val}%",
                    f"Improvement trend explanation: {perf.improvement_trend_explanation}",
                ],
                recommended_faculty_action=(
                    "Conduct an academic check-in to review recent evaluation deductions, "
                    "address exam anxiety, and reinforce weekly practice consistency."
                ),
                related_learning_gap="Consistency Gap" if any(g.gap_type == GapTypeEnum.CONSISTENCY_GAP for g in gaps.gaps) else None,
                related_recommendation="Timed Mock Practice for Score Stabilization",
                expected_academic_outcome="Halt score regression and stabilize test performance above 50%.",
                performance_trend=trend,
                generated_at=now_iso,
            )
        )

    # ─────────────────────────────────────────────────────────────────────────
    # RULE 3: Diagnosed Learning Gaps (from Phase 35)
    # ─────────────────────────────────────────────────────────────────────────
    for gap in gaps.gaps:
        # Match gap type to faculty intervention directive
        if gap.gap_type == GapTypeEnum.CONCEPT_GAP:
            itype = InterventionTypeEnum.CONCEPT_SUPPORT
            action = (
                f"Schedule a targeted conceptual remedial tutorial on '{gap.topic}'. "
                f"Review textbook definitions and fundamental theoretical principles."
            )
            outcome = f"Clarify conceptual understanding of {gap.topic} and raise topic accuracy to >= 65%."
        elif gap.gap_type == GapTypeEnum.ANSWER_WRITING_GAP:
            itype = InterventionTypeEnum.ANSWER_WRITING_SUPPORT
            action = (
                f"Demonstrate VTU standard answer formatting for '{gap.topic}'. "
                f"Guide student on point-wise structure, heading hierarchy, and technical depth."
            )
            outcome = f"Improve evaluated answer structure and quality on {gap.topic} to >= 70%."
        elif gap.gap_type == GapTypeEnum.SCHEME_ALIGNMENT_GAP:
            itype = InterventionTypeEnum.SCHEME_ALIGNMENT_SUPPORT
            action = (
                f"Review the official VTU Scheme of Evaluation for '{gap.topic}'. "
                f"Clarify mandatory step marks, required diagrams, and key technical phrases."
            )
            outcome = f"Align response presentation with VTU marking scheme rubrics and eliminate step-mark losses."
        elif gap.gap_type == GapTypeEnum.APPLICATION_GAP:
            itype = InterventionTypeEnum.APPLICATION_PRACTICE
            action = (
                f"Provide guided numerical problem walkthroughs or algorithmic exercises for '{gap.topic}'. "
                f"Supervise step-by-step problem-solving methodology."
            )
            outcome = f"Build competence in applying theoretical principles to complex numerical and application questions."
        elif gap.gap_type == GapTypeEnum.REVISION_GAP:
            itype = InterventionTypeEnum.REVISION_SUPPORT
            action = (
                f"Assign spaced retrieval practice and rapid recall summaries for '{gap.topic}' "
                f"to reverse memory decay from earlier modules."
            )
            outcome = f"Restore prior proficiency on {gap.topic} through structured spaced review."
        elif gap.gap_type == GapTypeEnum.CONSISTENCY_GAP:
            # Avoid duplicate if declining trend already generated CONSISTENCY_SUPPORT
            if is_declining and any(item.intervention_type == InterventionTypeEnum.CONSISTENCY_SUPPORT for item in interventions):
                continue
            itype = InterventionTypeEnum.CONSISTENCY_SUPPORT
            action = (
                "Help student establish regular weekly revision and mock exam practice intervals "
                "to reduce score volatility."
            )
            outcome = "Stabilize performance variance across all test cycles."
        else:
            itype = InterventionTypeEnum.CONCEPT_SUPPORT
            action = f"Provide general academic tutoring on '{gap.topic}'."
            outcome = f"Improve syllabus proficiency on {gap.topic}."

        # Severity mapping
        if gap.severity == GapSeverityEnum.HIGH:
            sev = InterventionSeverityEnum.CRITICAL if cls_val == LearnerClassificationEnum.NEEDS_IMPROVEMENT else InterventionSeverityEnum.HIGH
            prio = 1
        elif gap.severity == GapSeverityEnum.MODERATE:
            sev = InterventionSeverityEnum.MODERATE
            prio = 2
        else:
            sev = InterventionSeverityEnum.LOW
            prio = 3

        # Match with related recommendation if available
        matched_rec = None
        for r in recs.recommendations:
            if r.topic.lower() == gap.topic.lower() or r.learning_gap == gap.gap_type_label:
                matched_rec = r.title
                break

        evidence_items = [f"Diagnosed gap: {gap.gap_type_label} ({gap.severity.value} severity)"]
        if gap.performance_score is not None:
            evidence_items.append(f"Recorded topic score: {gap.performance_score}%")
        evidence_items.extend(gap.evidence[:2])

        interventions.append(
            FacultyInterventionItem(
                id=_make_intervention_id(student_user.id, itype.value, gap.topic),
                student_id=student_id_str,
                student_name=student_name,
                usn=usn,
                branch=branch,
                semester=sem,
                section=sec,
                learner_classification=cls_val.value,
                intervention_type=itype,
                priority=prio,
                severity=sev,
                reason=f"Diagnosed {gap.gap_type_label} on '{gap.topic}': {gap.explanation}",
                supporting_evidence=evidence_items,
                recommended_faculty_action=action,
                related_learning_gap=f"{gap.gap_type_label}: {gap.topic}",
                related_recommendation=matched_rec,
                expected_academic_outcome=outcome,
                performance_trend=trend,
                generated_at=now_iso,
            )
        )

    # ─────────────────────────────────────────────────────────────────────────
    # RULE 4: High Performing Students -> ENRICHMENT_FOR_HIGH_PERFORMER
    # ─────────────────────────────────────────────────────────────────────────
    is_high_performer = (
        cls_val == LearnerClassificationEnum.HIGH_PERFORMING
        or (score_val is not None and score_val >= 75.0 and gaps.high_severity_count == 0)
    )

    if is_high_performer and perf.total_attempts >= 2:
        interventions.append(
            FacultyInterventionItem(
                id=_make_intervention_id(student_user.id, "ENRICHMENT", "advanced"),
                student_id=student_id_str,
                student_name=student_name,
                usn=usn,
                branch=branch,
                semester=sem,
                section=sec,
                learner_classification=cls_val.value,
                intervention_type=InterventionTypeEnum.ENRICHMENT_FOR_HIGH_PERFORMER,
                priority=2,
                severity=InterventionSeverityEnum.LOW,
                reason=f"Demonstrated conceptual mastery (overall score: {score_val}%). Ready for academic enrichment.",
                supporting_evidence=[
                    f"Overall assessment score: {score_val}%",
                    f"Learner classification: {cls_val.value}",
                    f"Zero high-severity gaps across {perf.total_attempts} evaluations",
                ],
                recommended_faculty_action=(
                    "Assign higher-order engineering challenge questions, competitive exam (GATE) "
                    "problem sets, or recommend undergraduate research/project mentorship."
                ),
                related_learning_gap=None,
                related_recommendation="Higher-Order Challenge: Advanced Problem Solving",
                expected_academic_outcome=(
                    "Sustain university-level academic excellence and foster advanced technical problem solving."
                ),
                performance_trend=trend,
                generated_at=now_iso,
            )
        )

    # Deterministic sorting: priority ascending (1 first), severity ranking, alphabetical reason
    severity_order = {
        InterventionSeverityEnum.CRITICAL: 0,
        InterventionSeverityEnum.HIGH: 1,
        InterventionSeverityEnum.MODERATE: 2,
        InterventionSeverityEnum.LOW: 3,
    }
    interventions.sort(key=lambda item: (item.priority, severity_order[item.severity], item.reason))

    return interventions


# ---------------------------------------------------------------------------
# Service Endpoint: Individual Student Interventions
# ---------------------------------------------------------------------------

def get_student_interventions_dossier(
    db: Session,
    current_user: User,
    student_id: uuid.UUID,
) -> StudentInterventionsResponse:
    """
    Retrieve institution-scoped faculty intervention dossier for an individual student.
    Enforces strict institution boundary and role permissions.
    """
    _get_authorized_college_id(current_user)

    target_student = get_student_by_user_id(db, student_id)
    if target_student is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student not found.",
        )

    # Strictly enforce institution boundary and granular teacher assignment scope
    verify_teacher_student_access(
        db=db,
        current_user=current_user,
        student_user_id=target_student.id,
        student_college_id=target_student.college_id,
    )

    interventions = derive_student_interventions(db, target_student)

    sp = getattr(target_student, "student_profile", None)
    usn = sp.usn if sp and sp.usn else "N/A"
    cls_label = interventions[0].learner_classification if interventions else "INSUFFICIENT_DATA"

    return StudentInterventionsResponse(
        student_id=str(target_student.id),
        full_name=target_student.full_name or "Student",
        usn=usn,
        learner_classification=cls_label,
        total_interventions=len(interventions),
        interventions=interventions,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )


# ---------------------------------------------------------------------------
# Service Endpoint: Cohort Interventions Action Center
# ---------------------------------------------------------------------------

def get_cohort_interventions(
    db: Session,
    current_user: User,
    branch: Optional[str] = None,
    semester: Optional[int] = None,
    section: Optional[str] = None,
    intervention_type: Optional[str] = None,
    severity: Optional[str] = None,
    priority: Optional[int] = None,
    learner_classification: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> CohortInterventionsResponse:
    """
    Retrieve prioritized, institution-scoped cohort interventions for faculty.
    Aggregates intervention demand summary and applies academic/type filters.
    """
    college_id = _get_authorized_college_id(current_user)

    if current_user.role == UserRole.SUPER_ADMIN and college_id is None:
        stmt = (
            select(User)
            .options(joinedload(User.student_profile), joinedload(User.institution))
            .where(User.role == UserRole.STUDENT)
            .order_by(User.created_at.desc())
        )
        students: List[User] = list(db.execute(stmt).scalars().all())
        inst_name = "Global System Overview"
        inst_id_str = None
    elif current_user.role == UserRole.TEACHER:
        assigned_student_ids = get_teacher_assigned_student_ids(db, current_user)
        if not assigned_student_ids:
            students = []
        else:
            college_students = list_students_by_college(db, college_id)
            students = [s for s in college_students if s.id in assigned_student_ids]
        inst_name = (
            current_user.institution.name
            if getattr(current_user, "institution", None)
            else "Affiliated Institution"
        )
        inst_id_str = str(college_id) if college_id else None
    else:
        students = list_students_by_college(db, college_id)
        inst_name = (
            current_user.institution.name
            if getattr(current_user, "institution", None)
            else "Affiliated Institution"
        )
        inst_id_str = str(college_id) if college_id else None

    all_interventions: List[FacultyInterventionItem] = []
    gap_counter: collections.Counter = collections.Counter()
    itype_counter: collections.Counter = collections.Counter()
    declining_students: set = set()

    for s in students:
        s_interventions = derive_student_interventions(db, s)
        for item in s_interventions:
            all_interventions.append(item)
            itype_counter[item.intervention_type.value] += 1
            if item.related_learning_gap:
                gap_counter[item.related_learning_gap] += 1
            if item.reason and "declining" in item.reason.lower():
                declining_students.add(item.student_id)

    # ── Summary Computation across entire institution cohort ─────────────────
    immediate_count = sum(
        1 for item in all_interventions
        if item.severity in (InterventionSeverityEnum.CRITICAL, InterventionSeverityEnum.HIGH)
    )
    monitoring_count = sum(
        1 for item in all_interventions
        if item.severity == InterventionSeverityEnum.MODERATE
    )
    enrichment_count = sum(
        1 for item in all_interventions
        if item.intervention_type == InterventionTypeEnum.ENRICHMENT_FOR_HIGH_PERFORMER
    )

    most_common_gap = gap_counter.most_common(1)[0][0] if gap_counter else None
    most_common_itype = itype_counter.most_common(1)[0][0] if itype_counter else None

    summary = CohortInterventionSummary(
        total_active_interventions=len(all_interventions),
        immediate_attention_count=immediate_count,
        monitoring_count=monitoring_count,
        enrichment_count=enrichment_count,
        most_common_gap=most_common_gap,
        most_common_intervention=most_common_itype,
        declining_students_count=len(declining_students),
    )

    # ── Apply In-Memory Filters ───────────────────────────────────────────────
    filtered = all_interventions

    if branch and branch.strip():
        b_term = branch.strip().lower()
        filtered = [item for item in filtered if item.branch and b_term in item.branch.lower()]

    if semester is not None:
        filtered = [item for item in filtered if item.semester == semester]

    if section and section.strip():
        sec_term = section.strip().lower()
        filtered = [item for item in filtered if item.section and sec_term in item.section.lower()]

    if intervention_type and intervention_type.strip():
        it_term = intervention_type.strip().upper()
        filtered = [item for item in filtered if item.intervention_type.value.upper() == it_term]

    if severity and severity.strip():
        sev_term = severity.strip().upper()
        filtered = [item for item in filtered if item.severity.value.upper() == sev_term]

    if priority is not None:
        filtered = [item for item in filtered if item.priority == priority]

    if learner_classification and learner_classification.strip():
        lc_term = learner_classification.strip().upper()
        filtered = [item for item in filtered if item.learner_classification.upper() == lc_term]

    if search and search.strip():
        s_term = search.strip().lower()
        filtered = [
            item for item in filtered
            if (s_term in item.student_name.lower()) or (s_term in item.usn.lower())
        ]

    # Deterministic priority sort: priority -> severity -> student name
    severity_order = {
        InterventionSeverityEnum.CRITICAL: 0,
        InterventionSeverityEnum.HIGH: 1,
        InterventionSeverityEnum.MODERATE: 2,
        InterventionSeverityEnum.LOW: 3,
    }
    filtered.sort(
        key=lambda item: (item.priority, severity_order[item.severity], item.student_name, item.reason)
    )

    total_count = len(all_interventions)
    filtered_count = len(filtered)
    paged_items = filtered[offset : offset + limit]

    return CohortInterventionsResponse(
        institution_id=inst_id_str,
        institution_name=inst_name,
        summary=summary,
        total_count=total_count,
        filtered_count=filtered_count,
        interventions=paged_items,
    )
