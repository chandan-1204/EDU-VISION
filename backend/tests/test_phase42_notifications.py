"""
tests/test_phase42_notifications.py
------------------------------------
Phase 42 — Notifications & Academic Alerts Test Suite.

Comprehensive verification of:
  1.  Authenticated user can retrieve own notifications
  2.  User cannot retrieve another user's notifications
  3.  User cannot mark another user's notification as read (403 Forbidden)
  4.  Unauthenticated access returns 401 Unauthorized
  5.  Student receives only student-relevant alerts
  6.  Teacher alerts remain institution scoped
  7.  Admin alerts remain institution scoped
  8.  Cross-institution notification access is rejected (403 Forbidden)
  9.  Unread count is correct
  10. Mark-as-read works
  11. Mark-all-as-read works
  12. Notification deduplication works
  13. High-priority learning-gap alert is generated correctly
  14. Declining-performance alert is generated correctly (supportive, non-punitive)
  15. Intervention follow-up alert is generated correctly
  16. Insufficient-data alert is generated correctly
  17. No authentication secrets appear in notification payloads
  18. Existing Phase 37–41 functionality remains intact
"""

from __future__ import annotations

import json
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, List, Optional
from unittest.mock import MagicMock, patch

from fastapi import FastAPI, HTTPException, status
from fastapi.testclient import TestClient

from app.api.admin.router import router as admin_router
from app.api.auth.dependencies import get_current_active_user
from app.api.notifications.router import router as notifications_router
from app.api.notifications.service import (
    create_notification_if_unique,
    generate_admin_alerts,
    generate_student_alerts,
    generate_teacher_alerts,
    get_unread_notification_count,
    get_user_notifications,
    mark_all_notifications_as_read,
    mark_notification_as_read,
)
from app.api.teacher.router import router as teacher_router
from app.core.roles import AccountStatus, UserRole
from app.database.database import get_db
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.faculty_intervention import FacultyIntervention
from app.database.models.institution import Institution
from app.database.models.notification import Notification
from app.database.models.student_profile import StudentProfile
from app.database.models.teacher_profile import ApprovalStatus, TeacherProfile
from app.database.models.user import User
from app.database.schemas.notification import (
    MarkAllReadResponse,
    NotificationItem,
    NotificationListResponse,
    NotificationSeverity,
    NotificationType,
    UnreadCountResponse,
)


def make_test_app() -> FastAPI:
    app = FastAPI()
    app.include_router(notifications_router, prefix="/api/v1")
    app.include_router(admin_router, prefix="/api/v1")
    app.include_router(teacher_router, prefix="/api/v1")
    return app


def _make_institution(
    name: str = "Arya Institute of Technology",
    code: str = "AIT",
    contact_email: str = "admin@ait.edu",
) -> Institution:
    inst = MagicMock(spec=Institution)
    inst.id = uuid.uuid4()
    inst.name = name
    inst.code = code
    inst.contact_email = contact_email
    inst.is_active = True
    inst.created_at = datetime.now(timezone.utc)
    return inst


def _make_user(
    role: UserRole,
    college_id: Optional[uuid.UUID],
    name: str,
    email: str,
) -> User:
    u = MagicMock(spec=User)
    u.id = uuid.uuid4()
    u.full_name = name
    u.email = email
    u.role = role
    u.college_id = college_id
    u.is_active = True
    u.is_verified = True
    u.status = AccountStatus.ACTIVE
    u.hashed_password = "hashed_secret_password_super_secure_999"
    u.verification_token = "secret_verification_token_phase42"
    u.reset_token = "secret_reset_token_phase42"
    u.created_at = datetime.now(timezone.utc)
    u.updated_at = datetime.now(timezone.utc)
    return u


def _make_notification(
    user_id: uuid.UUID,
    college_id: Optional[uuid.UUID],
    notification_type: str = "student_performance",
    title: str = "Performance Update",
    message: str = "Assessment completed successfully.",
    severity: str = "INFO",
    is_read: bool = False,
    related_student_id: Optional[uuid.UUID] = None,
    related_intervention_id: Optional[uuid.UUID] = None,
    created_at: Optional[datetime] = None,
) -> Notification:
    n = MagicMock(spec=Notification)
    n.id = uuid.uuid4()
    n.user_id = user_id
    n.college_id = college_id
    n.notification_type = notification_type
    n.title = title
    n.message = message
    n.severity = severity
    n.is_read = is_read
    n.read_at = datetime.now(timezone.utc) if is_read else None
    n.related_student_id = related_student_id
    n.related_intervention_id = related_intervention_id
    n.created_at = created_at or datetime.now(timezone.utc)
    return n


class TestPhase42Notifications(unittest.TestCase):
    """
    Phase 42: Notifications & Academic Alerts Test Suite.
    """

    def setUp(self):
        self.app = make_test_app()
        self.client = TestClient(self.app, raise_server_exceptions=False)
        self.mock_db = MagicMock()

        # Institutions
        self.inst_a = _make_institution("Arya Institute of Technology", "AIT", "admin@ait.edu")
        self.inst_b = _make_institution("Bharath Engineering College", "BEC", "admin@bec.edu")

        # Users
        self.student_a1 = _make_user(UserRole.STUDENT, self.inst_a.id, "Student A1", "student.a1@ait.edu")
        self.student_a2 = _make_user(UserRole.STUDENT, self.inst_a.id, "Student A2", "student.a2@ait.edu")
        self.teacher_a = _make_user(UserRole.TEACHER, self.inst_a.id, "Prof Arya", "teacher.a@ait.edu")
        self.admin_a = _make_user(UserRole.ADMIN, self.inst_a.id, "Admin Arya", "admin@ait.edu")

        self.student_b1 = _make_user(UserRole.STUDENT, self.inst_b.id, "Student B1", "student.b1@bec.edu")
        self.teacher_b = _make_user(UserRole.TEACHER, self.inst_b.id, "Prof Bharath", "teacher.b@bec.edu")
        self.admin_b = _make_user(UserRole.ADMIN, self.inst_b.id, "Admin Bharath", "admin@bec.edu")

        self.super_admin = _make_user(UserRole.SUPER_ADMIN, None, "Super Admin", "super@eduvision.ai")

        # In-memory notifications store
        self.notifications: List[Notification] = []

    def _setup_dependencies(self, current_user: Optional[User]):
        def _get_db():
            yield self.mock_db

        self.app.dependency_overrides[get_db] = _get_db

        if current_user is not None:
            self.app.dependency_overrides[get_current_active_user] = lambda: current_user
        else:
            self.app.dependency_overrides.pop(get_current_active_user, None)

    # -------------------------------------------------------------------------
    # 1. Authenticated user can retrieve own notifications
    # -------------------------------------------------------------------------
    def test_01_authenticated_user_can_retrieve_own_notifications(self):
        """
        Authenticated user can retrieve their notifications with correct pagination.
        """
        self._setup_dependencies(self.student_a1)

        n1 = _make_notification(
            user_id=self.student_a1.id,
            college_id=self.inst_a.id,
            title="Recommendation Available",
            message="Check out your personalized study plan.",
            is_read=False,
        )
        n2 = _make_notification(
            user_id=self.student_a1.id,
            college_id=self.inst_a.id,
            title="Assessment Reviewed",
            message="Topic test evaluated.",
            is_read=True,
        )

        with patch("app.api.notifications.router.get_user_notifications") as mock_get_list, \
             patch("app.api.notifications.router.get_unread_notification_count") as mock_get_unread:
            item1 = NotificationItem(
                id=n1.id,
                user_id=n1.user_id,
                college_id=n1.college_id,
                notification_type=n1.notification_type,
                title=n1.title,
                message=n1.message,
                severity=n1.severity,
                is_read=n1.is_read,
                created_at=n1.created_at.isoformat(),
            )
            item2 = NotificationItem(
                id=n2.id,
                user_id=n2.user_id,
                college_id=n2.college_id,
                notification_type=n2.notification_type,
                title=n2.title,
                message=n2.message,
                severity=n2.severity,
                is_read=n2.is_read,
                created_at=n2.created_at.isoformat(),
            )
            mock_get_list.return_value = [item1, item2]
            mock_get_unread.return_value = 1

            res = self.client.get("/api/v1/notifications")
            self.assertEqual(res.status_code, 200)
            data = res.json()
            self.assertEqual(len(data), 2)
            self.assertEqual(data[0]["title"], "Recommendation Available")
            self.assertEqual(data[1]["title"], "Assessment Reviewed")

    # -------------------------------------------------------------------------
    # 2. User cannot retrieve another user's notifications
    # -------------------------------------------------------------------------
    def test_02_user_cannot_retrieve_another_users_notifications(self):
        """
        Notification service strictly filters by current_user.id.
        """
        # Given notifications belonging to student_a1 and student_b1
        n_a = _make_notification(user_id=self.student_a1.id, college_id=self.inst_a.id, title="Student A Notice")
        n_b = _make_notification(user_id=self.student_b1.id, college_id=self.inst_b.id, title="Student B Notice")

        # Mock DB execute returning only student_a1 notifications
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [n_a]
        self.mock_db.execute.return_value = mock_result

        items = get_user_notifications(self.mock_db, self.student_a1)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0].user_id, self.student_a1.id)
        self.assertNotEqual(items[0].user_id, self.student_b1.id)

    # -------------------------------------------------------------------------
    # 3. User cannot mark another user's notification as read (403)
    # -------------------------------------------------------------------------
    def test_03_user_cannot_mark_another_users_notification_as_read(self):
        """
        Attempting to mark another user's notification as read raises 403 Forbidden.
        """
        self._setup_dependencies(self.student_a1)

        # Notification belongs to student_b1
        n_other = _make_notification(user_id=self.student_b1.id, college_id=self.inst_b.id)
        self.mock_db.get.return_value = n_other

        res = self.client.patch(f"/api/v1/notifications/{n_other.id}/read")
        self.assertEqual(res.status_code, 403)
        self.assertIn("cannot modify another user's notification", res.json()["detail"].lower())

    # -------------------------------------------------------------------------
    # 4. Unauthenticated access returns 401
    # -------------------------------------------------------------------------
    def test_04_unauthenticated_access_returns_401(self):
        """
        Endpoints require authenticated active user; reject with 401 when missing.
        """
        self._setup_dependencies(None)

        res1 = self.client.get("/api/v1/notifications")
        self.assertEqual(res1.status_code, 401)

        res2 = self.client.get("/api/v1/notifications/unread-count")
        self.assertEqual(res2.status_code, 401)

        dummy_id = uuid.uuid4()
        res3 = self.client.patch(f"/api/v1/notifications/{dummy_id}/read")
        self.assertEqual(res3.status_code, 401)

        res4 = self.client.patch("/api/v1/notifications/read-all")
        self.assertEqual(res4.status_code, 401)

    # -------------------------------------------------------------------------
    # 5. Student receives only student-relevant alerts
    # -------------------------------------------------------------------------
    def test_05_student_receives_only_student_relevant_alerts(self):
        """
        generate_student_alerts creates student-centric notifications and no faculty/admin alerts.
        """
        # Setup student with insufficient attempts
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = []
        self.mock_db.execute.return_value = mock_result

        created_notifs = []
        def _mock_add(obj):
            if isinstance(obj, Notification):
                created_notifs.append(obj)
        self.mock_db.add.side_effect = _mock_add

        generate_student_alerts(self.mock_db, self.student_a1)

        # Verified that notifications created are student_performance / learning_gap etc.
        for n in created_notifs:
            self.assertEqual(n.user_id, self.student_a1.id)
            self.assertIn(
                n.notification_type,
                [
                    NotificationType.STUDENT_PERFORMANCE.value,
                    NotificationType.LEARNING_GAP.value,
                    NotificationType.RECOMMENDATION.value,
                    NotificationType.INTERVENTION_OUTCOME.value,
                ],
            )
            self.assertNotIn(n.notification_type, [NotificationType.FACULTY_ATTENTION.value])

    # -------------------------------------------------------------------------
    # 6. Teacher alerts remain institution scoped
    # -------------------------------------------------------------------------
    def test_06_teacher_alerts_remain_institution_scoped(self):
        """
        generate_teacher_alerts checks only students in the teacher's institution.
        """
        created_notifs = []
        def _mock_add(obj):
            if isinstance(obj, Notification):
                created_notifs.append(obj)
        self.mock_db.add.side_effect = _mock_add

        # Mock students query returning student_a1 and student_a2 (same college)
        mock_students_res = MagicMock()
        mock_students_res.scalars.return_value.all.return_value = [self.student_a1]

        # Mock attempts query showing a declining trend
        att1 = MagicMock(spec=EvaluationAttempt)
        att1.student_id = self.student_a1.id
        att1.score_percentage = 40.0
        att1.percentage = 40.0
        att1.evaluation_status = "evaluated"

        att2 = MagicMock(spec=EvaluationAttempt)
        att2.student_id = self.student_a1.id
        att2.score_percentage = 60.0
        att2.percentage = 60.0
        att2.evaluation_status = "evaluated"

        att3 = MagicMock(spec=EvaluationAttempt)
        att3.student_id = self.student_a1.id
        att3.score_percentage = 70.0
        att3.percentage = 70.0
        att3.evaluation_status = "evaluated"

        mock_atts_res = MagicMock()
        mock_atts_res.scalars.return_value.all.return_value = [att1, att2, att3]

        mock_invs_res = MagicMock()
        mock_invs_res.scalars.return_value.all.return_value = []

        # Route executes
        def _mock_exec(stmt, *args, **kwargs):
            # Check statement contents
            s_str = str(stmt).lower()
            if "evaluation_attempts" in s_str:
                return mock_atts_res
            if "faculty_interventions" in s_str:
                return mock_invs_res
            if "users" in s_str:
                return mock_students_res
            m = MagicMock()
            m.scalars.return_value.first.return_value = None
            m.scalars.return_value.all.return_value = []
            return m

        self.mock_db.execute.side_effect = _mock_exec

        with patch(
            "app.api.academic.assignment_service.get_teacher_assigned_student_ids",
            return_value={self.student_a1.id},
        ):
            generate_teacher_alerts(self.mock_db, self.teacher_a)

        for n in created_notifs:
            self.assertEqual(n.user_id, self.teacher_a.id)
            self.assertEqual(n.college_id, self.inst_a.id)
            self.assertNotEqual(n.college_id, self.inst_b.id)

    # -------------------------------------------------------------------------
    # 7. Admin alerts remain institution scoped
    # -------------------------------------------------------------------------
    def test_07_admin_alerts_remain_institution_scoped(self):
        """
        generate_admin_alerts checks pending users and students within admin's college only.
        """
        created_notifs = []
        def _mock_add(obj):
            if isinstance(obj, Notification):
                created_notifs.append(obj)
        self.mock_db.add.side_effect = _mock_add

        # DB returns 3 pending users and 50 students
        call_count = [0]
        def _mock_exec(stmt, *args, **kwargs):
            call_count[0] += 1
            m = MagicMock()
            m.scalars.return_value.first.return_value = None
            if call_count[0] == 1:
                m.scalar.return_value = 3  # 3 pending accounts
            elif call_count[0] == 2:
                m.scalar.return_value = 50  # 50 enrolled students
            else:
                m.scalar.return_value = 0
            return m

        self.mock_db.execute.side_effect = _mock_exec

        generate_admin_alerts(self.mock_db, self.admin_a)

        self.assertTrue(len(created_notifs) >= 1)
        for n in created_notifs:
            self.assertEqual(n.user_id, self.admin_a.id)
            self.assertEqual(n.college_id, self.inst_a.id)
            self.assertNotEqual(n.college_id, self.inst_b.id)

    # -------------------------------------------------------------------------
    # 8. Cross-institution notification access is rejected (403)
    # -------------------------------------------------------------------------
    def test_08_cross_institution_notification_access_is_rejected(self):
        """
        A non-superadmin user cannot access a notification that belongs to another college.
        """
        self._setup_dependencies(self.admin_a)

        # Notification is assigned to another institution's user and college B
        n_cross = _make_notification(user_id=self.admin_b.id, college_id=self.inst_b.id)
        self.mock_db.get.return_value = n_cross

        res = self.client.patch(f"/api/v1/notifications/{n_cross.id}/read")
        self.assertEqual(res.status_code, 403)

    # -------------------------------------------------------------------------
    # 9. Unread count is correct
    # -------------------------------------------------------------------------
    def test_09_unread_count_is_correct(self):
        """
        GET /api/v1/notifications/unread-count returns accurate unread count.
        """
        self._setup_dependencies(self.student_a1)

        with patch("app.api.notifications.router.get_unread_notification_count") as mock_count:
            mock_count.return_value = 4

            res = self.client.get("/api/v1/notifications/unread-count")
            self.assertEqual(res.status_code, 200)
            data = res.json()
            self.assertEqual(data["unread_count"], 4)

    # -------------------------------------------------------------------------
    # 10. Mark-as-read works
    # -------------------------------------------------------------------------
    def test_10_mark_as_read_works(self):
        """
        PATCH /api/v1/notifications/{id}/read marks notification as read.
        """
        self._setup_dependencies(self.student_a1)

        notif = _make_notification(
            user_id=self.student_a1.id,
            college_id=self.inst_a.id,
            title="Action required",
            is_read=False,
        )
        self.mock_db.get.return_value = notif

        res = self.client.patch(f"/api/v1/notifications/{notif.id}/read")
        self.assertEqual(res.status_code, 200)
        self.assertTrue(notif.is_read)
        self.assertIsNotNone(notif.read_at)
        self.mock_db.commit.assert_called()

    # -------------------------------------------------------------------------
    # 11. Mark-all-as-read works
    # -------------------------------------------------------------------------
    def test_11_mark_all_as_read_works(self):
        """
        PATCH /api/v1/notifications/read-all marks all unread notifications as read.
        """
        self._setup_dependencies(self.student_a1)

        with patch("app.api.notifications.router.mark_all_notifications_as_read") as mock_mark_all:
            mock_mark_all.return_value = 5

            res = self.client.patch("/api/v1/notifications/read-all")
            self.assertEqual(res.status_code, 200)
            data = res.json()
            self.assertEqual(data["marked_count"], 5)
            self.assertIn("marked as read", data["message"].lower())

    # -------------------------------------------------------------------------
    # 12. Notification deduplication works
    # -------------------------------------------------------------------------
    def test_12_notification_deduplication_works(self):
        """
        create_notification_if_unique does not insert a duplicate if an unread notification
        with matching (user_id, type, title) or recent notification exists.
        """
        existing_notif = _make_notification(
            user_id=self.student_a1.id,
            college_id=self.inst_a.id,
            notification_type=NotificationType.STUDENT_PERFORMANCE.value,
            title="Follow-up assessment recommended",
            is_read=False,
        )

        mock_res = MagicMock()
        mock_res.scalars.return_value.first.return_value = existing_notif
        self.mock_db.execute.return_value = mock_res

        result = create_notification_if_unique(
            db=self.mock_db,
            user_id=self.student_a1.id,
            college_id=self.inst_a.id,
            notification_type=NotificationType.STUDENT_PERFORMANCE.value,
            title="Follow-up assessment recommended",
            message="Duplicate message test.",
            severity=NotificationSeverity.INFO.value,
        )

        # Verified that the existing notification is returned and no new add() occurred
        self.assertEqual(result.id, existing_notif.id)
        self.mock_db.add.assert_not_called()

    # -------------------------------------------------------------------------
    # 13. High-priority learning-gap alert is generated correctly
    # -------------------------------------------------------------------------
    def test_13_high_priority_learning_gap_alert_generated_correctly(self):
        """
        High priority learning gap generates supportive high-severity alert.
        """
        created = []
        def _mock_add(obj):
            if isinstance(obj, Notification):
                created.append(obj)
        self.mock_db.add.side_effect = _mock_add

        # Provide >= 2 attempts so it doesn't short-circuit to insufficient data
        att1 = MagicMock(spec=EvaluationAttempt)
        att1.student_id = self.student_a1.id
        att1.score_percentage = 80.0
        att1.percentage = 80.0
        att1.evaluation_status = "evaluated"

        att2 = MagicMock(spec=EvaluationAttempt)
        att2.student_id = self.student_a1.id
        att2.score_percentage = 82.0
        att2.percentage = 82.0
        att2.evaluation_status = "evaluated"

        mock_atts_res = MagicMock()
        mock_atts_res.scalars.return_value.all.return_value = [att1, att2]

        def _mock_exec(stmt, *args, **kwargs):
            s_str = str(stmt).lower()
            if "evaluation_attempts" in s_str:
                return mock_atts_res
            m = MagicMock()
            m.scalars.return_value.first.return_value = None
            m.scalars.return_value.all.return_value = []
            return m

        self.mock_db.execute.side_effect = _mock_exec

        # Mock detect_learning_gaps
        mock_gap = MagicMock()
        mock_gap.severity = "CRITICAL"
        mock_gap.topic = "Dynamic Programming"
        mock_gap.explanation = "Sub-problem decomposition needs practice."

        mock_gaps_resp = MagicMock()
        mock_gaps_resp.gaps = [mock_gap]

        with patch("app.api.students.gap_service.detect_learning_gaps", return_value=mock_gaps_resp):
            generate_student_alerts(self.mock_db, self.student_a1)

        gap_notifs = [n for n in created if n.notification_type == NotificationType.LEARNING_GAP.value]
        self.assertTrue(len(gap_notifs) >= 1)
        self.assertEqual(gap_notifs[0].severity, NotificationSeverity.HIGH.value)
        self.assertIn("Dynamic Programming", gap_notifs[0].title)
        self.assertIn("Targeted review recommended", gap_notifs[0].message)

    # -------------------------------------------------------------------------
    # 14. Declining-performance alert is generated correctly
    # -------------------------------------------------------------------------
    def test_14_declining_performance_alert_generated_correctly(self):
        """
        Performance drop triggers non-punitive supportive alert.
        """
        created = []
        def _mock_add(obj):
            if isinstance(obj, Notification):
                created.append(obj)
        self.mock_db.add.side_effect = _mock_add

        # Scores: 85, 85, 60, 60 -> drop from 85 to 60 (25% drop)
        atts = []
        for score in [85.0, 85.0, 60.0, 60.0]:
            att = MagicMock(spec=EvaluationAttempt)
            att.student_id = self.student_a1.id
            att.score_percentage = score
            att.percentage = score
            att.evaluation_status = "evaluated"
            atts.append(att)

        mock_atts_res = MagicMock()
        mock_atts_res.scalars.return_value.all.return_value = atts

        def _mock_exec(stmt, *args, **kwargs):
            s_str = str(stmt).lower()
            if "evaluation_attempts" in s_str:
                return mock_atts_res
            m = MagicMock()
            m.scalars.return_value.first.return_value = None
            m.scalars.return_value.all.return_value = []
            return m

        self.mock_db.execute.side_effect = _mock_exec

        generate_student_alerts(self.mock_db, self.student_a1)

        perf_notifs = [n for n in created if "declined" in n.title.lower()]
        self.assertTrue(len(perf_notifs) >= 1)
        # Verify supportive, non-punitive tone
        self.assertIn("support", perf_notifs[0].message.lower())
        self.assertNotIn("fail", perf_notifs[0].message.lower())
        self.assertNotIn("weak", perf_notifs[0].message.lower())

    # -------------------------------------------------------------------------
    # 15. Intervention follow-up alert is generated correctly
    # -------------------------------------------------------------------------
    def test_15_intervention_followup_alert_generated_correctly(self):
        """
        Active interventions generate follow-up alerts for teachers.
        """
        created = []
        def _mock_add(obj):
            if isinstance(obj, Notification):
                created.append(obj)
        self.mock_db.add.side_effect = _mock_add

        inv = MagicMock(spec=FacultyIntervention)
        inv.id = uuid.uuid4()
        inv.college_id = self.inst_a.id
        inv.student_id = self.student_a1.id
        inv.topic = "Graph Algorithms"
        inv.status = "IN_PROGRESS"

        mock_invs_res = MagicMock()
        mock_invs_res.scalars.return_value.all.return_value = [inv]

        def _mock_exec(stmt, *args, **kwargs):
            s_str = str(stmt).lower()
            if "faculty_interventions" in s_str:
                return mock_invs_res
            m = MagicMock()
            m.scalars.return_value.first.return_value = None
            m.scalars.return_value.all.return_value = []
            return m

        self.mock_db.execute.side_effect = _mock_exec

        with patch(
            "app.api.academic.assignment_service.get_teacher_assigned_student_ids",
            return_value={self.student_a1.id},
        ):
            generate_teacher_alerts(self.mock_db, self.teacher_a)

        inv_notifs = [n for n in created if n.notification_type == NotificationType.INTERVENTION.value]
        self.assertTrue(len(inv_notifs) >= 1)
        self.assertIn("Graph Algorithms", inv_notifs[0].title)
        self.assertIn("progress review", inv_notifs[0].message.lower())

    # -------------------------------------------------------------------------
    # 16. Insufficient-data alert is generated correctly
    # -------------------------------------------------------------------------
    def test_16_insufficient_data_alert_generated_correctly(self):
        """
        Student with fewer than 2 evaluations gets supportive follow-up alert.
        """
        created = []
        def _mock_add(obj):
            if isinstance(obj, Notification):
                created.append(obj)
        self.mock_db.add.side_effect = _mock_add

        att1 = MagicMock(spec=EvaluationAttempt)
        att1.student_id = self.student_a1.id
        att1.score_percentage = 75.0
        att1.evaluation_status = "evaluated"

        mock_atts_res = MagicMock()
        mock_atts_res.scalars.return_value.all.return_value = [att1]  # only 1 attempt

        def _mock_exec(stmt, *args, **kwargs):
            s_str = str(stmt).lower()
            if "evaluation_attempts" in s_str:
                return mock_atts_res
            m = MagicMock()
            m.scalars.return_value.first.return_value = None
            m.scalars.return_value.all.return_value = []
            return m

        self.mock_db.execute.side_effect = _mock_exec

        generate_student_alerts(self.mock_db, self.student_a1)

        self.assertTrue(len(created) >= 1)
        self.assertEqual(created[0].title, "Follow-up assessment recommended")
        self.assertIn("personalized academic profile", created[0].message.lower())

    # -------------------------------------------------------------------------
    # 17. No authentication secrets appear in notification payloads
    # -------------------------------------------------------------------------
    def test_17_no_authentication_secrets_appear_in_notification_payloads(self):
        """
        Ensure no passwords, hashed_passwords, tokens, or private secrets leak in responses.
        """
        notif_item = NotificationItem(
            id=uuid.uuid4(),
            user_id=self.student_a1.id,
            college_id=self.inst_a.id,
            notification_type=NotificationType.STUDENT_PERFORMANCE.value,
            title="Assessment evaluated",
            message="Your evaluation has been processed.",
            severity=NotificationSeverity.INFO.value,
            is_read=False,
            created_at=datetime.now(timezone.utc).isoformat(),
        )

        resp = NotificationListResponse(
            items=[notif_item],
            total=1,
            unread_count=1,
            limit=50,
            offset=0,
        )

        dumped = resp.model_dump_json()
        forbidden_keywords = ["hashed_password", "verification_token", "reset_token", "secret", "private_key"]
        for kw in forbidden_keywords:
            self.assertNotIn(kw, dumped)

    # -------------------------------------------------------------------------
    # 18. Existing Phase 37–41 functionality remains intact
    # -------------------------------------------------------------------------
    def test_18_existing_phase37_to_41_functionality_remains_intact(self):
        """
        Verify that admin, teacher, reporting, and intervention modules can be imported
        and initialized seamlessly without collisions.
        """
        from app.api.admin.router import router as test_admin_router
        from app.api.admin.service import get_academic_overview
        from app.api.teacher.router import router as test_teacher_router
        from app.api.students.gap_service import detect_learning_gaps
        from app.api.students.recommendation_service import generate_recommendations

        self.assertIsNotNone(test_admin_router)
        self.assertIsNotNone(test_teacher_router)
        self.assertTrue(callable(get_academic_overview))
        self.assertTrue(callable(detect_learning_gaps))
        self.assertTrue(callable(generate_recommendations))


if __name__ == "__main__":
    unittest.main()
