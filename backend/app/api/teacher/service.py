"""
app/api/teacher/service.py
----------------------------

Phase 37 — Teacher Intelligence Dashboard Service Layer.

Aggregates institution-scoped student performance intelligence, classifications,
diagnosed learning gaps, and recommendations for authorized teachers and administrators.

Design Principles:
1. Strict Institution Boundary: Scopes every query by `current_user.college_id`.
   Cross-institution leakage is impossible.
2. Zero ML Duplication: Directly invokes Phase 33–36 services.
3. Supportive Framing: Categorizes students needing support with non-judgmental,
   constructive language ("Needs attention", "High-priority learning gaps").
4. Anti-N+1 Efficiency: Efficiently iterates over cohort data in-memory.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.api.academic.assignment_service import (
    get_teacher_assigned_student_ids,
    verify_teacher_offering_access,
    verify_teacher_student_access,
)
from app.api.auth.dependencies import verify_student_access
from app.api.student.services import get_student_by_user_id, list_students_by_college
from app.api.students.classification_service import classify_learner
from app.api.students.gap_service import detect_learning_gaps
from app.api.students.performance_service import build_performance_profile
from app.api.students.recommendation_service import generate_recommendations
from app.core.roles import UserRole
from app.database.models.academic_assignment import StudentEnrollment
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User
from app.database.repositories.evaluation_attempt_repository import (
    get_attempts_for_student,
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
from app.database.schemas.teacher_dashboard import (
    AcademicProfileData,
    LearnerDistribution,
    LearningGapsDistribution,
    ProgressMetrics,
    TeacherDashboardSummaryResponse,
    TeacherHighPerformingStudentItem,
    TeacherStudentAttentionItem,
    TeacherStudentDetailResponse,
    TeacherStudentListItem,
    TeacherStudentListResponse,
    TrendDistribution,
)


# ---------------------------------------------------------------------------
# Helper: Verify Caller Authorization and Extract College ID
# ---------------------------------------------------------------------------

def _fetch_all_college_students(db: Session, college_id: Optional[uuid.UUID]) -> List[User]:
    """
    Fetch all students in a college without silent 200-row truncation.
    Delegates to list_students_by_college in 500-row batches so existing
    repository mocks remain compatible.
    """
    if college_id is None:
        return []
    page_size = 500
    offset = 0
    results: List[User] = []
    seen_ids: set[uuid.UUID] = set()
    while True:
        batch = list_students_by_college(db, college_id, limit=page_size, offset=offset)
        if not batch:
            break
        new_items = [u for u in batch if getattr(u, "id", None) not in seen_ids]
        if not new_items:
            break
        for u in new_items:
            if getattr(u, "id", None) is not None:
                seen_ids.add(u.id)
        results.extend(new_items)
        if len(batch) < page_size:
            break
        offset += page_size
    return results


def _get_authorized_college_id(current_user: User) -> Optional[uuid.UUID]:
    """
    Validate that the caller is a TEACHER, ADMIN, or SUPER_ADMIN and
    return their effective college_id.
    """
    if current_user.role not in (UserRole.TEACHER, UserRole.ADMIN, UserRole.SUPER_ADMIN):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: Teacher or Admin credentials required.",
        )

    if current_user.role != UserRole.SUPER_ADMIN and current_user.college_id is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User is not affiliated with any college/institution.",
        )

    return current_user.college_id


# ---------------------------------------------------------------------------
# 1. Institution Dashboard Summary
# ---------------------------------------------------------------------------

def get_teacher_dashboard_summary(
    db: Session,
    current_user: User,
) -> TeacherDashboardSummaryResponse:
    """
    Compute aggregate academic intelligence metrics for the caller's institution.
    """
    college_id = _get_authorized_college_id(current_user)
    now_iso = datetime.now(timezone.utc).isoformat()

    # 1. Fetch institution students
    if current_user.role == UserRole.SUPER_ADMIN and college_id is None:
        stmt = (
            select(User)
            .options(joinedload(User.student_profile), joinedload(User.institution))
            .where(User.role == UserRole.STUDENT)
            .order_by(User.created_at.desc())
        )
        students: List[User] = list(db.execute(stmt).scalars().all())
        inst_name = "Global Institution Overview"
        inst_id_str = None
    elif current_user.role == UserRole.TEACHER:
        assigned_student_ids = get_teacher_assigned_student_ids(db, current_user)
        if not assigned_student_ids:
            students = []
        else:
            college_students = _fetch_all_college_students(db, college_id)
            students = [s for s in college_students if s.id in assigned_student_ids]
        inst_name = (
            current_user.institution.name
            if getattr(current_user, "institution", None)
            else "Affiliated Institution"
        )
        inst_id_str = str(college_id) if college_id else None
    else:
        students = _fetch_all_college_students(db, college_id)
        inst_name = (
            current_user.institution.name
            if getattr(current_user, "institution", None)
            else "Affiliated Institution"
        )
        inst_id_str = str(college_id) if college_id else None

    # Handle 0 students
    if not students:
        return TeacherDashboardSummaryResponse(
            institution_id=inst_id_str,
            institution_name=inst_name,
            total_students=0,
            students_with_sufficient_data=0,
            students_with_insufficient_data=0,
            learner_distribution=LearnerDistribution(),
            learning_gaps_distribution=LearningGapsDistribution(),
            performance_trends=TrendDistribution(),
            students_needing_attention=[],
            high_performing_students=[],
            generated_at=now_iso,
        )

    # 2. Iterate and aggregate cohort intelligence
    sufficient_count = 0
    insufficient_count = 0

    learner_dist = LearnerDistribution()
    gaps_dist = LearningGapsDistribution()
    trend_dist = TrendDistribution()

    attention_candidates: List[Dict[str, Any]] = []
    high_perf_candidates: List[TeacherHighPerformingStudentItem] = []

    for s in students:
        sp = getattr(s, "student_profile", None)
        usn = sp.usn if sp else "N/A"
        branch = sp.branch if sp else None
        sem = sp.semester if sp else None
        sec = sp.section if sp else None

        # Phase 33 & 34 & 35 (reuse precomputed perf profile to avoid duplicate queries)
        perf: StudentPerformanceProfile = build_performance_profile(db, s)
        learner: LearnerProfileResponse = classify_learner(perf)
        gaps: StudentLearningGapsResponse = detect_learning_gaps(db, s, performance_profile=perf)

        # Data sufficiency
        if perf.total_attempts >= 3:
            sufficient_count += 1
        else:
            insufficient_count += 1

        # Classification distribution
        cls_val = learner.classification
        if cls_val == LearnerClassificationEnum.NEEDS_IMPROVEMENT:
            learner_dist.needs_improvement += 1
        elif cls_val == LearnerClassificationEnum.DEVELOPING:
            learner_dist.developing += 1
        elif cls_val == LearnerClassificationEnum.GOOD:
            learner_dist.good += 1
        elif cls_val == LearnerClassificationEnum.HIGH_PERFORMING:
            learner_dist.high_performing += 1
        else:
            learner_dist.insufficient_data += 1

        # Gaps distribution
        for g in gaps.gaps:
            gaps_dist.total_active_gaps += 1
            if g.gap_type == GapTypeEnum.CONCEPT_GAP:
                gaps_dist.concept_gaps += 1
            elif g.gap_type == GapTypeEnum.ANSWER_WRITING_GAP:
                gaps_dist.answer_writing_gaps += 1
            elif g.gap_type == GapTypeEnum.SCHEME_ALIGNMENT_GAP:
                gaps_dist.scheme_alignment_gaps += 1
            elif g.gap_type == GapTypeEnum.APPLICATION_GAP:
                gaps_dist.application_gaps += 1
            elif g.gap_type == GapTypeEnum.REVISION_GAP:
                gaps_dist.revision_gaps += 1
            elif g.gap_type == GapTypeEnum.CONSISTENCY_GAP:
                gaps_dist.consistency_gaps += 1

        # Trend distribution
        t_key = perf.improvement_trend
        if t_key == "improving":
            trend_dist.improving += 1
        elif t_key == "stable":
            trend_dist.stable += 1
        elif t_key == "declining":
            trend_dist.declining += 1
        else:
            trend_dist.insufficient_data += 1

        # Check for attention: Needs Improvement OR high severity gaps OR declining trend
        is_at_risk = (
            cls_val == LearnerClassificationEnum.NEEDS_IMPROVEMENT
            or gaps.high_severity_count > 0
            or t_key == "declining"
        )
        if is_at_risk and perf.total_attempts > 0:
            reasons = []
            if gaps.high_severity_count > 0:
                reasons.append(f"{gaps.high_severity_count} high-severity learning gap(s)")
            if t_key == "declining":
                reasons.append("declining recent performance")
            if cls_val == LearnerClassificationEnum.NEEDS_IMPROVEMENT:
                reasons.append("foundational understanding support recommended")

            reason_str = "Needs attention: " + "; ".join(reasons) + "."

            attention_candidates.append({
                "item": TeacherStudentAttentionItem(
                    id=str(s.id),
                    full_name=s.full_name or "Student",
                    usn=usn,
                    branch=branch,
                    semester=sem,
                    section=sec,
                    classification=learner.classification.value,
                    overall_score=perf.overall_performance_score,
                    recent_score=perf.recent_performance_score,
                    improvement_trend=t_key,
                    high_severity_gaps_count=gaps.high_severity_count,
                    support_reason=reason_str,
                ),
                "severity_rank": gaps.high_severity_count * 100 + (100.0 - (perf.overall_performance_score or 50.0)),
            })

        # High Performing
        if cls_val == LearnerClassificationEnum.HIGH_PERFORMING:
            high_perf_candidates.append(
                TeacherHighPerformingStudentItem(
                    id=str(s.id),
                    full_name=s.full_name or "Student",
                    usn=usn,
                    branch=branch,
                    semester=sem,
                    section=sec,
                    overall_score=perf.overall_performance_score,
                    recent_score=perf.recent_performance_score,
                    strength_summary=(
                        f"Consistently strong scores ({perf.overall_performance_score or 0:.1f}%) "
                        f"across evaluated topics; suitable for advanced challenge and higher-order synthesis."
                    ),
                )
            )

    # Sort attention list by priority (highest severity deficits first)
    attention_candidates.sort(key=lambda x: -x["severity_rank"])
    attention_list = [c["item"] for c in attention_candidates[:12]]

    # Sort high-performing list by overall score descending
    high_perf_candidates.sort(key=lambda x: -(x.overall_score or 0.0))
    high_perf_list = high_perf_candidates[:12]

    return TeacherDashboardSummaryResponse(
        institution_id=inst_id_str,
        institution_name=inst_name,
        total_students=len(students),
        students_with_sufficient_data=sufficient_count,
        students_with_insufficient_data=insufficient_count,
        learner_distribution=learner_dist,
        learning_gaps_distribution=gaps_dist,
        performance_trends=trend_dist,
        students_needing_attention=attention_list,
        high_performing_students=high_perf_list,
        generated_at=now_iso,
    )


# ---------------------------------------------------------------------------
# 2. Institution Student Directory with Filtering & Search
# ---------------------------------------------------------------------------

def list_teacher_students(
    db: Session,
    current_user: User,
    *,
    branch: Optional[str] = None,
    semester: Optional[int] = None,
    section: Optional[str] = None,
    offering_id: Optional[uuid.UUID] = None,
    classification: Optional[str] = None,
    min_score: Optional[float] = None,
    max_score: Optional[float] = None,
    has_gaps: Optional[bool] = None,
    search: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> TeacherStudentListResponse:
    """
    Query and return an institution-scoped student list with academic intelligence.
    For TEACHER role, strictly scoped to students in assigned class offerings.
    """
    college_id = _get_authorized_college_id(current_user)

    if current_user.role == UserRole.SUPER_ADMIN and college_id is None:
        stmt = (
            select(User)
            .options(joinedload(User.student_profile), joinedload(User.institution))
            .where(User.role == UserRole.STUDENT)
            .order_by(User.created_at.desc())
        )
        candidates: List[User] = list(db.execute(stmt).scalars().all())
    elif current_user.role == UserRole.TEACHER:
        assigned_student_ids = get_teacher_assigned_student_ids(db, current_user)
        if not assigned_student_ids:
            candidates = []
        else:
            college_students = _fetch_all_college_students(db, college_id)
            candidates = [s for s in college_students if s.id in assigned_student_ids]
    else:
        candidates = _fetch_all_college_students(db, college_id)

    # Optional filter by specific class offering
    if offering_id is not None:
        verify_teacher_offering_access(db, current_user, offering_id)
        stmt = select(StudentEnrollment.student_id).where(
            StudentEnrollment.offering_id == offering_id,
            StudentEnrollment.is_active.is_(True),
        )
        offering_student_ids = set(db.execute(stmt).scalars().all())
        candidates = [s for s in candidates if s.id in offering_student_ids]

    total_in_scope = len(candidates)

    # Institution-scoped filtering by academic metadata
    if branch and branch.strip():
        b_term = branch.strip().lower()
        candidates = [
            s for s in candidates
            if getattr(s, "student_profile", None)
            and getattr(s.student_profile, "branch", None)
            and b_term in s.student_profile.branch.lower()
        ]

    if semester is not None:
        candidates = [
            s for s in candidates
            if getattr(s, "student_profile", None)
            and getattr(s.student_profile, "semester", None) == semester
        ]

    if section and section.strip():
        sec_term = section.strip().lower()
        candidates = [
            s for s in candidates
            if getattr(s, "student_profile", None)
            and getattr(s.student_profile, "section", None)
            and sec_term in s.student_profile.section.lower()
        ]

    # Institution-scoped text search (name or USN)
    if search and search.strip():
        term = search.strip().lower()
        candidates = [
            s for s in candidates
            if (s.full_name and term in s.full_name.lower())
            or (
                getattr(s, "student_profile", None)
                and getattr(s.student_profile, "usn", None)
                and term in s.student_profile.usn.lower()
            )
        ]

    enriched_items: List[TeacherStudentListItem] = []

    for s in candidates:
        sp = getattr(s, "student_profile", None)
        usn = sp.usn if sp else "N/A"
        s_branch = sp.branch if sp else None
        s_sem = sp.semester if sp else None
        s_sec = sp.section if sp else None
        s_year = sp.academic_year if sp else None

        perf = build_performance_profile(db, s)
        learner = classify_learner(perf)
        gaps = detect_learning_gaps(db, s, performance_profile=perf)

        # Post-filter by classification
        if classification:
            if learner.classification.value.upper() != classification.strip().upper():
                continue

        # Post-filter by performance score
        if min_score is not None:
            if perf.overall_performance_score is None or perf.overall_performance_score < min_score:
                continue
        if max_score is not None:
            if perf.overall_performance_score is None or perf.overall_performance_score > max_score:
                continue

        # Post-filter by learning gaps presence
        if has_gaps is not None:
            if has_gaps and gaps.total_gaps == 0:
                continue
            if not has_gaps and gaps.total_gaps > 0:
                continue

        primary_gap = gaps.primary_gap_type.value if gaps.primary_gap_type else None

        enriched_items.append(
            TeacherStudentListItem(
                id=str(s.id),
                full_name=s.full_name or "Student",
                email=s.email,
                usn=usn,
                branch=s_branch,
                semester=s_sem,
                section=s_sec,
                academic_year=s_year,
                learner_classification=learner.classification.value,
                confidence=learner.confidence.value,
                data_sufficiency=learner.data_sufficiency.value,
                overall_performance=perf.overall_performance_score,
                recent_performance=perf.recent_performance_score,
                improvement_trend=perf.improvement_trend,
                learning_gap_count=gaps.total_gaps,
                primary_gap=primary_gap,
                total_attempts=perf.total_attempts,
            )
        )

    filtered_count = len(enriched_items)
    paged_items = enriched_items[offset : offset + limit]

    return TeacherStudentListResponse(
        total_count=total_in_scope,
        filtered_count=filtered_count,
        students=paged_items,
    )


# ---------------------------------------------------------------------------
# 3. Individual Student Intelligence 360° View
# ---------------------------------------------------------------------------

def get_teacher_student_detail(
    db: Session,
    current_user: User,
    student_id: uuid.UUID,
) -> TeacherStudentDetailResponse:
    """
    Retrieve comprehensive 360° academic intelligence for an individual student.
    Enforces cross-college authorization checks (returns 403 on cross-institution).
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

    now_iso = datetime.now(timezone.utc).isoformat()
    sp = getattr(target_student, "student_profile", None)
    inst = getattr(target_student, "institution", None)

    # Phase 33 Performance Profile
    perf_profile = build_performance_profile(db, target_student)

    # Phase 34 Learner Classification
    learner_profile = classify_learner(perf_profile)

    # Phase 35 Diagnosed Gaps (reuse perf_profile to avoid redundant query)
    learning_gaps = detect_learning_gaps(db, target_student, performance_profile=perf_profile)

    # Phase 36 Personalized Recommendations
    recommendations = generate_recommendations(db, target_student)

    # Longitudinal progress calculations
    attempts = get_attempts_for_student(db, target_student.id, limit=100)
    prev_score: Optional[float] = None
    rec_score: Optional[float] = perf_profile.recent_performance_score
    score_change: Optional[float] = None

    if len(attempts) >= 2:
        mid = len(attempts) // 2
        # attempts are newest first
        recent_sub = attempts[:mid]
        earlier_sub = attempts[mid:]
        prev_score = round(sum(a.score_percentage for a in earlier_sub) / len(earlier_sub), 1)
        rec_score = round(sum(a.score_percentage for a in recent_sub) / len(recent_sub), 1)
        score_change = round(rec_score - prev_score, 1)

    progress = ProgressMetrics(
        previous_score=prev_score,
        recent_score=rec_score,
        score_change=score_change,
        total_evaluations=perf_profile.total_attempts,
        active_gaps_count=learning_gaps.total_gaps,
        high_priority_actions_count=sum(1 for r in recommendations.recommendations if r.priority <= 2),
    )

    academic_profile = AcademicProfileData(
        id=str(target_student.id),
        full_name=target_student.full_name or "Student",
        email=target_student.email,
        usn=sp.usn if sp else "N/A",
        branch=sp.branch if sp else None,
        semester=sp.semester if sp else None,
        section=sp.section if sp else None,
        academic_year=sp.academic_year if sp else None,
        college_id=str(target_student.college_id) if target_student.college_id else None,
        college_name=inst.name if inst else None,
    )

    return TeacherStudentDetailResponse(
        academic_profile=academic_profile,
        performance_profile=perf_profile,
        learner_profile=learner_profile,
        learning_gaps=learning_gaps,
        recommendations=recommendations,
        progress=progress,
        generated_at=now_iso,
    )
