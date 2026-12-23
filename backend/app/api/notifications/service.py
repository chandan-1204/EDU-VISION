"""
app/api/notifications/service.py
---------------------------------
Phase 42 — Notifications & Academic Alerts Service.

Provides:
- User-scoped notification querying and pagination
- Unread count calculation
- Mark-as-read and mark-all-read mutations
- Deterministic academic alert generation engine
- Intelligent deduplication across 24h windows
- Zero credential leakage
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import HTTPException, status
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.api.notifications.ws_manager import notification_ws_manager
from app.core.roles import AccountStatus, UserRole
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.faculty_intervention import FacultyIntervention
from app.database.models.notification import Notification
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User
from app.database.schemas.notification import (
    NotificationItem,
    NotificationSeverity,
    NotificationType,
)

logger = logging.getLogger(__name__)


def _to_schema_item(notif: Notification) -> NotificationItem:
    """Convert ORM Notification to Pydantic NotificationItem."""
    created_str = (
        notif.created_at.isoformat()
        if hasattr(notif.created_at, "isoformat")
        else str(notif.created_at)
    )
    read_str = (
        notif.read_at.isoformat()
        if notif.read_at and hasattr(notif.read_at, "isoformat")
        else str(notif.read_at) if notif.read_at else None
    )
    return NotificationItem(
        id=notif.id,
        user_id=notif.user_id,
        college_id=notif.college_id,
        notification_type=notif.notification_type,
        title=notif.title,
        message=notif.message,
        severity=notif.severity,
        is_read=notif.is_read,
        related_student_id=notif.related_student_id,
        related_intervention_id=notif.related_intervention_id,
        created_at=created_str,
        read_at=read_str,
    )


# ---------------------------------------------------------------------------
# Query & Read State APIs
# ---------------------------------------------------------------------------

def get_user_notifications(
    db: Session,
    current_user: User,
    unread_only: bool = False,
    notification_type: Optional[str] = None,
    severity: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
) -> List[NotificationItem]:
    """
    Return notifications belonging strictly to the authenticated user.
    Enforces user ownership and institution isolation.
    """
    # Trigger on-demand sync for latest intelligence alerts
    sync_alerts_for_user(db, current_user)

    stmt = select(Notification).where(Notification.user_id == current_user.id)

    # Scoping check for non-superadmin users
    if current_user.role != UserRole.SUPER_ADMIN and current_user.college_id is not None:
        stmt = stmt.where(
            or_(
                Notification.college_id == current_user.college_id,
                Notification.college_id.is_(None),
            )
        )

    if unread_only:
        stmt = stmt.where(Notification.is_read == False)  # noqa: E712

    if notification_type:
        stmt = stmt.where(func.lower(Notification.notification_type) == notification_type.strip().lower())

    if severity:
        stmt = stmt.where(func.lower(Notification.severity) == severity.strip().lower())

    stmt = stmt.order_by(Notification.created_at.desc()).limit(limit).offset(offset)
    records = list(db.execute(stmt).scalars().all())

    return [_to_schema_item(r) for r in records]


def get_unread_notification_count(
    db: Session,
    current_user: User,
) -> int:
    """
    Calculate total unread notification count for the authenticated user.
    """
    stmt = select(func.count(Notification.id)).where(
        Notification.user_id == current_user.id,
        Notification.is_read == False,  # noqa: E712
    )

    if current_user.role != UserRole.SUPER_ADMIN and current_user.college_id is not None:
        stmt = stmt.where(
            or_(
                Notification.college_id == current_user.college_id,
                Notification.college_id.is_(None),
            )
        )

    count = db.execute(stmt).scalar() or 0
    return int(count)


def mark_notification_as_read(
    db: Session,
    current_user: User,
    notification_id: uuid.UUID,
) -> NotificationItem:
    """
    Mark a notification as read.
    Enforces user ownership: cross-user modification is strictly rejected (403/404).
    """
    notif = db.get(Notification, notification_id)
    if not notif:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Notification with ID '{notification_id}' not found.",
        )

    if notif.user_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: cannot modify another user's notification.",
        )

    if current_user.role != UserRole.SUPER_ADMIN and current_user.college_id is not None:
        if notif.college_id is not None and notif.college_id != current_user.college_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: cross-institution access rejected.",
            )

    notif.is_read = True
    notif.read_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(notif)

    # Phase 47: Broadcast real-time unread count update
    try:
        count = get_unread_notification_count(db=db, current_user=current_user)
        notification_ws_manager.broadcast_sync(
            user_id=current_user.id,
            message={
                "type": "UNREAD_COUNT_SYNC",
                "unread_count": count,
            },
        )
    except Exception:
        pass

    return _to_schema_item(notif)


def mark_all_notifications_as_read(
    db: Session,
    current_user: User,
) -> int:
    """
    Mark all unread notifications for the current user as read.
    """
    now = datetime.now(timezone.utc)
    stmt = (
        update(Notification)
        .where(
            Notification.user_id == current_user.id,
            Notification.is_read == False,  # noqa: E712
        )
        .values(is_read=True, read_at=now)
    )

    result = db.execute(stmt)
    db.commit()
    count = result.rowcount or 0

    # Phase 47: Broadcast real-time unread count update
    try:
        notification_ws_manager.broadcast_sync(
            user_id=current_user.id,
            message={
                "type": "UNREAD_COUNT_SYNC",
                "unread_count": 0,
            },
        )
    except Exception:
        pass

    return count


# ---------------------------------------------------------------------------
# Deduplication & Alert Generation Engine
# ---------------------------------------------------------------------------

def create_notification_if_unique(
    db: Session,
    user_id: uuid.UUID,
    college_id: Optional[uuid.UUID],
    notification_type: str,
    title: str,
    message: str,
    severity: str = "INFO",
    related_student_id: Optional[uuid.UUID] = None,
    related_intervention_id: Optional[uuid.UUID] = None,
    dedupe_window_hours: int = 24,
) -> Optional[Notification]:
    """
    Deduplicated notification creation.
    Skips creation if an unread notification with matching (user_id, type, title)
    or one created within the dedupe window already exists.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(hours=dedupe_window_hours)

    stmt = select(Notification).where(
        Notification.user_id == user_id,
        Notification.notification_type == notification_type,
        Notification.title == title,
    )
    if related_student_id:
        stmt = stmt.where(Notification.related_student_id == related_student_id)

    stmt = stmt.where(
        or_(
            Notification.is_read == False,  # noqa: E712
            Notification.created_at >= cutoff,
        )
    )

    existing = db.execute(stmt).scalars().first()
    if existing:
        return existing

    new_notif = Notification(
        id=uuid.uuid4(),
        user_id=user_id,
        college_id=college_id,
        notification_type=notification_type,
        title=title,
        message=message,
        severity=severity,
        is_read=False,
        related_student_id=related_student_id,
        related_intervention_id=related_intervention_id,
        created_at=datetime.now(timezone.utc),
    )
    db.add(new_notif)
    db.commit()
    db.refresh(new_notif)

    # Phase 47: Broadcast real-time notification to target user
    try:
        unread_stmt = select(func.count(Notification.id)).where(
            Notification.user_id == user_id,
            Notification.is_read == False,  # noqa: E712
        )
        unread_count = db.execute(unread_stmt).scalar() or 0
        schema_dict = _to_schema_item(new_notif).model_dump(mode="json")
        notification_ws_manager.broadcast_sync(
            user_id=user_id,
            message={
                "type": "NEW_NOTIFICATION",
                "notification": schema_dict,
                "unread_count": unread_count,
            },
        )
    except Exception as exc:
        logger.debug("Failed to broadcast real-time notification: %s", exc)

    return new_notif


# ---------------------------------------------------------------------------
# Role-Specific Alert Generators
# ---------------------------------------------------------------------------

def generate_student_alerts(db: Session, student_user: User) -> None:
    """
    Generate meaningful, supportive academic alerts for a student:
    - Insufficient evaluation data requiring more assessments
    - Significant performance decline
    - Newly detected high-priority learning gaps
    - Personalized study recommendations
    - Completed intervention outcomes
    """
    # 1. Check Evaluation Attempts
    attempts_stmt = (
        select(EvaluationAttempt)
        .where(
            EvaluationAttempt.student_id == student_user.id,
        )
        .order_by(EvaluationAttempt.submitted_at.asc())
    )
    attempts = list(db.execute(attempts_stmt).scalars().all())

    # Insufficient Data Check
    if len(attempts) < 2:
        create_notification_if_unique(
            db=db,
            user_id=student_user.id,
            college_id=student_user.college_id,
            notification_type=NotificationType.STUDENT_PERFORMANCE.value,
            title="Follow-up assessment recommended",
            message="Complete additional topic assessments to establish your personalized academic profile and learning trajectory.",
            severity=NotificationSeverity.INFO.value,
            related_student_id=student_user.id,
        )
        return

    # 2. Performance Decline Check (score_percentage may be 0.0; never fall back to missing .percentage)
    scores = [
        float(a.score_percentage)
        for a in attempts
        if getattr(a, "score_percentage", None) is not None
    ]
    if len(scores) >= 3:
        baseline = sum(scores[:-2]) / len(scores[:-2])
        recent = sum(scores[-2:]) / 2.0
        if baseline - recent >= 10.0:
            create_notification_if_unique(
                db=db,
                user_id=student_user.id,
                college_id=student_user.college_id,
                notification_type=NotificationType.STUDENT_PERFORMANCE.value,
                title="Recent performance has declined",
                message="Recent assessment scores show a slight dip in performance. Additional concept support and revision are recommended.",
                severity=NotificationSeverity.MEDIUM.value,
                related_student_id=student_user.id,
            )

    # 3. Learning Gaps Check (fixed: pass User object and read .gaps)
    try:
        from app.api.students.gap_service import detect_learning_gaps
        gaps_resp = detect_learning_gaps(db, student_user)
        for gap in (gaps_resp.gaps or []):
            sev_val = str(gap.severity.value if hasattr(gap.severity, "value") else gap.severity).upper()
            if sev_val in ("CRITICAL", "HIGH"):
                topic_str = gap.topic or "Key Subject Topic"
                create_notification_if_unique(
                    db=db,
                    user_id=student_user.id,
                    college_id=student_user.college_id,
                    notification_type=NotificationType.LEARNING_GAP.value,
                    title=f"High-priority learning gap in {topic_str}",
                    message=f"Targeted review recommended for {topic_str}: {gap.explanation}",
                    severity=NotificationSeverity.HIGH.value,
                    related_student_id=student_user.id,
                )
    except Exception as exc:
        logger.warning(
            "Student learning-gap alert generation failed for user_id=%s: %s",
            student_user.id,
            type(exc).__name__,
        )

    # 4. Personalized Recommendations Check (fixed: pass User object)
    try:
        from app.api.students.recommendation_service import generate_recommendations
        recs_resp = generate_recommendations(db, student_user)
        if recs_resp.recommendations:
            rec = recs_resp.recommendations[0]
            create_notification_if_unique(
                db=db,
                user_id=student_user.id,
                college_id=student_user.college_id,
                notification_type=NotificationType.RECOMMENDATION.value,
                title=f"New personalized recommendation for {rec.topic}",
                message=f"Recommended study action '{rec.title}' is available to strengthen your preparation.",
                severity=NotificationSeverity.LOW.value,
                related_student_id=student_user.id,
            )
    except Exception as exc:
        logger.warning(
            "Student recommendation alert generation failed for user_id=%s: %s",
            student_user.id,
            type(exc).__name__,
        )

    # 5. Completed Intervention Outcomes Check
    interventions_stmt = (
        select(FacultyIntervention)
        .where(
            FacultyIntervention.student_id == student_user.id,
        )
    )
    interventions = list(db.execute(interventions_stmt).scalars().all())
    for inv in interventions:
        if inv.status in ("COMPLETED", "IN_PROGRESS"):
            create_notification_if_unique(
                db=db,
                user_id=student_user.id,
                college_id=student_user.college_id,
                notification_type=NotificationType.INTERVENTION_OUTCOME.value,
                title=f"Intervention update for {inv.topic}",
                message=f"Faculty intervention on '{inv.topic}' status is {inv.status.lower().replace('_', ' ')}.",
                severity=NotificationSeverity.INFO.value,
                related_student_id=student_user.id,
                related_intervention_id=inv.id,
            )


def generate_teacher_alerts(db: Session, teacher_user: User) -> None:
    """
    Generate supportive academic alerts strictly scoped to students actively
    enrolled in this teacher's assigned class offerings (Phase 50).
    """
    if not teacher_user.college_id:
        return

    from app.api.academic.assignment_service import get_teacher_assigned_student_ids
    assigned_student_ids = get_teacher_assigned_student_ids(db, teacher_user)
    if not assigned_student_ids:
        return

    students_stmt = (
        select(User)
        .where(
            User.college_id == teacher_user.college_id,
            User.role == UserRole.STUDENT,
            User.is_active == True,  # noqa: E712
            User.id.in_(assigned_student_ids),
        )
        .order_by(User.created_at.desc())
        .limit(50)
    )
    students = list(db.execute(students_stmt).scalars().all())

    for student in students:
        att_stmt = (
            select(EvaluationAttempt)
            .where(EvaluationAttempt.student_id == student.id)
            .order_by(EvaluationAttempt.submitted_at.desc())
            .limit(4)
        )
        recent_atts = list(db.execute(att_stmt).scalars().all())
        if len(recent_atts) >= 3:
            scores = [
                float(a.score_percentage)
                for a in recent_atts
                if getattr(a, "score_percentage", None) is not None
            ]
            if len(scores) >= 3 and scores[0] < scores[-1] - 12.0:
                create_notification_if_unique(
                    db=db,
                    user_id=teacher_user.id,
                    college_id=teacher_user.college_id,
                    notification_type=NotificationType.FACULTY_ATTENTION.value,
                    title=f"Student attention recommended: {student.full_name}",
                    message=f"Student {student.full_name} exhibits a declining performance trajectory. Pedagogical support is recommended.",
                    severity=NotificationSeverity.HIGH.value,
                    related_student_id=student.id,
                )
            elif len(scores) >= 3 and (sum(scores) / len(scores)) >= 88.0:
                create_notification_if_unique(
                    db=db,
                    user_id=teacher_user.id,
                    college_id=teacher_user.college_id,
                    notification_type=NotificationType.FACULTY_ATTENTION.value,
                    title=f"Enrichment opportunity: {student.full_name}",
                    message=f"Student {student.full_name} demonstrates high academic mastery and is eligible for advanced enrichment.",
                    severity=NotificationSeverity.LOW.value,
                    related_student_id=student.id,
                )

    # Check active faculty interventions strictly for assigned students
    inv_stmt = (
        select(FacultyIntervention)
        .where(
            FacultyIntervention.college_id == teacher_user.college_id,
            FacultyIntervention.student_id.in_(assigned_student_ids),
            FacultyIntervention.status.in_(["RECOMMENDED", "ACKNOWLEDGED", "IN_PROGRESS"]),
        )
        .limit(20)
    )
    active_invs = list(db.execute(inv_stmt).scalars().all())
    for inv in active_invs:
        create_notification_if_unique(
            db=db,
            user_id=teacher_user.id,
            college_id=teacher_user.college_id,
            notification_type=NotificationType.INTERVENTION.value,
            title=f"Intervention follow-up required: {inv.topic}",
            message=f"Active intervention on '{inv.topic}' requires outcome evaluation or progress review.",
            severity=NotificationSeverity.MEDIUM.value,
            related_student_id=inv.student_id,
            related_intervention_id=inv.id,
        )


def generate_admin_alerts(db: Session, admin_user: User) -> None:
    """
    Generate institution-level alerts for administrators:
    - Pending accounts awaiting verification
    - High-level academic cohort attention summary
    """
    target_college_id = admin_user.college_id
    if admin_user.role == UserRole.SUPER_ADMIN and not target_college_id:
        return

    # Pending accounts (exclude suspended/deactivated)
    pending_count = (
        db.execute(
            select(func.count(User.id)).where(
                User.college_id == target_college_id,
                User.is_active == True,  # noqa: E712
                User.status.in_([
                    AccountStatus.PENDING.value,
                    AccountStatus.INVITED.value,
                    AccountStatus.OTP_VERIFIED.value,
                ]),
            )
        ).scalar()
        or 0
    )
    if pending_count > 0:
        create_notification_if_unique(
            db=db,
            user_id=admin_user.id,
            college_id=target_college_id,
            notification_type=NotificationType.ACADEMIC_REMINDER.value,
            title="Pending account verifications require review",
            message=f"{pending_count} user account(s) are awaiting verification in your institution.",
            severity=NotificationSeverity.INFO.value,
        )

    # Academic Cohort Attention Summary
    total_students = (
        db.execute(
            select(func.count(User.id)).where(
                User.college_id == target_college_id,
                User.role == UserRole.STUDENT,
            )
        ).scalar()
        or 0
    )
    if total_students > 0:
        create_notification_if_unique(
            db=db,
            user_id=admin_user.id,
            college_id=target_college_id,
            notification_type=NotificationType.SYSTEM.value,
            title="Institution academic summary",
            message=f"Academic supervision active for {total_students} enrolled students across departments.",
            severity=NotificationSeverity.INFO.value,
        )


def sync_alerts_for_user(db: Session, current_user: User) -> None:
    """
    Seamlessly synchronizes intelligence-driven alerts for the authenticated user.
    """
    try:
        if current_user.role == UserRole.STUDENT:
            generate_student_alerts(db, current_user)
        elif current_user.role == UserRole.TEACHER:
            generate_teacher_alerts(db, current_user)
        elif current_user.role in (UserRole.ADMIN, UserRole.SUPER_ADMIN):
            generate_admin_alerts(db, current_user)
    except Exception as exc:
        logger.warning(
            "Alert synchronization failed for user_id=%s: %s",
            getattr(current_user, "id", None),
            type(exc).__name__,
        )
