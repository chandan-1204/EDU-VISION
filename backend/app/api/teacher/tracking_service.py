"""
app/api/teacher/tracking_service.py
------------------------------------

Phase 39 — Faculty Intervention Tracking & Student Progress Loop Service Layer.

Provides lifecycle state management (RECOMMENDED -> ACKNOWLEDGED -> IN_PROGRESS -> COMPLETED/DISMISSED),
faculty academic notes persistence, institution-scoped intervention history,
and non-causal empirical progress evaluation for completed interventions.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.api.academic.assignment_service import (
    get_teacher_assigned_student_ids,
    verify_teacher_student_access,
)
from app.api.student.services import get_student_by_user_id
from app.api.students.performance_service import get_attempts_for_student
from app.api.teacher.service import _get_authorized_college_id
from app.core.roles import UserRole
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.faculty_intervention import FacultyIntervention
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User
from app.database.schemas.faculty_intervention import (
    CreateInterventionRequest,
    FacultyTrackingKpisResponse,
    InstitutionInterventionHistoryResponse,
    InterventionOutcomeItem,
    InterventionSeverityEnum,
    InterventionStatusEnum,
    InterventionTypeEnum,
    StudentInterventionHistoryResponse,
    StudentInterventionOutcomesResponse,
    TrackedInterventionItem,
    UpdateInterventionRequest,
)

# ---------------------------------------------------------------------------
# Valid Status Transition Rules
# ---------------------------------------------------------------------------

VALID_TRANSITIONS: Dict[str, set[str]] = {
    InterventionStatusEnum.RECOMMENDED.value: {
        InterventionStatusEnum.ACKNOWLEDGED.value,
        InterventionStatusEnum.IN_PROGRESS.value,
        InterventionStatusEnum.DISMISSED.value,
    },
    InterventionStatusEnum.ACKNOWLEDGED.value: {
        InterventionStatusEnum.IN_PROGRESS.value,
        InterventionStatusEnum.COMPLETED.value,
        InterventionStatusEnum.DISMISSED.value,
    },
    InterventionStatusEnum.IN_PROGRESS.value: {
        InterventionStatusEnum.COMPLETED.value,
        InterventionStatusEnum.DISMISSED.value,
    },
    InterventionStatusEnum.COMPLETED.value: set(),  # Terminal
    InterventionStatusEnum.DISMISSED.value: set(),  # Terminal
}


# ---------------------------------------------------------------------------
# Helpers: Model to Schema Serialization
# ---------------------------------------------------------------------------

def _load_users_map(db: Session, user_ids: set[uuid.UUID]) -> Dict[uuid.UUID, User]:
    """Batch-load users (with student_profile) to avoid N+1 db.get calls."""
    clean_ids = {uid for uid in user_ids if uid is not None}
    if not clean_ids:
        return {}
    stmt = (
        select(User)
        .options(joinedload(User.student_profile))
        .where(User.id.in_(clean_ids))
    )
    rows = db.execute(stmt).scalars().all()
    return {u.id: u for u in rows if isinstance(u, User) and getattr(u, "id", None) is not None}


def _to_tracked_item(
    db: Session,
    item: FacultyIntervention,
    student_user: Optional[User] = None,
    user_map: Optional[Dict[uuid.UUID, User]] = None,
) -> TrackedInterventionItem:
    """Convert a FacultyIntervention DB row to TrackedInterventionItem schema."""
    if student_user is None:
        if user_map is not None and item.student_id in user_map:
            student_user = user_map[item.student_id]
        else:
            student_user = db.get(User, item.student_id)

    student_name = "Student"
    if student_user and hasattr(student_user, "full_name") and isinstance(student_user.full_name, str):
        student_name = student_user.full_name
    sp = getattr(student_user, "student_profile", None) if student_user else None
    usn = sp.usn if sp and hasattr(sp, "usn") and isinstance(sp.usn, str) and sp.usn else "N/A"
    branch = sp.branch if sp and hasattr(sp, "branch") and isinstance(sp.branch, str) else None
    sem = sp.semester if sp and hasattr(sp, "semester") and isinstance(sp.semester, int) else None
    sec = sp.section if sp and hasattr(sp, "section") and isinstance(sp.section, str) else None

    creator_name = None
    if item.created_by:
        creator_user = user_map.get(item.created_by) if user_map is not None else None
        if creator_user is None and (user_map is None or item.created_by not in user_map):
            creator_user = db.get(User, item.created_by)
        if creator_user and hasattr(creator_user, "full_name") and isinstance(creator_user.full_name, str):
            creator_name = creator_user.full_name

    return TrackedInterventionItem(
        id=str(item.id),
        student_id=str(item.student_id),
        student_name=student_name,
        usn=usn,
        branch=branch,
        semester=sem,
        section=sec,
        college_id=str(item.college_id) if item.college_id else None,
        created_by=str(item.created_by) if item.created_by else None,
        created_by_name=creator_name,
        intervention_type=item.intervention_type,
        severity=item.severity,
        priority=item.priority,
        topic=item.topic,
        reason=item.reason,
        evidence=[item.evidence] if isinstance(item.evidence, str) else (item.evidence or []),
        recommended_action=item.recommended_action,
        expected_outcome=item.expected_outcome,
        status=item.status,
        faculty_note=item.faculty_note,
        created_at=item.created_at.isoformat() if item.created_at else datetime.now(timezone.utc).isoformat(),
        acknowledged_at=item.acknowledged_at.isoformat() if item.acknowledged_at else None,
        completed_at=item.completed_at.isoformat() if item.completed_at else None,
        updated_at=item.updated_at.isoformat() if item.updated_at else None,
    )


# ---------------------------------------------------------------------------
# 1. Create / Record a Faculty Intervention
# ---------------------------------------------------------------------------

def create_faculty_intervention(
    db: Session,
    current_user: User,
    student_id: uuid.UUID,
    req: CreateInterventionRequest,
) -> TrackedInterventionItem:
    """
    Persist an academic intervention for a student belonging to the teacher's institution.
    Enforces institution scoping and prevents duplicate active interventions for the
    same student + intervention type + topic.
    """
    student_user = get_student_by_user_id(db, student_id)
    if not student_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with ID '{student_id}' not found.",
        )

    # Strictly enforce institution boundary and granular teacher assignment scope
    verify_teacher_student_access(
        db=db,
        current_user=current_user,
        student_user_id=student_user.id,
        student_college_id=student_user.college_id,
    )
    auth_college_id = current_user.college_id if current_user.role != UserRole.SUPER_ADMIN else student_user.college_id

    # Duplicate active intervention check
    active_statuses = [
        InterventionStatusEnum.RECOMMENDED.value,
        InterventionStatusEnum.ACKNOWLEDGED.value,
        InterventionStatusEnum.IN_PROGRESS.value,
    ]
    topic_query = req.topic.strip().lower() if req.topic else ""
    existing_query = select(FacultyIntervention).where(
        FacultyIntervention.student_id == student_id,
        FacultyIntervention.intervention_type == req.intervention_type,
        FacultyIntervention.status.in_(active_statuses),
    )
    existing_list = db.execute(existing_query).scalars().all()
    for existing in existing_list:
        existing_top = (existing.topic or "").strip().lower()
        if existing_top == topic_query:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=(
                    f"An active intervention of type '{req.intervention_type}' "
                    f"for topic '{req.topic or 'General'}' already exists."
                ),
            )

    init_status = req.status or InterventionStatusEnum.RECOMMENDED.value
    now = datetime.now(timezone.utc)
    ack_at = now if init_status in (InterventionStatusEnum.ACKNOWLEDGED.value, InterventionStatusEnum.IN_PROGRESS.value) else None
    comp_at = now if init_status == InterventionStatusEnum.COMPLETED.value else None

    intervention = FacultyIntervention(
        id=uuid.uuid4(),
        student_id=student_user.id,
        college_id=student_user.college_id or auth_college_id,
        created_by=current_user.id,
        intervention_type=req.intervention_type,
        severity=req.severity,
        priority=req.priority,
        topic=req.topic,
        reason=req.reason,
        evidence=req.evidence or [],
        recommended_action=req.recommended_action,
        expected_outcome=req.expected_outcome,
        status=init_status,
        faculty_note=req.faculty_note,
        created_at=now,
        acknowledged_at=ack_at,
        completed_at=comp_at,
    )

    db.add(intervention)
    db.commit()
    db.refresh(intervention)

    return _to_tracked_item(db, intervention, student_user)


# ---------------------------------------------------------------------------
# 2. Update Lifecycle Status & Faculty Notes
# ---------------------------------------------------------------------------

def update_faculty_intervention(
    db: Session,
    current_user: User,
    intervention_id: uuid.UUID,
    req: UpdateInterventionRequest,
) -> TrackedInterventionItem:
    """
    Update the lifecycle status and/or faculty notes of a recorded intervention.
    Enforces strict institution isolation and valid state transitions.
    """
    intervention = db.get(FacultyIntervention, intervention_id)
    if not intervention:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Intervention with ID '{intervention_id}' not found.",
        )

    # Strictly enforce institution boundary and granular teacher assignment scope
    verify_teacher_student_access(
        db=db,
        current_user=current_user,
        student_user_id=intervention.student_id,
        student_college_id=intervention.college_id,
    )

    now = datetime.now(timezone.utc)

    # Validate state transition if status change requested
    if req.status is not None and req.status != intervention.status:
        current_status = intervention.status
        target_status = req.status
        allowed_transitions = VALID_TRANSITIONS.get(current_status, set())

        if target_status not in allowed_transitions:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"Invalid status transition from '{current_status}' to '{target_status}'. "
                    f"Allowed transitions: {list(allowed_transitions) if allowed_transitions else 'None (Terminal state)'}."
                ),
            )

        intervention.status = target_status

        if target_status == InterventionStatusEnum.ACKNOWLEDGED.value and not intervention.acknowledged_at:
            intervention.acknowledged_at = now
        elif target_status == InterventionStatusEnum.COMPLETED.value:
            intervention.completed_at = now

    # Update faculty note if provided
    if req.faculty_note is not None:
        intervention.faculty_note = req.faculty_note

    intervention.updated_at = now
    db.commit()
    db.refresh(intervention)

    return _to_tracked_item(db, intervention)


# ---------------------------------------------------------------------------
# 3. Retrieve Individual Student Intervention History
# ---------------------------------------------------------------------------

def get_student_intervention_history(
    db: Session,
    current_user: User,
    student_id: uuid.UUID,
) -> StudentInterventionHistoryResponse:
    """
    Retrieve the chronological persistent intervention history for an individual student.
    Enforces institution boundary.
    """
    student_user = get_student_by_user_id(db, student_id)
    if not student_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with ID '{student_id}' not found.",
        )

    verify_teacher_student_access(
        db=db,
        current_user=current_user,
        student_user_id=student_user.id,
        student_college_id=student_user.college_id,
    )

    query = (
        select(FacultyIntervention)
        .where(FacultyIntervention.student_id == student_id)
        .order_by(FacultyIntervention.created_at.desc())
    )
    items = db.execute(query).scalars().all()

    active_count = sum(
        1 for i in items
        if i.status in (
            InterventionStatusEnum.RECOMMENDED.value,
            InterventionStatusEnum.ACKNOWLEDGED.value,
            InterventionStatusEnum.IN_PROGRESS.value,
        )
    )
    completed_count = sum(1 for i in items if i.status == InterventionStatusEnum.COMPLETED.value)
    dismissed_count = sum(1 for i in items if i.status == InterventionStatusEnum.DISMISSED.value)

    sp = getattr(student_user, "student_profile", None)
    usn = sp.usn if sp and sp.usn else "N/A"

    creator_ids = {item.created_by for item in items if item.created_by}
    user_map = _load_users_map(db, creator_ids) if creator_ids else {}

    return StudentInterventionHistoryResponse(
        student_id=str(student_user.id),
        full_name=student_user.full_name or "Student",
        usn=usn,
        total_interventions=len(items),
        active_count=active_count,
        completed_count=completed_count,
        dismissed_count=dismissed_count,
        interventions=[_to_tracked_item(db, item, student_user, user_map=user_map) for item in items],
    )


# ---------------------------------------------------------------------------
# 4. Retrieve Institution Cohort Intervention History with Filters
# ---------------------------------------------------------------------------

def get_institution_intervention_history(
    db: Session,
    current_user: User,
    status: Optional[str] = None,
    intervention_type: Optional[str] = None,
    severity: Optional[str] = None,
    branch: Optional[str] = None,
    semester: Optional[int] = None,
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    search: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> InstitutionInterventionHistoryResponse:
    """
    Retrieve filterable intervention history across all students in the teacher's institution.
    """
    query = (
        select(FacultyIntervention)
        .join(User, FacultyIntervention.student_id == User.id)
        .outerjoin(StudentProfile, User.id == StudentProfile.user_id)
    )

    if current_user.role == UserRole.TEACHER:
        auth_college_id = _get_authorized_college_id(current_user)
        inst_id_str = str(auth_college_id)
        assigned_student_ids = get_teacher_assigned_student_ids(db, current_user)
        if not assigned_student_ids:
            return InstitutionInterventionHistoryResponse(
                institution_id=inst_id_str,
                total_count=0,
                filtered_count=0,
                interventions=[],
            )
        query = query.where(
            FacultyIntervention.college_id == auth_college_id,
            FacultyIntervention.student_id.in_(assigned_student_ids),
        )
    elif current_user.role != UserRole.SUPER_ADMIN:
        auth_college_id = _get_authorized_college_id(current_user)
        query = query.where(FacultyIntervention.college_id == auth_college_id)
        inst_id_str = str(auth_college_id)
    else:
        inst_id_str = None

    if status:
        query = query.where(FacultyIntervention.status == status)
    if intervention_type:
        query = query.where(FacultyIntervention.intervention_type == intervention_type)
    if severity:
        query = query.where(FacultyIntervention.severity == severity)
    if branch:
        query = query.where(StudentProfile.branch == branch)
    if semester:
        query = query.where(StudentProfile.semester == semester)
    if start_date:
        try:
            sd = datetime.fromisoformat(start_date)
            query = query.where(FacultyIntervention.created_at >= sd)
        except ValueError:
            pass
    if end_date:
        try:
            ed = datetime.fromisoformat(end_date)
            query = query.where(FacultyIntervention.created_at <= ed)
        except ValueError:
            pass
    if search:
        search_pattern = f"%{search.strip()}%"
        query = query.where(
            or_(
                User.full_name.ilike(search_pattern),
                StudentProfile.usn.ilike(search_pattern),
                FacultyIntervention.topic.ilike(search_pattern),
            )
        )

    # Order by creation date descending
    query = query.order_by(FacultyIntervention.created_at.desc())

    all_results = db.execute(query).scalars().all()
    total_count = len(all_results)
    paged_results = all_results[offset : offset + limit]

    batch_user_ids: set[uuid.UUID] = set()
    for item in paged_results:
        if item.student_id:
            batch_user_ids.add(item.student_id)
        if item.created_by:
            batch_user_ids.add(item.created_by)
    user_map = _load_users_map(db, batch_user_ids) if batch_user_ids else {}

    return InstitutionInterventionHistoryResponse(
        institution_id=inst_id_str,
        total_count=total_count,
        filtered_count=total_count,
        interventions=[_to_tracked_item(db, item, user_map=user_map) for item in paged_results],
    )


# ---------------------------------------------------------------------------
# 5. Outcome Evaluation & Student Progress Loop (Non-Causal)
# ---------------------------------------------------------------------------

def calculate_student_intervention_outcomes(
    db: Session,
    current_user: User,
    student_id: uuid.UUID,
) -> StudentInterventionOutcomesResponse:
    """
    Perform non-causal empirical progress evaluation for all COMPLETED interventions.
    Compares student performance before vs after each intervention.
    Explicitly handles insufficient data without producing artificial zeros.
    """
    student_user = get_student_by_user_id(db, student_id)
    if not student_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Student with ID '{student_id}' not found.",
        )

    # Institution and teacher assignment scope check
    verify_teacher_student_access(
        db=db,
        current_user=current_user,
        student_user_id=student_user.id,
        student_college_id=student_user.college_id,
    )

    sp = getattr(student_user, "student_profile", None)
    usn = sp.usn if sp and sp.usn else "N/A"

    # Fetch completed interventions
    comp_query = (
        select(FacultyIntervention)
        .where(
            FacultyIntervention.student_id == student_id,
            FacultyIntervention.status == InterventionStatusEnum.COMPLETED.value,
        )
        .order_by(FacultyIntervention.completed_at.asc(), FacultyIntervention.created_at.asc())
    )
    completed_interventions = db.execute(comp_query).scalars().all()

    # Fetch evaluation attempts
    attempts = get_attempts_for_student(db, student_id)

    outcome_items: List[InterventionOutcomeItem] = []
    valid_deltas: List[float] = []
    valid_befores: List[float] = []
    valid_afters: List[float] = []

    for interv in completed_interventions:
        # Partition attempts before and after intervention
        cutoff = interv.created_at
        before_attempts = [a for a in attempts if a.submitted_at and a.submitted_at <= cutoff]
        after_attempts = [a for a in attempts if a.submitted_at and a.submitted_at > cutoff]

        # If completed_at is distinct, also ensure attempts after completed_at qualify
        if not after_attempts and interv.completed_at:
            after_attempts = [a for a in attempts if a.submitted_at and a.submitted_at >= interv.completed_at]

        # Insufficient post-intervention data check
        if len(after_attempts) == 0:
            avg_before = (
                round(sum(a.score_percentage for a in before_attempts) / len(before_attempts), 2)
                if before_attempts
                else None
            )
            outcome_items.append(
                InterventionOutcomeItem(
                    intervention_id=str(interv.id),
                    intervention_type=interv.intervention_type,
                    topic=interv.topic,
                    severity=interv.severity,
                    status=interv.status,
                    completed_at=interv.completed_at.isoformat() if interv.completed_at else None,
                    attempts_before_count=len(before_attempts),
                    attempts_after_count=0,
                    baseline_evaluations_count=len(before_attempts),
                    followup_evaluations_count=0,
                    average_score_before=avg_before,
                    average_score_after=None,
                    score_delta=None,
                    percentage_point_delta=None,
                    days_between_baseline_and_followup=None,
                    evidence_quality="INSUFFICIENT",
                    comparison_non_target_delta=None,
                    outcome_category="INSUFFICIENT_DATA",
                    trajectory_change=None,
                    topic_score_before=None,
                    topic_score_after=None,
                    topic_delta=None,
                    explanation="Insufficient post-intervention evaluations recorded to evaluate observational progress.",
                    causal_disclaimer="Observed change following intervention — observational; does not establish causation.",
                    methodology_note="Observational pre/post comparison. External factors such as curriculum progression, student self-study, and general practice are not controlled.",
                )
            )
            continue

        avg_before = (
            round(sum(a.score_percentage for a in before_attempts) / len(before_attempts), 2)
            if before_attempts
            else None
        )
        avg_after = round(sum(a.score_percentage for a in after_attempts) / len(after_attempts), 2)

        # Elapsed days calculation
        days_elapsed: Optional[int] = None
        if before_attempts and after_attempts:
            last_baseline_dt = max(a.submitted_at for a in before_attempts if a.submitted_at)
            first_followup_dt = min(a.submitted_at for a in after_attempts if a.submitted_at)
            if last_baseline_dt and first_followup_dt:
                days_elapsed = max(0, (first_followup_dt - last_baseline_dt).days)

        # Evidence quality classification
        if not before_attempts or not after_attempts:
            ev_quality = "INSUFFICIENT"
        elif len(before_attempts) >= 2 and len(after_attempts) >= 2:
            ev_quality = "HIGH"
        elif len(before_attempts) >= 2 or len(after_attempts) >= 2:
            ev_quality = "MODERATE"
        else:
            ev_quality = "LIMITED"

        if avg_before is not None:
            delta = round(avg_after - avg_before, 2)
            valid_deltas.append(delta)
            valid_befores.append(avg_before)
            valid_afters.append(avg_after)

            if delta >= 3.0:
                category = "IMPROVED"
                explanation = (
                    f"Observed change: Student score changed from {avg_before}% to {avg_after}% "
                    f"(+{delta} percentage points) across evaluations following the intervention. "
                    "Observational result; does not establish causation."
                )
                traj = "Improving"
            elif -3.0 <= delta < 3.0:
                category = "STABLE"
                sign = "+" if delta >= 0 else ""
                explanation = (
                    f"Observed change: Student score remained stable around {avg_after}% "
                    f"({sign}{delta} percentage points) across evaluations following the intervention. "
                    "Observational result; does not establish causation."
                )
                traj = "Stable"
            else:
                category = "DECLINED"
                explanation = (
                    f"Observed change: Student score changed from {avg_before}% to {avg_after}% "
                    f"({delta} percentage points) across evaluations following the intervention. "
                    "Observational result; does not establish causation."
                )
                traj = "Declining"
        else:
            delta = None
            category = "INSUFFICIENT_DATA"
            explanation = "No baseline evaluations submitted prior to intervention. Observational baseline unavailable."
            traj = None

        # Topic specific analysis & comparative non-target evidence
        t_before: Optional[float] = None
        t_after: Optional[float] = None
        t_delta: Optional[float] = None
        non_target_delta: Optional[float] = None

        if interv.topic:
            top_query = interv.topic.strip().lower()
            topic_bef = [a for a in before_attempts if a.topic and top_query in a.topic.lower()]
            topic_aft = [a for a in after_attempts if a.topic and top_query in a.topic.lower()]
            if topic_bef and topic_aft:
                t_before = round(sum(a.score_percentage for a in topic_bef) / len(topic_bef), 2)
                t_after = round(sum(a.score_percentage for a in topic_aft) / len(topic_aft), 2)
                t_delta = round(t_after - t_before, 2)

            # Reference comparison: non-target topics
            non_top_bef = [a for a in before_attempts if a.topic and top_query not in a.topic.lower()]
            non_top_aft = [a for a in after_attempts if a.topic and top_query not in a.topic.lower()]
            if non_top_bef and non_top_aft:
                nt_before = sum(a.score_percentage for a in non_top_bef) / len(non_top_bef)
                nt_after = sum(a.score_percentage for a in non_top_aft) / len(non_top_aft)
                non_target_delta = round(nt_after - nt_before, 2)

        outcome_items.append(
            InterventionOutcomeItem(
                intervention_id=str(interv.id),
                intervention_type=interv.intervention_type,
                topic=interv.topic,
                severity=interv.severity,
                status=interv.status,
                completed_at=interv.completed_at.isoformat() if interv.completed_at else None,
                attempts_before_count=len(before_attempts),
                attempts_after_count=len(after_attempts),
                baseline_evaluations_count=len(before_attempts),
                followup_evaluations_count=len(after_attempts),
                average_score_before=avg_before,
                average_score_after=avg_after,
                score_delta=delta,
                percentage_point_delta=delta,
                days_between_baseline_and_followup=days_elapsed,
                evidence_quality=ev_quality,
                comparison_non_target_delta=non_target_delta,
                outcome_category=category,
                trajectory_change=traj,
                topic_score_before=t_before,
                topic_score_after=t_after,
                topic_delta=t_delta,
                explanation=explanation,
                causal_disclaimer="Observed change following intervention — observational; does not establish causation.",
                methodology_note="Observational pre/post comparison. External factors such as curriculum progression, student self-study, and general practice are not controlled.",
            )
        )

    improved_cnt = sum(1 for o in outcome_items if o.outcome_category == "IMPROVED")
    stable_cnt = sum(1 for o in outcome_items if o.outcome_category == "STABLE")
    declined_cnt = sum(1 for o in outcome_items if o.outcome_category == "DECLINED")
    insufficient_cnt = sum(1 for o in outcome_items if o.outcome_category == "INSUFFICIENT_DATA")

    if valid_deltas:
        avg_b = round(sum(valid_befores) / len(valid_befores), 2)
        avg_a = round(sum(valid_afters) / len(valid_afters), 2)
        avg_d = round(sum(valid_deltas) / len(valid_deltas), 2)
        confidence = "HIGH" if len(valid_deltas) >= 2 else "MEDIUM"
        data_suff = "sufficient"
        overall_ev = "HIGH" if any(o.evidence_quality == "HIGH" for o in outcome_items) else "MODERATE"
    else:
        avg_b = None
        avg_a = None
        avg_d = None
        confidence = "INSUFFICIENT_DATA"
        data_suff = "insufficient"
        overall_ev = "INSUFFICIENT"

    return StudentInterventionOutcomesResponse(
        student_id=str(student_user.id),
        full_name=student_user.full_name or "Student",
        usn=usn,
        completed_intervention_count=len(completed_interventions),
        improved_count=improved_cnt,
        stable_count=stable_cnt,
        declined_count=declined_cnt,
        insufficient_data_count=insufficient_cnt,
        average_score_before=avg_b,
        average_score_after=avg_a,
        average_delta=avg_d,
        outcome_confidence=confidence,
        overall_evidence_quality=overall_ev,
        data_sufficiency=data_suff,
        causal_disclaimer="Observed change following intervention — observational; does not establish causation.",
        methodology_note="Observational pre/post comparison. External factors such as curriculum progression, student self-study, and general practice are not controlled.",
        outcomes=outcome_items,
        evaluated_at=datetime.now(timezone.utc).isoformat(),
    )


# ---------------------------------------------------------------------------
# 6. Faculty Dashboard Tracking KPIs
# ---------------------------------------------------------------------------

def get_faculty_tracking_kpis(
    db: Session,
    current_user: User,
) -> FacultyTrackingKpisResponse:
    """
    Calculate institution-scoped intervention tracking KPIs for the faculty dashboard.
    """
    query = select(FacultyIntervention)
    if current_user.role == UserRole.TEACHER:
        auth_college_id = _get_authorized_college_id(current_user)
        assigned_student_ids = get_teacher_assigned_student_ids(db, current_user)
        if not assigned_student_ids:
            return FacultyTrackingKpisResponse(
                active_interventions_count=0,
                completed_count=0,
                students_improved_count=0,
                students_requiring_followup_count=0,
                insufficient_followup_count=0,
            )
        query = query.where(
            FacultyIntervention.college_id == auth_college_id,
            FacultyIntervention.student_id.in_(assigned_student_ids),
        )
    elif current_user.role != UserRole.SUPER_ADMIN:
        auth_college_id = _get_authorized_college_id(current_user)
        query = query.where(FacultyIntervention.college_id == auth_college_id)

    all_interventions = db.execute(query).scalars().all()

    active_statuses = (
        InterventionStatusEnum.RECOMMENDED.value,
        InterventionStatusEnum.ACKNOWLEDGED.value,
        InterventionStatusEnum.IN_PROGRESS.value,
    )
    active_count = sum(1 for i in all_interventions if i.status in active_statuses)
    completed_interventions = [i for i in all_interventions if i.status == InterventionStatusEnum.COMPLETED.value]
    completed_count = len(completed_interventions)

    # Calculate improvement across completed interventions
    students_evaluated: set[uuid.UUID] = set()
    improved_students: set[uuid.UUID] = set()
    followup_students: set[uuid.UUID] = set()
    insufficient_followup_count = 0

    for interv in completed_interventions:
        sid = interv.student_id
        if sid in students_evaluated:
            continue
        students_evaluated.add(sid)

        attempts = get_attempts_for_student(db, sid)
        cutoff = interv.created_at
        bef = [a for a in attempts if a.submitted_at and a.submitted_at <= cutoff]
        aft = [a for a in attempts if a.submitted_at and a.submitted_at > cutoff]

        if not aft:
            insufficient_followup_count += 1
            continue

        if bef and aft:
            b_avg = sum(a.score_percentage for a in bef) / len(bef)
            a_avg = sum(a.score_percentage for a in aft) / len(aft)
            if (a_avg - b_avg) >= 3.0:
                improved_students.add(sid)
            elif (a_avg - b_avg) < -3.0:
                followup_students.add(sid)

    # Also add students with critical/high active interventions to follow-up count
    for interv in all_interventions:
        if interv.status in active_statuses and interv.severity in (InterventionSeverityEnum.CRITICAL.value, InterventionSeverityEnum.HIGH.value):
            followup_students.add(interv.student_id)

    return FacultyTrackingKpisResponse(
        active_interventions_count=active_count,
        completed_count=completed_count,
        students_improved_count=len(improved_students),
        students_requiring_followup_count=len(followup_students),
        insufficient_followup_count=insufficient_followup_count,
    )
