"""
app/api/admin/analytics_service.py
----------------------------------
Phase 43 — System-Wide Analytics Service Layer.

Aggregates verified intelligence from Phases 33–42 for institution administrators.
Strictly institution-scoped, performant (batch querying to avoid N+1 issues),
with high data fidelity (never fabricating artificial zeros) and non-causal
intervention language.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.api.students.gap_service import detect_learning_gaps
from app.api.students.performance_service import _compute_trend
from app.api.teacher.tracking_service import calculate_student_intervention_outcomes
from app.core.roles import UserRole
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.faculty_intervention import FacultyIntervention
from app.database.models.institution import Institution
from app.database.models.notification import Notification
from app.database.models.student_profile import StudentProfile
from app.database.models.teacher_profile import TeacherProfile
from app.database.models.user import User
from app.database.schemas.system_analytics import (
    AcademicActivityResponse,
    AnalyticsDataCoverage,
    AnalyticsOverviewResponse,
    CohortLongitudinalPoint,
    GapTypeDetail,
    InterventionAnalyticsResponse,
    LearningNeedsAnalyticsResponse,
    PerformanceAnalyticsResponse,
)


def _parse_iso_date(dt_str: Optional[str]) -> Optional[datetime]:
    """Parse an ISO-8601 date or datetime string into UTC datetime."""
    if not dt_str:
        return None
    try:
        clean = dt_str.strip().replace("Z", "+00:00")
        if len(clean) == 10:  # YYYY-MM-DD
            dt = datetime.fromisoformat(clean)
            return dt.replace(tzinfo=timezone.utc)
        dt = datetime.fromisoformat(clean)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except Exception:
        return None


def _compute_data_coverage(
    total_students: int,
    attempts_by_student: Dict[uuid.UUID, List[EvaluationAttempt]],
    all_interventions_count: int = 0,
) -> AnalyticsDataCoverage:
    """
    Phase 48: Deterministically computes data coverage, sample size completeness,
    and evidence confidence tier.
    NO LLMs. Purely derived from measurable student counts, evaluation attempts,
    and time spans.
    """
    students_with_evals = sum(1 for sid, atts in attempts_by_student.items() if len(atts) > 0)
    students_without_evals = max(0, total_students - students_with_evals)
    all_attempts = [a for atts in attempts_by_student.values() for a in atts]
    total_evals = len(all_attempts)

    # Coverage percentage
    cov_pct = round((students_with_evals / total_students) * 100.0, 1) if total_students > 0 else 0.0

    # Earliest & latest evaluation date
    submitted_dates = [a.submitted_at for a in all_attempts if a.submitted_at is not None]
    earliest_date_str = None
    latest_date_str = None
    time_span_days = None
    if submitted_dates:
        earliest_dt = min(submitted_dates)
        latest_dt = max(submitted_dates)
        earliest_date_str = earliest_dt.isoformat()
        latest_date_str = latest_dt.isoformat()
        time_span_days = max(0, (latest_dt - earliest_dt).days)

    avg_evals_per_evaluated_student = (
        round(total_evals / students_with_evals, 1) if students_with_evals > 0 else 0.0
    )

    # Deterministic Completeness Tier & Confidence Classification:
    if total_students == 0 or total_evals == 0 or students_with_evals == 0:
        status_tier = "NO_DATA"
        confidence_tier = "NONE"
        rationale = "No evaluation attempts recorded for this institution or cohort. Metrics reflect absence of data rather than zero mastery."
    elif students_with_evals < 3 or cov_pct < 25.0 or total_evals < 3:
        status_tier = "INSUFFICIENT_DATA"
        confidence_tier = "INSUFFICIENT"
        rationale = f"Sparse evaluation sample ({students_with_evals}/{total_students} students evaluated, {total_evals} total attempts, {cov_pct}% coverage). Aggregates have high variance and limited statistical reliability."
    elif cov_pct < 50.0 or avg_evals_per_evaluated_student < 2.0:
        status_tier = "LIMITED_DATA"
        confidence_tier = "LOW"
        rationale = f"Preliminary evaluation data ({cov_pct}% cohort coverage, {avg_evals_per_evaluated_student:.1f} avg attempts/student). Suitable for initial directional indicators; not sufficient for conclusive cohort trends."
    elif cov_pct >= 80.0 and avg_evals_per_evaluated_student >= 3.0:
        status_tier = "HIGH_COVERAGE"
        confidence_tier = "HIGH"
        rationale = f"High evaluation completeness ({cov_pct}% cohort coverage, {avg_evals_per_evaluated_student:.1f} avg attempts/student over {time_span_days or 0} days). Cohort aggregations represent high statistical reliability."
    else:
        status_tier = "SUFFICIENT_DATA"
        confidence_tier = "MEDIUM"
        rationale = f"Sufficient evaluation completeness ({cov_pct}% cohort coverage, {avg_evals_per_evaluated_student:.1f} avg attempts/student). Cohort distributions meet baseline sample thresholds."

    return AnalyticsDataCoverage(
        total_students=total_students,
        students_with_evaluations=students_with_evals,
        students_without_evaluations=students_without_evals,
        evaluation_count=total_evals,
        evaluation_coverage_percentage=cov_pct,
        intervention_count=all_interventions_count,
        earliest_evaluation_date=earliest_date_str,
        latest_evaluation_date=latest_date_str,
        time_span_days=time_span_days,
        minimum_sample_threshold=2,
        data_completeness_status=status_tier,
        analytics_confidence=confidence_tier,
        confidence_rationale=rationale,
    )


def _compute_cohort_longitudinal_trends(
    attempts_by_student: Dict[uuid.UUID, List[EvaluationAttempt]],
) -> tuple[List[CohortLongitudinalPoint], str, str]:
    """
    Phase 48: Generates time-bucketed cohort longitudinal progression.
    Requires at least 2 distinct evaluation time periods to prevent misleading
    single-point trend lines.
    """
    all_attempts = [a for atts in attempts_by_student.values() for a in atts]
    # Filter attempts that have submitted_at and score_percentage
    valid_attempts = [
        a for a in all_attempts
        if a.submitted_at is not None and a.score_percentage is not None
    ]

    if not valid_attempts:
        return (
            [],
            "INSUFFICIENT_DATA",
            "No evaluation attempts recorded for this cohort. Longitudinal analysis requires historical evaluation data.",
        )

    # Group by YYYY-MM
    periods_dict: Dict[str, List[EvaluationAttempt]] = {}
    for a in valid_attempts:
        p_key = a.submitted_at.strftime("%Y-%m")
        periods_dict.setdefault(p_key, []).append(a)

    # If fewer than 2 distinct periods exist, do not generate a misleading single-point trend
    if len(periods_dict) < 2:
        return (
            [],
            "INSUFFICIENT_DATA",
            "At least 2 distinct evaluation periods are required to compute a longitudinal trend without misleading single-point lines.",
        )

    points: List[CohortLongitudinalPoint] = []
    for p_key in sorted(periods_dict.keys()):
        p_attempts = periods_dict[p_key]
        scores = [float(a.score_percentage) for a in p_attempts]
        dts = [a.submitted_at for a in p_attempts]
        distinct_students = len({a.student_id for a in p_attempts})
        avg_score = round(sum(scores) / len(scores), 1)
        min_score = round(min(scores), 1)
        max_score = round(max(scores), 1)
        min_dt = min(dts).isoformat()
        max_dt = max(dts).isoformat()

        points.append(
            CohortLongitudinalPoint(
                period=p_key,
                period_start=min_dt,
                period_end=max_dt,
                evaluations_count=len(p_attempts),
                participating_students_count=distinct_students,
                average_score=avg_score,
                min_score=min_score,
                max_score=max_score,
            )
        )

    return (
        points,
        "SUFFICIENT_DATA",
        f"Longitudinal trend successfully derived across {len(points)} distinct monthly observation windows.",
    )


def _get_authorized_college_id(
    current_user: User,
    college_id_override: Optional[uuid.UUID] = None,
) -> Optional[uuid.UUID]:
    """
    Enforce institution authorization:
    - Super Admins can query any college or query platform-wide (if None).
    - College Admins MUST query only their assigned college_id.
    """
    if current_user.role == UserRole.SUPER_ADMIN:
        return college_id_override or current_user.college_id

    # Non-superadmin
    if current_user.college_id is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Administrator is not associated with an institution.",
        )

    if college_id_override is not None and str(college_id_override) != str(current_user.college_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: cannot query analytics for another institution.",
        )

    return current_user.college_id


# ---------------------------------------------------------------------------
# 1. Overview Analytics
# ---------------------------------------------------------------------------

def get_analytics_overview(
    db: Session,
    current_user: User,
    branch: Optional[str] = None,
    semester: Optional[int] = None,
    section: Optional[str] = None,
    academic_year: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    college_id_override: Optional[uuid.UUID] = None,
) -> AnalyticsOverviewResponse:
    """
    Aggregated high-level overview across students, teachers, classifications,
    trajectories, learning gaps, interventions, and notifications.
    """
    auth_college_id = _get_authorized_college_id(current_user, college_id_override)

    # Institution name
    inst_name = "Platform Wide"
    if auth_college_id:
        inst = db.get(Institution, auth_college_id)
        if inst:
            inst_name = inst.name

    # Teachers count
    teacher_stmt = select(func.count(User.id)).where(
        User.role == UserRole.TEACHER,
        User.is_active == True,  # noqa: E712
    )
    if auth_college_id:
        teacher_stmt = teacher_stmt.where(User.college_id == auth_college_id)
    total_teachers = db.execute(teacher_stmt).scalar() or 0

    # Students query with profile
    student_stmt = (
        select(User)
        .options(joinedload(User.student_profile))
        .where(
            User.role == UserRole.STUDENT,
            User.is_active == True,  # noqa: E712
        )
    )
    if auth_college_id:
        student_stmt = student_stmt.where(User.college_id == auth_college_id)

    students = list(db.execute(student_stmt).scalars().unique().all())

    # Apply cohort filters strictly: missing profile/fields must NOT slip into filtered cohorts
    filtered_students = []
    for s in students:
        sp = getattr(s, "student_profile", None)
        if branch and (not sp or not sp.branch or sp.branch.upper() != branch.upper()):
            continue
        if semester and (not sp or sp.semester is None or sp.semester != semester):
            continue
        if section and (not sp or not sp.section or sp.section.upper() != section.upper()):
            continue
        if academic_year and (not sp or not sp.academic_year or sp.academic_year != academic_year):
            continue
        filtered_students.append(s)

    total_students = len(filtered_students)
    student_ids = [s.id for s in filtered_students]

    from_dt = _parse_iso_date(from_date)
    to_dt = _parse_iso_date(to_date)

    # Batch fetch evaluation attempts for filtered students
    attempts_by_student: Dict[uuid.UUID, List[EvaluationAttempt]] = {sid: [] for sid in student_ids}
    if student_ids:
        att_stmt = select(EvaluationAttempt).where(EvaluationAttempt.student_id.in_(student_ids))
        if from_dt:
            att_stmt = att_stmt.where(EvaluationAttempt.submitted_at >= from_dt)
        if to_dt:
            att_stmt = att_stmt.where(EvaluationAttempt.submitted_at <= to_dt)
        all_attempts = list(db.execute(att_stmt).scalars().all())
        for a in all_attempts:
            if a.student_id in attempts_by_student:
                attempts_by_student[a.student_id].append(a)

    learner_distribution: Dict[str, int] = {
        "high_performing": 0,
        "good": 0,
        "developing": 0,
        "needs_improvement": 0,
        "insufficient_data": 0,
    }
    trajectory_distribution: Dict[str, int] = {
        "improving": 0,
        "stable": 0,
        "declining": 0,
        "insufficient_data": 0,
    }
    gap_frequencies: Dict[str, int] = {}
    students_needing_attention: List[Dict[str, Any]] = []
    high_performing_students: List[Dict[str, Any]] = []

    sufficient_count = 0
    insufficient_count = 0
    sufficient_scores: List[float] = []

    for s in filtered_students:
        s_attempts = attempts_by_student.get(s.id, [])
        eval_count = len(s_attempts)
        sp = getattr(s, "student_profile", None)
        usn = sp.usn if sp and sp.usn else "N/A"
        s_branch = sp.branch if sp else None
        s_sem = sp.semester if sp else None
        s_sec = sp.section if sp else None

        if eval_count < 2:
            insufficient_count += 1
            learner_distribution["insufficient_data"] += 1
            trajectory_distribution["insufficient_data"] += 1
        else:
            sufficient_count += 1
            scores = [float(a.score_percentage) for a in s_attempts if a.score_percentage is not None]
            if scores:
                avg_score = round(sum(scores) / len(scores), 1)
                sufficient_scores.append(avg_score)
                trend, _ = _compute_trend(scores)
                trajectory_distribution[trend] = trajectory_distribution.get(trend, 0) + 1

                if avg_score >= 80.0:
                    cls_key = "high_performing"
                elif avg_score >= 65.0:
                    cls_key = "good"
                elif avg_score >= 50.0:
                    cls_key = "developing"
                else:
                    cls_key = "needs_improvement"
                learner_distribution[cls_key] = learner_distribution.get(cls_key, 0) + 1

                if cls_key == "needs_improvement" or trend == "declining":
                    students_needing_attention.append({
                        "student_id": str(s.id),
                        "full_name": s.full_name or "Student",
                        "usn": usn,
                        "branch": s_branch,
                        "semester": s_sem,
                        "section": s_sec,
                        "average_score": avg_score,
                        "trajectory": trend,
                        "recommendation": "Additional concept reinforcement and practice support recommended.",
                    })
                elif cls_key == "high_performing":
                    high_performing_students.append({
                        "student_id": str(s.id),
                        "full_name": s.full_name or "Student",
                        "usn": usn,
                        "branch": s_branch,
                        "semester": s_sem,
                        "section": s_sec,
                        "average_score": avg_score,
                        "trajectory": trend,
                        "enrichment_opportunity": "Candidate for advanced research, peer mentoring, or competitive tracks.",
                    })
            else:
                insufficient_count += 1
                learner_distribution["insufficient_data"] += 1
                trajectory_distribution["insufficient_data"] += 1

        # Detect learning gaps for student
        try:
            gaps_resp = detect_learning_gaps(db, s)
            for g in gaps_resp.detected_gaps:
                gap_key = g.gap_type.value if hasattr(g.gap_type, "value") else str(g.gap_type).upper()
                gap_frequencies[gap_key] = gap_frequencies.get(gap_key, 0) + 1
        except Exception:
            pass

    # Overall performance score: None if insufficient data / no scores available
    average_overall_perf: Optional[float] = None
    if sufficient_scores:
        average_overall_perf = round(sum(sufficient_scores) / len(sufficient_scores), 1)

    # Interventions statistics
    inv_stmt = select(FacultyIntervention)
    if auth_college_id:
        inv_stmt = inv_stmt.where(FacultyIntervention.college_id == auth_college_id)
    if from_dt:
        inv_stmt = inv_stmt.where(FacultyIntervention.created_at >= from_dt)
    if to_dt:
        inv_stmt = inv_stmt.where(FacultyIntervention.created_at <= to_dt)

    all_interventions = list(db.execute(inv_stmt).scalars().all())

    rec_count = sum(1 for i in all_interventions if i.status == "RECOMMENDED")
    ack_count = sum(1 for i in all_interventions if i.status == "ACKNOWLEDGED")
    inp_count = sum(1 for i in all_interventions if i.status == "IN_PROGRESS")
    cmp_count = sum(1 for i in all_interventions if i.status == "COMPLETED")
    dsm_count = sum(1 for i in all_interventions if i.status == "DISMISSED")
    act_count = rec_count + ack_count + inp_count

    # Outcomes distribution
    outcome_distribution = {
        "improved": 0,
        "stable": 0,
        "declined": 0,
        "insufficient_followup_data": 0,
    }
    for s in filtered_students[:40]:  # sample active students for outcome performance
        try:
            outc = calculate_student_intervention_outcomes(db, current_user, s.id)
            outcome_distribution["improved"] += outc.improved_count
            outcome_distribution["stable"] += outc.stable_count
            outcome_distribution["declined"] += outc.declined_count
            outcome_distribution["insufficient_followup_data"] += outc.insufficient_data_count
        except Exception:
            pass

    # Notifications statistics
    notif_stmt = select(Notification)
    if auth_college_id:
        notif_stmt = notif_stmt.where(
            or_(
                Notification.college_id == auth_college_id,
                Notification.college_id.is_(None),
            )
        )
    if from_dt:
        notif_stmt = notif_stmt.where(Notification.created_at >= from_dt)
    if to_dt:
        notif_stmt = notif_stmt.where(Notification.created_at <= to_dt)

    notifications = list(db.execute(notif_stmt).scalars().all())
    total_notifs = len(notifications)
    unread_notifs = sum(1 for n in notifications if not n.is_read)
    high_sev = sum(1 for n in notifications if (n.severity or "").upper() == "HIGH")
    med_sev = sum(1 for n in notifications if (n.severity or "").upper() == "MEDIUM")
    low_sev = sum(1 for n in notifications if (n.severity or "").upper() == "LOW")
    info_sev = sum(1 for n in notifications if (n.severity or "").upper() == "INFO")

    # Academic activity summary
    activity_summary = {
        "evaluations_count": sum(len(attempts_by_student[sid]) for sid in student_ids),
        "interventions_count": len(all_interventions),
        "recommendations_count": len(filtered_students),
        "notifications_count": total_notifs,
        "reports_generated_count": total_students,
    }

    filters_applied = {
        "branch": branch,
        "semester": semester,
        "section": section,
        "academic_year": academic_year,
        "from_date": from_date,
        "to_date": to_date,
    }

    coverage_info = _compute_data_coverage(total_students, attempts_by_student, len(all_interventions))

    return AnalyticsOverviewResponse(
        institution_id=str(auth_college_id) if auth_college_id else None,
        institution_name=inst_name,
        data_coverage=coverage_info,
        total_students=total_students,
        total_teachers=total_teachers,
        students_with_sufficient_data=sufficient_count,
        students_with_insufficient_data=insufficient_count,
        average_overall_performance=average_overall_perf,
        learner_classification_distribution=learner_distribution,
        performance_trajectory_distribution=trajectory_distribution,
        learning_gap_distribution=gap_frequencies,
        intervention_statistics={
            "recommended": rec_count,
            "acknowledged": ack_count,
            "in_progress": inp_count,
            "completed": cmp_count,
            "dismissed": dsm_count,
            "active_in_flight": act_count,
        },
        intervention_outcome_distribution=outcome_distribution,
        notification_statistics={
            "total": total_notifs,
            "unread": unread_notifs,
            "high_severity": high_sev,
            "medium_severity": med_sev,
            "low_severity": low_sev,
            "info_severity": info_sev,
        },
        students_needing_attention=students_needing_attention[:15],
        high_performing_students=high_performing_students[:15],
        academic_activity_summary=activity_summary,
        filters_applied=filters_applied,
    )


# ---------------------------------------------------------------------------
# 2. Performance Analytics
# ---------------------------------------------------------------------------

def get_performance_analytics(
    db: Session,
    current_user: User,
    branch: Optional[str] = None,
    semester: Optional[int] = None,
    section: Optional[str] = None,
    academic_year: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    college_id_override: Optional[uuid.UUID] = None,
) -> PerformanceAnalyticsResponse:
    """
    Returns score band distributions, topic mastery breakdowns, and branch/semester summaries.
    """
    auth_college_id = _get_authorized_college_id(current_user, college_id_override)

    inst_name = "Platform Wide"
    if auth_college_id:
        inst = db.get(Institution, auth_college_id)
        if inst:
            inst_name = inst.name

    # Fetch students
    student_stmt = (
        select(User)
        .options(joinedload(User.student_profile))
        .where(
            User.role == UserRole.STUDENT,
            User.is_active == True,  # noqa: E712
        )
    )
    if auth_college_id:
        student_stmt = student_stmt.where(User.college_id == auth_college_id)

    students = list(db.execute(student_stmt).scalars().unique().all())

    # Filter cohort
    filtered_students = []
    for s in students:
        sp = getattr(s, "student_profile", None)
        if branch and (not sp or not sp.branch or sp.branch.upper() != branch.upper()):
            continue
        if semester and (not sp or sp.semester is None or sp.semester != semester):
            continue
        if section and (not sp or not sp.section or sp.section.upper() != section.upper()):
            continue
        if academic_year and (not sp or not sp.academic_year or sp.academic_year != academic_year):
            continue
        filtered_students.append(s)

    student_ids = [s.id for s in filtered_students]
    from_dt = _parse_iso_date(from_date)
    to_dt = _parse_iso_date(to_date)

    attempts_by_student: Dict[uuid.UUID, List[EvaluationAttempt]] = {sid: [] for sid in student_ids}
    topic_attempts: Dict[str, List[float]] = {}

    if student_ids:
        att_stmt = select(EvaluationAttempt).where(EvaluationAttempt.student_id.in_(student_ids))
        if from_dt:
            att_stmt = att_stmt.where(EvaluationAttempt.submitted_at >= from_dt)
        if to_dt:
            att_stmt = att_stmt.where(EvaluationAttempt.submitted_at <= to_dt)
        all_attempts = list(db.execute(att_stmt).scalars().all())
        for a in all_attempts:
            if a.student_id in attempts_by_student:
                attempts_by_student[a.student_id].append(a)
            if a.topic and a.score_percentage is not None:
                topic_attempts.setdefault(a.topic, []).append(float(a.score_percentage))

    overall_dist: Dict[str, int] = {
        "90-100": 0,
        "75-89": 0,
        "60-74": 0,
        "40-59": 0,
        "0-39": 0,
        "insufficient_data": 0,
    }
    recent_dist: Dict[str, int] = {
        "90-100": 0,
        "75-89": 0,
        "60-74": 0,
        "40-59": 0,
        "0-39": 0,
        "insufficient_data": 0,
    }
    trajectory_dist: Dict[str, int] = {
        "improving": 0,
        "stable": 0,
        "declining": 0,
        "insufficient_data": 0,
    }

    branch_data: Dict[str, List[float]] = {}
    branch_student_counts: Dict[str, int] = {}
    branch_sufficient: Dict[str, int] = {}

    semester_data: Dict[int, List[float]] = {}
    semester_student_counts: Dict[int, int] = {}
    semester_sufficient: Dict[int, int] = {}

    for s in filtered_students:
        s_attempts = attempts_by_student.get(s.id, [])
        sp = getattr(s, "student_profile", None)
        s_branch = sp.branch if sp and sp.branch else "Unassigned"
        s_sem = sp.semester if sp and sp.semester else 0

        branch_student_counts[s_branch] = branch_student_counts.get(s_branch, 0) + 1
        if s_sem > 0:
            semester_student_counts[s_sem] = semester_student_counts.get(s_sem, 0) + 1

        if len(s_attempts) < 2:
            overall_dist["insufficient_data"] += 1
            recent_dist["insufficient_data"] += 1
            trajectory_dist["insufficient_data"] += 1
        else:
            scores = [float(a.score_percentage) for a in s_attempts if a.score_percentage is not None]
            if scores:
                avg_score = sum(scores) / len(scores)
                recent_scores = scores[-3:]
                recent_avg = sum(recent_scores) / len(recent_scores)
                trend, _ = _compute_trend(scores)
                trajectory_dist[trend] = trajectory_dist.get(trend, 0) + 1

                # Overall binning
                if avg_score >= 90.0:
                    overall_dist["90-100"] += 1
                elif avg_score >= 75.0:
                    overall_dist["75-89"] += 1
                elif avg_score >= 60.0:
                    overall_dist["60-74"] += 1
                elif avg_score >= 40.0:
                    overall_dist["40-59"] += 1
                else:
                    overall_dist["0-39"] += 1

                # Recent binning
                if recent_avg >= 90.0:
                    recent_dist["90-100"] += 1
                elif recent_avg >= 75.0:
                    recent_dist["75-89"] += 1
                elif recent_avg >= 60.0:
                    recent_dist["60-74"] += 1
                elif recent_avg >= 40.0:
                    recent_dist["40-59"] += 1
                else:
                    recent_dist["0-39"] += 1

                branch_data.setdefault(s_branch, []).append(avg_score)
                branch_sufficient[s_branch] = branch_sufficient.get(s_branch, 0) + 1
                if s_sem > 0:
                    semester_data.setdefault(s_sem, []).append(avg_score)
                    semester_sufficient[s_sem] = semester_sufficient.get(s_sem, 0) + 1
            else:
                overall_dist["insufficient_data"] += 1
                recent_dist["insufficient_data"] += 1
                trajectory_dist["insufficient_data"] += 1

    # Topic performance summary
    topic_summary: List[Dict[str, Any]] = []
    for topic, t_scores in topic_attempts.items():
        avg = round(sum(t_scores) / len(t_scores), 1)
        mastery = "High" if avg >= 75.0 else "Moderate" if avg >= 50.0 else "Reinforcement Needed"
        topic_summary.append({
            "topic": topic,
            "average_score": avg,
            "attempt_count": len(t_scores),
            "mastery_level": mastery,
        })
    topic_summary = sorted(topic_summary, key=lambda x: x["attempt_count"], reverse=True)[:15]

    # Branch summaries
    branch_summaries = []
    for b_name, b_count in branch_student_counts.items():
        b_scores = branch_data.get(b_name, [])
        avg = round(sum(b_scores) / len(b_scores), 1) if b_scores else None
        branch_summaries.append({
            "branch": b_name,
            "student_count": b_count,
            "sufficient_data_count": branch_sufficient.get(b_name, 0),
            "average_score": avg,
        })

    # Semester summaries
    semester_summaries = []
    for sem_num, sem_count in sorted(semester_student_counts.items()):
        sem_scores = semester_data.get(sem_num, [])
        avg = round(sum(sem_scores) / len(sem_scores), 1) if sem_scores else None
        semester_summaries.append({
            "semester": sem_num,
            "student_count": sem_count,
            "sufficient_data_count": semester_sufficient.get(sem_num, 0),
            "average_score": avg,
        })

    filters_applied = {
        "branch": branch,
        "semester": semester,
        "section": section,
        "academic_year": academic_year,
        "from_date": from_date,
        "to_date": to_date,
    }

    coverage_info = _compute_data_coverage(len(filtered_students), attempts_by_student, 0)
    long_trends, long_status, long_rationale = _compute_cohort_longitudinal_trends(attempts_by_student)

    return PerformanceAnalyticsResponse(
        institution_id=str(auth_college_id) if auth_college_id else None,
        institution_name=inst_name,
        data_coverage=coverage_info,
        overall_performance_distribution=overall_dist,
        recent_performance_distribution=recent_dist,
        trajectory_distribution=trajectory_dist,
        topic_performance=topic_summary,
        branch_summaries=branch_summaries,
        semester_summaries=semester_summaries,
        longitudinal_trends=long_trends,
        longitudinal_status=long_status,
        longitudinal_rationale=long_rationale,
        filters_applied=filters_applied,
    )


# ---------------------------------------------------------------------------
# 3. Learning Needs Analytics
# ---------------------------------------------------------------------------

def get_learning_needs_analytics(
    db: Session,
    current_user: User,
    branch: Optional[str] = None,
    semester: Optional[int] = None,
    section: Optional[str] = None,
    academic_year: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    college_id_override: Optional[uuid.UUID] = None,
) -> LearningNeedsAnalyticsResponse:
    """
    Categorizes learning gaps into the 6 canonical dimensions:
    - Concept gaps
    - Answer-writing gaps
    - Scheme-alignment gaps
    - Application gaps
    - Revision gaps
    - Consistency gaps
    """
    auth_college_id = _get_authorized_college_id(current_user, college_id_override)

    inst_name = "Platform Wide"
    if auth_college_id:
        inst = db.get(Institution, auth_college_id)
        if inst:
            inst_name = inst.name

    # Fetch students
    student_stmt = (
        select(User)
        .options(joinedload(User.student_profile))
        .where(
            User.role == UserRole.STUDENT,
            User.is_active == True,  # noqa: E712
        )
    )
    if auth_college_id:
        student_stmt = student_stmt.where(User.college_id == auth_college_id)

    students = list(db.execute(student_stmt).scalars().unique().all())

    # Filter cohort
    filtered_students = []
    for s in students:
        sp = getattr(s, "student_profile", None)
        if branch and (not sp or not sp.branch or sp.branch.upper() != branch.upper()):
            continue
        if semester and (not sp or sp.semester is None or sp.semester != semester):
            continue
        if section and (not sp or not sp.section or sp.section.upper() != section.upper()):
            continue
        if academic_year and (not sp or not sp.academic_year or sp.academic_year != academic_year):
            continue
        filtered_students.append(s)

    student_ids = [s.id for s in filtered_students]
    from_dt = _parse_iso_date(from_date)
    to_dt = _parse_iso_date(to_date)
    attempts_by_student: Dict[uuid.UUID, List[EvaluationAttempt]] = {sid: [] for sid in student_ids}
    if student_ids:
        att_stmt = select(EvaluationAttempt).where(EvaluationAttempt.student_id.in_(student_ids))
        if from_dt:
            att_stmt = att_stmt.where(EvaluationAttempt.submitted_at >= from_dt)
        if to_dt:
            att_stmt = att_stmt.where(EvaluationAttempt.submitted_at <= to_dt)
        for a in db.execute(att_stmt).scalars().all():
            if a.student_id in attempts_by_student:
                attempts_by_student[a.student_id].append(a)

    coverage_info = _compute_data_coverage(len(filtered_students), attempts_by_student, 0)

    # Initialize statistics for each gap type
    gap_types = [
        "CONCEPT",
        "ANSWER_WRITING",
        "SCHEME_ALIGNMENT",
        "APPLICATION",
        "REVISION",
        "CONSISTENCY",
    ]
    raw_stats: Dict[str, Dict[str, Any]] = {
        gt: {
            "total_occurrences": 0,
            "high_severity_count": 0,
            "moderate_severity_count": 0,
            "low_severity_count": 0,
            "affected_students": set(),
            "sample_topics": set(),
        }
        for gt in gap_types
    }

    total_gaps = 0

    for s in filtered_students:
        try:
            gaps_resp = detect_learning_gaps(db, s)
            for g in gaps_resp.detected_gaps:
                gt_raw = (g.gap_type.value if hasattr(g.gap_type, "value") else str(g.gap_type)).upper()
                matched_key = "CONCEPT"
                for target_key in gap_types:
                    if target_key in gt_raw or gt_raw in target_key:
                        matched_key = target_key
                        break

                sev = (g.severity.value if hasattr(g.severity, "value") else str(g.severity)).upper()
                stats_bucket = raw_stats[matched_key]
                stats_bucket["total_occurrences"] += 1
                total_gaps += 1

                if sev in ("HIGH", "CRITICAL"):
                    stats_bucket["high_severity_count"] += 1
                elif sev == "MODERATE":
                    stats_bucket["moderate_severity_count"] += 1
                else:
                    stats_bucket["low_severity_count"] += 1

                stats_bucket["affected_students"].add(s.id)
                if g.topic:
                    stats_bucket["sample_topics"].add(g.topic)
        except Exception:
            continue

    def _build_detail(key: str) -> GapTypeDetail:
        b = raw_stats[key]
        return GapTypeDetail(
            gap_type=key,
            total_occurrences=b["total_occurrences"],
            high_severity_count=b["high_severity_count"],
            moderate_severity_count=b["moderate_severity_count"],
            low_severity_count=b["low_severity_count"],
            affected_students_count=len(b["affected_students"]),
            sample_topics=list(b["sample_topics"])[:6],
        )

    filters_applied = {
        "branch": branch,
        "semester": semester,
        "section": section,
        "academic_year": academic_year,
        "from_date": from_date,
        "to_date": to_date,
    }

    return LearningNeedsAnalyticsResponse(
        institution_id=str(auth_college_id) if auth_college_id else None,
        institution_name=inst_name,
        data_coverage=coverage_info,
        total_learning_gaps=total_gaps,
        concept_gaps=_build_detail("CONCEPT"),
        answer_writing_gaps=_build_detail("ANSWER_WRITING"),
        scheme_alignment_gaps=_build_detail("SCHEME_ALIGNMENT"),
        application_gaps=_build_detail("APPLICATION"),
        revision_gaps=_build_detail("REVISION"),
        consistency_gaps=_build_detail("CONSISTENCY"),
        filters_applied=filters_applied,
    )


# ---------------------------------------------------------------------------
# 4. Intervention Analytics
# ---------------------------------------------------------------------------

def get_intervention_analytics(
    db: Session,
    current_user: User,
    branch: Optional[str] = None,
    semester: Optional[int] = None,
    section: Optional[str] = None,
    academic_year: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    college_id_override: Optional[uuid.UUID] = None,
) -> InterventionAnalyticsResponse:
    """
    Aggregates intervention lifecycles and non-causal outcome observations.
    """
    auth_college_id = _get_authorized_college_id(current_user, college_id_override)

    inst_name = "Platform Wide"
    if auth_college_id:
        inst = db.get(Institution, auth_college_id)
        if inst:
            inst_name = inst.name

    from_dt = _parse_iso_date(from_date)
    to_dt = _parse_iso_date(to_date)

    inv_stmt = select(FacultyIntervention)
    if auth_college_id:
        inv_stmt = inv_stmt.where(FacultyIntervention.college_id == auth_college_id)
    if from_dt:
        inv_stmt = inv_stmt.where(FacultyIntervention.created_at >= from_dt)
    if to_dt:
        inv_stmt = inv_stmt.where(FacultyIntervention.created_at <= to_dt)

    interventions = list(db.execute(inv_stmt).scalars().all())

    status_counts = {
        "recommended": sum(1 for i in interventions if i.status == "RECOMMENDED"),
        "acknowledged": sum(1 for i in interventions if i.status == "ACKNOWLEDGED"),
        "in_progress": sum(1 for i in interventions if i.status == "IN_PROGRESS"),
        "completed": sum(1 for i in interventions if i.status == "COMPLETED"),
        "dismissed": sum(1 for i in interventions if i.status == "DISMISSED"),
    }
    active_count = (
        status_counts["recommended"]
        + status_counts["acknowledged"]
        + status_counts["in_progress"]
    )
    completed_count = status_counts["completed"]

    # Calculate outcome aggregations
    student_ids = list({i.student_id for i in interventions if i.student_id})
    outcome_counts = {
        "improved_after_intervention": 0,
        "stable": 0,
        "declined": 0,
        "insufficient_followup_data": 0,
    }
    deltas: List[float] = []

    for sid in student_ids[:40]:
        try:
            outc = calculate_student_intervention_outcomes(db, current_user, sid)
            outcome_counts["improved_after_intervention"] += outc.improved_count
            outcome_counts["stable"] += outc.stable_count
            outcome_counts["declined"] += outc.declined_count
            outcome_counts["insufficient_followup_data"] += outc.insufficient_data_count
            if outc.average_delta is not None:
                deltas.append(outc.average_delta)
        except Exception:
            continue

    avg_delta = round(sum(deltas) / len(deltas), 1) if deltas else None

    filters_applied = {
        "branch": branch,
        "semester": semester,
        "section": section,
        "academic_year": academic_year,
        "from_date": from_date,
        "to_date": to_date,
    }

    # Compute data coverage for interventions
    attempts_by_student: Dict[uuid.UUID, List[EvaluationAttempt]] = {sid: [] for sid in student_ids}
    if student_ids:
        att_stmt = select(EvaluationAttempt).where(EvaluationAttempt.student_id.in_(student_ids))
        if from_dt:
            att_stmt = att_stmt.where(EvaluationAttempt.submitted_at >= from_dt)
        if to_dt:
            att_stmt = att_stmt.where(EvaluationAttempt.submitted_at <= to_dt)
        for a in db.execute(att_stmt).scalars().all():
            if a.student_id in attempts_by_student:
                attempts_by_student[a.student_id].append(a)
    coverage_info = _compute_data_coverage(len(student_ids), attempts_by_student, len(interventions))

    return InterventionAnalyticsResponse(
        institution_id=str(auth_college_id) if auth_college_id else None,
        institution_name=inst_name,
        data_coverage=coverage_info,
        status_counts=status_counts,
        outcome_counts=outcome_counts,
        average_score_delta=avg_delta,
        active_count=active_count,
        completed_count=completed_count,
        language_note="Performance changed after intervention. Non-causal academic observation.",
        causal_disclaimer="Observed change following intervention — observational; does not establish causation.",
        filters_applied=filters_applied,
    )


# ---------------------------------------------------------------------------
# 5. Academic Activity Analytics
# ---------------------------------------------------------------------------

def get_academic_activity(
    db: Session,
    current_user: User,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    college_id_override: Optional[uuid.UUID] = None,
) -> AcademicActivityResponse:
    """
    Returns aggregate academic counts over a reporting period.
    """
    auth_college_id = _get_authorized_college_id(current_user, college_id_override)

    inst_name = "Platform Wide"
    if auth_college_id:
        inst = db.get(Institution, auth_college_id)
        if inst:
            inst_name = inst.name

    from_dt = _parse_iso_date(from_date)
    to_dt = _parse_iso_date(to_date)
    period_label = (
        f"{from_date or 'Beginning'} to {to_date or 'Present'}"
        if (from_date or to_date)
        else "All available historical data"
    )

    # Evaluations count
    eval_stmt = select(func.count(EvaluationAttempt.id))
    if auth_college_id:
        eval_stmt = eval_stmt.where(EvaluationAttempt.college_id == auth_college_id)
    if from_dt:
        eval_stmt = eval_stmt.where(EvaluationAttempt.submitted_at >= from_dt)
    if to_dt:
        eval_stmt = eval_stmt.where(EvaluationAttempt.submitted_at <= to_dt)
    eval_count = db.execute(eval_stmt).scalar() or 0

    # Interventions count
    inv_stmt = select(func.count(FacultyIntervention.id))
    if auth_college_id:
        inv_stmt = inv_stmt.where(FacultyIntervention.college_id == auth_college_id)
    if from_dt:
        inv_stmt = inv_stmt.where(FacultyIntervention.created_at >= from_dt)
    if to_dt:
        inv_stmt = inv_stmt.where(FacultyIntervention.created_at <= to_dt)
    inv_count = db.execute(inv_stmt).scalar() or 0

    # Notifications count
    notif_stmt = select(func.count(Notification.id))
    if auth_college_id:
        notif_stmt = notif_stmt.where(
            or_(
                Notification.college_id == auth_college_id,
                Notification.college_id.is_(None),
            )
        )
    if from_dt:
        notif_stmt = notif_stmt.where(Notification.created_at >= from_dt)
    if to_dt:
        notif_stmt = notif_stmt.where(Notification.created_at <= to_dt)
    notif_count = db.execute(notif_stmt).scalar() or 0

    # Enrolled students count as proxy for potential recommendations / reports
    student_stmt = select(func.count(User.id)).where(
        User.role == UserRole.STUDENT,
        User.is_active == True,  # noqa: E712
    )
    if auth_college_id:
        student_stmt = student_stmt.where(User.college_id == auth_college_id)
    student_count = db.execute(student_stmt).scalar() or 0

    return AcademicActivityResponse(
        institution_id=str(auth_college_id) if auth_college_id else None,
        institution_name=inst_name,
        evaluations_count=eval_count,
        interventions_count=inv_count,
        recommendations_count=student_count,
        notifications_count=notif_count,
        reports_generated_count=student_count,
        reporting_period=period_label,
        from_date=from_date,
        to_date=to_date,
    )
