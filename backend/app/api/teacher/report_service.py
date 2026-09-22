"""
app/api/teacher/report_service.py
-----------------------------------

Phase 40 — Academic Reporting & Intelligence Export Service Layer.

Aggregates verified intelligence across Phases 33–39 into structured individual
360° student reports and institution-scoped cohort intelligence reports.
Supports optional reporting period date filtering and downloadable JSON exports.
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.academic.assignment_service import (
    get_teacher_assigned_student_ids,
    verify_teacher_student_access,
)
from app.api.auth.dependencies import verify_student_access
from app.api.student.services import get_student_by_user_id, list_students_by_college
from app.api.students.classification_service import classify_learner
from app.api.students.gap_service import detect_learning_gaps
from app.api.students.performance_service import (
    _compute_trend,
    build_performance_profile,
)
from app.api.students.recommendation_service import generate_recommendations
from app.api.teacher.intervention_service import derive_student_interventions
from app.api.teacher.service import _get_authorized_college_id
from app.api.teacher.tracking_service import (
    calculate_student_intervention_outcomes,
    get_institution_intervention_history,
    get_student_intervention_history,
)
from app.core.roles import UserRole
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.faculty_intervention import FacultyIntervention
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User
from app.database.repositories.evaluation_attempt_repository import (
    get_attempts_for_student,
)
from app.database.schemas.academic_report import (
    CohortAcademicReportResponse,
    LearnerClassificationReport,
    ReportMetadata,
    StudentAcademicIdentity,
    StudentAcademicReportResponse,
    StudentPerformanceSummary,
)
from app.database.schemas.faculty_intervention import (
    InterventionStatusEnum,
    StudentInterventionOutcomesResponse,
    TrackedInterventionItem,
)
from app.database.schemas.learner_profile import LearnerClassificationEnum
from app.database.schemas.performance_profile import (
    StudentPerformanceProfile,
    TopicPerformanceMetric,
)


# ---------------------------------------------------------------------------
# Helper: Date Parsing and Safe Filtering
# ---------------------------------------------------------------------------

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


def _filter_attempts_by_date(
    attempts: List[EvaluationAttempt],
    from_dt: Optional[datetime],
    to_dt: Optional[datetime],
) -> List[EvaluationAttempt]:
    """Filter evaluation attempts by created_at / submitted_at."""
    if not from_dt and not to_dt:
        return attempts

    filtered = []
    for att in attempts:
        att_time = getattr(att, "created_at", None) or getattr(att, "submitted_at", None)
        if not att_time:
            continue
        if att_time.tzinfo is None:
            att_time = att_time.replace(tzinfo=timezone.utc)
        else:
            att_time = att_time.astimezone(timezone.utc)

        if from_dt and att_time < from_dt:
            continue
        if to_dt and att_time > to_dt:
            continue
        filtered.append(att)
    return filtered


def _sanitize_filename(name: str) -> str:
    """Create safe filename component."""
    return re.sub(r"[^A-Za-z0-9_-]", "_", name)


# ---------------------------------------------------------------------------
# 1. Generate Individual Student 360° Academic Report
# ---------------------------------------------------------------------------

def generate_student_academic_report(
    db: Session,
    current_user: User,
    student_id: uuid.UUID,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
) -> StudentAcademicReportResponse:
    """
    Generate an individual student 360° academic report combining Phases 33–39.
    Enforces institution isolation and sanitizes all authentication secrets.
    """
    student_user = get_student_by_user_id(db, student_id)
    if not student_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with ID '{student_id}' not found.",
        )

    # Granular academic assignment and institution scoping check
    verify_teacher_student_access(
        db=db,
        current_user=current_user,
        student_user_id=student_user.id,
        student_college_id=student_user.college_id,
    )
    auth_college_id = current_user.college_id if current_user.role != UserRole.SUPER_ADMIN else student_user.college_id

    # Parse reporting period
    from_dt = _parse_iso_date(from_date)
    to_dt = _parse_iso_date(to_date)
    period_label = (
        f"{from_date or 'Beginning'} to {to_date or 'Present'}"
        if (from_date or to_date)
        else "All available historical data"
    )

    # Student Profile Details
    sp = getattr(student_user, "student_profile", None)
    usn = sp.usn if sp and sp.usn else "N/A"
    branch = sp.branch if sp else None
    sem = sp.semester if sp else None
    sec = sp.section if sp else None
    acad_yr = sp.academic_year if sp else None

    # Institution Details
    inst_name = None
    if student_user.college_id:
        inst = db.get(Institution, student_user.college_id)
        if inst:
            inst_name = inst.name

    academic_identity = StudentAcademicIdentity(
        id=str(student_user.id),
        full_name=student_user.full_name or "Student",
        institution_id=str(student_user.college_id) if student_user.college_id else None,
        institution_name=inst_name,
        usn=usn,
        branch=branch,
        semester=sem,
        section=sec,
        academic_year=acad_yr,
    )

    # Evaluation Attempts
    all_attempts = get_attempts_for_student(db, student_id)
    filtered_attempts = _filter_attempts_by_date(all_attempts, from_dt, to_dt)
    eval_count = len(filtered_attempts)

    # Determine Data Sufficiency
    if eval_count == 0:
        data_sufficiency = "insufficient"
    elif eval_count <= 2:
        data_sufficiency = "moderate"
    else:
        data_sufficiency = "sufficient"

    # Reuse Phase 33: Performance Profile
    if eval_count == 0:
        performance_summary = StudentPerformanceSummary(
            overall_score=None,
            recent_score=None,
            trend="insufficient_data",
            evaluations_count=0,
            topic_mastery={},
            strengths=[],
            attention_areas=["No evaluation attempts recorded within selected date range."] if (from_dt or to_dt) else [],
        )
        perf_for_cls = None
    else:
        # Chronological attempt ordering for trends
        chronological_attempts = sorted(
            filtered_attempts,
            key=lambda a: a.created_at if (a and hasattr(a, "created_at") and a.created_at is not None) else datetime.min.replace(tzinfo=timezone.utc),
        )
        scores = [a.score_percentage for a in chronological_attempts if a.score_percentage is not None]
        overall_score = round(sum(scores) / len(scores), 1) if scores else None
        recent_chunk = scores[-3:] if len(scores) >= 3 else scores
        recent_score = round(sum(recent_chunk) / len(recent_chunk), 1) if recent_chunk else None
        trend_key, _ = _compute_trend(scores) if len(scores) >= 2 else ("insufficient_data", "")

        # Topic breakdown
        topic_dict: Dict[str, List[float]] = {}
        for a in chronological_attempts:
            t = (a.topic or "General").strip()
            if a.score_percentage is not None:
                topic_dict.setdefault(t, []).append(a.score_percentage)

        topic_mastery = {
            t: {
                "average_score": round(sum(vals) / len(vals), 1),
                "attempts": len(vals),
            }
            for t, vals in topic_dict.items()
        }
        strengths = [t for t, m in topic_mastery.items() if m["average_score"] >= 75.0]
        attention_areas = [t for t, m in topic_mastery.items() if m["average_score"] < 60.0]

        performance_summary = StudentPerformanceSummary(
            overall_score=overall_score,
            recent_score=recent_score,
            trend=trend_key,
            evaluations_count=eval_count,
            topic_mastery=topic_mastery,
            strengths=strengths,
            attention_areas=attention_areas,
        )

        # Build or retrieve performance profile for downstream diagnostics
        try:
            perf_for_cls = build_performance_profile(db, student_user)
        except Exception:
            perf_for_cls = None

        if perf_for_cls is None or perf_for_cls.total_attempts == 0:
            sp = getattr(student_user, "student_profile", None)
            topic_metrics = [
                TopicPerformanceMetric(
                    topic=top_name,
                    attempts=m_data.get("attempts", 1),
                    questions_attempted=m_data.get("attempts", 1),
                    average_score=m_data.get("average_score"),
                    accuracy_percentage=m_data.get("average_score"),
                    strength_indicator="strong" if (m_data.get("average_score") or 0) >= 75.0 else ("moderate" if (m_data.get("average_score") or 0) >= 50.0 else "weak"),
                    trend=performance_summary.trend,
                )
                for top_name, m_data in performance_summary.topic_mastery.items()
            ]
            perf_for_cls = StudentPerformanceProfile(
                student_id=str(student_user.id),
                full_name=student_user.full_name or "Student",
                usn=sp.usn if sp else None,
                branch=sp.branch if sp else None,
                semester=sp.semester if sp else None,
                college_id=str(student_user.college_id) if student_user.college_id else None,
                total_attempts=eval_count,
                total_questions_attempted=eval_count,
                data_availability="limited" if eval_count <= 2 else "sufficient",
                overall_performance_score=performance_summary.overall_score,
                recent_performance_score=performance_summary.recent_score,
                improvement_trend=performance_summary.trend,
                improvement_trend_explanation="Trend grounded in evaluation attempts.",
                topic_performance=topic_metrics,
                strong_areas=performance_summary.strengths,
                areas_needing_attention=performance_summary.attention_areas,
                profile_generated_at=datetime.now(timezone.utc).isoformat(),
            )

    # Reuse Phase 34: Learner Classification
    if eval_count == 0 or perf_for_cls is None:
        learner_diagnostic = LearnerClassificationReport(
            classification="INSUFFICIENT_DATA",
            classification_label="Insufficient Data",
            confidence=0.0,
            rationale="Insufficient evaluation records available to establish an academic diagnostic.",
        )
        lp_resp = None
    else:
        lp_resp = classify_learner(perf_for_cls)
        conf_val = 0.75
        if hasattr(lp_resp.confidence, "value"):
            if lp_resp.confidence.value == "high":
                conf_val = 0.95
            elif lp_resp.confidence.value == "medium":
                conf_val = 0.75
            elif lp_resp.confidence.value == "low":
                conf_val = 0.50
            else:
                conf_val = 0.0
        elif isinstance(lp_resp.confidence, (int, float)):
            conf_val = float(lp_resp.confidence)

        cls_val = lp_resp.classification.value if hasattr(lp_resp.classification, "value") else str(lp_resp.classification)
        label_val = getattr(lp_resp, "display_label", None) or getattr(lp_resp, "classification_label", None) or "Developing"
        reasons_list = getattr(lp_resp, "reasons", []) or []
        rationale_val = " ".join(reasons_list) if reasons_list else (getattr(lp_resp, "rationale", None) or "Diagnostic grounded in evaluated attempt patterns.")

        learner_diagnostic = LearnerClassificationReport(
            classification=cls_val,
            classification_label=label_val,
            confidence=conf_val,
            rationale=rationale_val,
        )

    # Reuse Phase 35: Learning Gaps
    gaps_resp = detect_learning_gaps(db, student_user)
    learning_gaps = [g.model_dump() for g in gaps_resp.gaps]

    # Reuse Phase 36: Personalized Recommendations
    recs_resp = generate_recommendations(db, student_user)
    recommendations = [r.model_dump() for r in recs_resp.recommendations]

    # Reuse Phase 38: Faculty Interventions
    recommended_interventions: List[Dict[str, Any]] = []
    if auth_college_id:
        interventions_items = derive_student_interventions(
            db=db,
            student_user=student_user,
            perf=perf_for_cls,
            learner=lp_resp if eval_count > 0 else None,
            gaps=gaps_resp,
            recs=recs_resp,
        )
        recommended_interventions = [i.model_dump() for i in interventions_items]

    # Reuse Phase 39: Tracked History & Outcomes
    history_resp = get_student_intervention_history(db, current_user, student_id)
    history_items = history_resp.interventions
    if from_dt or to_dt:
        history_items = [
            item for item in history_items
            if (not from_dt or _parse_iso_date(item.created_at) >= from_dt)
            and (not to_dt or _parse_iso_date(item.created_at) <= to_dt)
        ]

    outcomes_resp: Optional[StudentInterventionOutcomesResponse] = None
    try:
        outcomes_resp = calculate_student_intervention_outcomes(db, current_user, student_id)
    except Exception:
        outcomes_resp = None

    report_meta = ReportMetadata(
        report_type="STUDENT_360_ACADEMIC_REPORT",
        generated_at=datetime.now(timezone.utc).isoformat(),
        reporting_period=period_label,
        from_date=from_date,
        to_date=to_date,
        data_sufficiency=data_sufficiency,
        evaluation_count=eval_count,
    )

    return StudentAcademicReportResponse(
        report_metadata=report_meta,
        student_identity=academic_identity,
        performance_summary=performance_summary,
        learner_classification=learner_diagnostic,
        learning_gaps=learning_gaps,
        personalized_recommendations=recommendations,
        faculty_interventions=recommended_interventions,
        intervention_history=history_items,
        intervention_outcomes=outcomes_resp,
    )


# ---------------------------------------------------------------------------
# 2. Generate Institution Cohort Academic Report
# ---------------------------------------------------------------------------

def generate_cohort_academic_report(
    db: Session,
    current_user: User,
    branch: Optional[str] = None,
    semester: Optional[int] = None,
    section: Optional[str] = None,
    classification: Optional[str] = None,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
) -> CohortAcademicReportResponse:
    """
    Generate an institution-scoped cohort intelligence report aggregating Phases 33–39.
    Enforces institution isolation and filters.
    """
    auth_college_id = _get_authorized_college_id(current_user)

    inst_name = "Institution"
    if auth_college_id:
        inst = db.get(Institution, auth_college_id)
        if inst:
            inst_name = inst.name

    # Date parsing
    from_dt = _parse_iso_date(from_date)
    to_dt = _parse_iso_date(to_date)
    period_label = (
        f"{from_date or 'Beginning'} to {to_date or 'Present'}"
        if (from_date or to_date)
        else "All available historical data"
    )

    # 1. Fetch institution students
    if current_user.role == UserRole.TEACHER:
        assigned_student_ids = get_teacher_assigned_student_ids(db, current_user)
        if not assigned_student_ids:
            all_students = []
        else:
            college_students = list_students_by_college(db, auth_college_id) if auth_college_id else []
            all_students = [s for s in college_students if s.id in assigned_student_ids]
    else:
        all_students = list_students_by_college(db, auth_college_id) if auth_college_id else []

    # 2. Filter students by branch, semester, section
    filtered_students = []
    for s in all_students:
        sp = getattr(s, "student_profile", None)
        if branch and sp and sp.branch and sp.branch.upper() != branch.upper():
            continue
        if semester and sp and sp.semester and sp.semester != semester:
            continue
        if section and sp and sp.section and sp.section.upper() != section.upper():
            continue
        filtered_students.append(s)

    # 3. Aggregate student intelligence across cohort
    learner_distribution: Dict[str, int] = {
        "needs_improvement": 0,
        "developing": 0,
        "good": 0,
        "high_performing": 0,
        "insufficient_data": 0,
    }
    trajectory_distribution: Dict[str, int] = {
        "improving": 0,
        "stable": 0,
        "declining": 0,
        "insufficient_data": 0,
    }
    gap_frequencies: Dict[str, Dict[str, Any]] = {}
    students_needing_attention: List[Dict[str, Any]] = []
    high_performing_students: List[Dict[str, Any]] = []

    sufficient_count = 0
    insufficient_count = 0
    total_evaluations = 0

    cohort_matching_students = []

    for s in filtered_students:
        attempts = get_attempts_for_student(db, s.id)
        filtered_attempts = _filter_attempts_by_date(attempts, from_dt, to_dt)
        eval_count = len(filtered_attempts)
        total_evaluations += eval_count

        sp = getattr(s, "student_profile", None)
        usn = sp.usn if sp and sp.usn else "N/A"
        s_branch = sp.branch if sp else None
        s_sem = sp.semester if sp else None
        s_sec = sp.section if sp else None

        if eval_count < 2:
            cls_key = "insufficient_data"
            trend_key = "insufficient_data"
            insufficient_count += 1
            overall_score = None
        else:
            sufficient_count += 1
            scores = [a.score_percentage for a in filtered_attempts if a.score_percentage is not None]
            overall_score = round(sum(scores) / len(scores), 1) if scores else None
            trend_key, _ = _compute_trend(scores)

            if overall_score is not None:
                if overall_score >= 80.0:
                    cls_key = "high_performing"
                elif overall_score >= 65.0:
                    cls_key = "good"
                elif overall_score >= 50.0:
                    cls_key = "developing"
                else:
                    cls_key = "needs_improvement"
            else:
                cls_key = "insufficient_data"

        # Classification filter check
        if classification and cls_key.upper() != classification.upper():
            continue

        cohort_matching_students.append(s)
        learner_distribution[cls_key] = learner_distribution.get(cls_key, 0) + 1
        trajectory_distribution[trend_key] = trajectory_distribution.get(trend_key, 0) + 1

        # Gaps aggregation
        gaps_resp = detect_learning_gaps(db, s)
        for g in gaps_resp.gaps:
            topic = g.topic
            if topic not in gap_frequencies:
                gap_frequencies[topic] = {
                    "topic": topic,
                    "gap_type": g.gap_type.value if hasattr(g.gap_type, "value") else str(g.gap_type),
                    "severity": g.severity.value if hasattr(g.severity, "value") else str(g.severity),
                    "affected_students_count": 0,
                    "recommended_action": g.recommendation_action,
                }
            gap_frequencies[topic]["affected_students_count"] += 1

        # Attention list candidate
        if cls_key == "needs_improvement" or trend_key == "declining":
            students_needing_attention.append({
                "student_id": str(s.id),
                "full_name": s.full_name or "Student",
                "usn": usn,
                "branch": s_branch,
                "semester": s_sem,
                "section": s_sec,
                "overall_score": overall_score,
                "trend": trend_key,
                "primary_attention_reason": (
                    "Performance trajectory indicates score decline across recent evaluations."
                    if trend_key == "declining"
                    else "Diagnostic assessment indicates foundational concept reinforcement needed."
                ),
            })

        # High performing list candidate
        if cls_key == "high_performing" and overall_score is not None and overall_score >= 75.0:
            high_performing_students.append({
                "student_id": str(s.id),
                "full_name": s.full_name or "Student",
                "usn": usn,
                "branch": s_branch,
                "semester": s_sem,
                "section": s_sec,
                "overall_score": overall_score,
                "trend": trend_key,
                "enrichment_opportunity": "Consistently strong performance; candidate for peer mentoring or advanced projects.",
            })

    # Common learning gaps sorted by frequency
    common_learning_gaps = sorted(
        gap_frequencies.values(),
        key=lambda x: x["affected_students_count"],
        reverse=True,
    )[:10]

    # Intervention statistics for cohort
    int_history = get_institution_intervention_history(
        db, current_user, branch=branch, semester=semester, start_date=from_date, end_date=to_date
    )
    all_tracked = int_history.interventions

    active_count = sum(1 for i in all_tracked if i.status in ["RECOMMENDED", "ACKNOWLEDGED", "IN_PROGRESS"])
    completed_count = sum(1 for i in all_tracked if i.status == "COMPLETED")
    dismissed_count = sum(1 for i in all_tracked if i.status == "DISMISSED")

    intervention_stats = {
        "total_recorded_interventions": len(all_tracked),
        "active_in_flight": active_count,
        "completed": completed_count,
        "dismissed": dismissed_count,
    }

    # Aggregate outcome metrics from completed interventions across the cohort
    outcome_summary: Dict[str, Any] = {
        "total_evaluated_interventions": 0,
        "improved_count": 0,
        "stable_count": 0,
        "declined_count": 0,
        "insufficient_data_count": 0,
        "average_score_delta": None,
    }

    deltas: List[float] = []
    for s in cohort_matching_students[:50]:  # sample active student outcomes for aggregate
        try:
            outc = calculate_student_intervention_outcomes(db, current_user, s.id)
            outcome_summary["total_evaluated_interventions"] += outc.completed_intervention_count
            outcome_summary["improved_count"] += outc.improved_count
            outcome_summary["stable_count"] += outc.stable_count
            outcome_summary["declined_count"] += outc.declined_count
            outcome_summary["insufficient_data_count"] += outc.insufficient_data_count
            if outc.average_delta is not None:
                deltas.append(outc.average_delta)
        except Exception:
            continue

    if deltas:
        outcome_summary["average_score_delta"] = round(sum(deltas) / len(deltas), 1)

    total_cohort = len(cohort_matching_students)
    data_sufficiency = "sufficient" if sufficient_count > insufficient_count else "moderate" if total_cohort > 0 else "insufficient"

    report_meta = ReportMetadata(
        report_type="COHORT_ACADEMIC_REPORT",
        generated_at=datetime.now(timezone.utc).isoformat(),
        reporting_period=period_label,
        from_date=from_date,
        to_date=to_date,
        data_sufficiency=data_sufficiency,
        evaluation_count=total_evaluations,
    )

    filters_applied = {
        "branch": branch,
        "semester": semester,
        "section": section,
        "classification": classification,
        "from_date": from_date,
        "to_date": to_date,
    }

    return CohortAcademicReportResponse(
        report_metadata=report_meta,
        institution_id=str(auth_college_id) if auth_college_id else "SUPER_ADMIN",
        institution_name=inst_name,
        filters_applied=filters_applied,
        cohort_summary={
            "total_students": total_cohort,
            "students_with_sufficient_data": sufficient_count,
            "students_with_insufficient_data": insufficient_count,
        },
        learner_distribution=learner_distribution,
        common_learning_gaps=common_learning_gaps,
        performance_trajectory_distribution=trajectory_distribution,
        intervention_statistics=intervention_stats,
        students_needing_attention=students_needing_attention[:15],
        high_performing_students=high_performing_students[:15],
        intervention_outcome_summary=outcome_summary,
    )


# ---------------------------------------------------------------------------
# 3. Export Handlers (JSON)
# ---------------------------------------------------------------------------

def export_student_academic_report(
    report: StudentAcademicReportResponse,
) -> Response:
    """Generate downloadable formatted JSON for a student 360° academic report."""
    safe_usn = _sanitize_filename(report.student_identity.usn or "student")
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"academic_report_{safe_usn}_{ts}.json"

    content_str = report.model_dump_json(indent=2)
    return Response(
        content=content_str,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-cache, no-store, must-revalidate",
        },
    )


def export_cohort_academic_report(
    report: CohortAcademicReportResponse,
) -> Response:
    """Generate downloadable formatted JSON for an institution cohort report."""
    safe_inst = _sanitize_filename(report.institution_name or "cohort")
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"cohort_report_{safe_inst}_{ts}.json"

    content_str = report.model_dump_json(indent=2)
    return Response(
        content=content_str,
        media_type="application/json",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-cache, no-store, must-revalidate",
        },
    )


# ---------------------------------------------------------------------------
# 4. Export Handlers (PDF — Phase 49)
# ---------------------------------------------------------------------------

def export_student_academic_report_pdf(
    report: StudentAcademicReportResponse,
) -> Response:
    """Generate downloadable formatted PDF for a student 360° academic report."""
    from app.api.teacher.pdf_report_service import build_student_academic_pdf

    safe_usn = _sanitize_filename(report.student_identity.usn or "student")
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"academic_report_{safe_usn}_{ts}.pdf"

    pdf_bytes = build_student_academic_pdf(report)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-cache, no-store, must-revalidate",
        },
    )


def export_cohort_academic_report_pdf(
    report: CohortAcademicReportResponse,
) -> Response:
    """Generate downloadable formatted PDF for an institution cohort report."""
    from app.api.teacher.pdf_report_service import build_cohort_academic_pdf

    safe_inst = _sanitize_filename(report.institution_name or "cohort")
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    filename = f"cohort_report_{safe_inst}_{ts}.pdf"

    pdf_bytes = build_cohort_academic_pdf(report)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-cache, no-store, must-revalidate",
        },
    )

