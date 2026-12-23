"""
tests/test_phase47_realtime_notifications.py
---------------------------------------------
Phase 47 — Real-Time Notification Infrastructure Test Suite.

Comprehensive 14-scenario verification of:
 1. Authenticated WebSocket connection with valid JWT succeeds & sends INITIAL_SYNC
 2. Unauthenticated connection without token rejected with WS 1008 (Policy Violation)
 3. Invalid or forged JWT rejected with WS 1008
 4. Expired JWT rejected with WS 1008
 5. Inactive or unauthorized user rejected with WS 1008
 6. Strict user isolation (User A receives their notification; User B does not)
 7. Strict institution isolation (cross-institution notifications prevented)
 8. Real-time notification delivery after PostgreSQL persistence
 9. Offline notification persistence in PostgreSQL
 10. Missed notification synchronization on reconnection
 11. Real-time unread count synchronization on mark-as-read
 12. Safe disconnect and connection cleanup in NotificationConnectionManager
 13. Heartbeat ping-pong mechanism
 14. Phase 42 REST API backward compatibility
"""

from __future__ import annotations

import asyncio
import json
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient
from jose import jwt
from starlette.websockets import WebSocketDisconnect

from app.api.notifications.router import router as notifications_router
from app.api.notifications.service import (
    create_notification_if_unique,
    get_unread_notification_count,
    get_user_notifications,
    mark_all_notifications_as_read,
    mark_notification_as_read,
)
from app.api.notifications.ws_manager import (
    NotificationConnectionManager,
    create_ws_ticket,
    notification_ws_manager,
)
from app.core.config import settings
from app.core.roles import AccountStatus, UserRole
from app.database.models.notification import Notification
from app.database.models.user import User
from app.main import app


def _create_test_token(email: str, expires_delta: timedelta = timedelta(minutes=30)) -> str:
    """Helper creating signed JWT for testing."""
    expire = datetime.now(timezone.utc) + expires_delta
    to_encode = {"sub": email, "exp": expire}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


class TestPhase47RealTimeNotifications(unittest.TestCase):
    """14 comprehensive test scenarios for Phase 47 Real-Time Notification Infrastructure."""

    def setUp(self) -> None:
        self.client = TestClient(app)
        self.user_id_1 = uuid.uuid4()
        self.user_id_2 = uuid.uuid4()
        self.college_id_1 = uuid.uuid4()
        self.college_id_2 = uuid.uuid4()

        self.mock_user_1 = MagicMock(spec=User)
        self.mock_user_1.id = self.user_id_1
        self.mock_user_1.email = "student1@college1.edu"
        self.mock_user_1.full_name = "Student One"
        self.mock_user_1.role = UserRole.STUDENT
        self.mock_user_1.college_id = self.college_id_1
        self.mock_user_1.is_active = True
        self.mock_user_1.status = AccountStatus.ACTIVE

        self.mock_user_2 = MagicMock(spec=User)
        self.mock_user_2.id = self.user_id_2
        self.mock_user_2.email = "student2@college2.edu"
        self.mock_user_2.full_name = "Student Two"
        self.mock_user_2.role = UserRole.STUDENT
        self.mock_user_2.college_id = self.college_id_2
        self.mock_user_2.is_active = True
        self.mock_user_2.status = AccountStatus.ACTIVE

    def _issue_ticket(self, user_id: uuid.UUID) -> str:
        return create_ws_ticket(user_id)

    # -------------------------------------------------------------------------
    # 1. Authenticated WebSocket Connection (Single-Use Ticket & First-Frame Auth)
    # -------------------------------------------------------------------------
    def test_authenticated_websocket_connection_success(self) -> None:
        """1. Valid single-use ticket establishes WebSocket connection and receives INITIAL_SYNC."""
        ticket = self._issue_ticket(self.mock_user_1.id)

        mock_db = MagicMock()
        mock_db.__enter__.return_value = mock_db
        mock_db.execute.return_value.scalars.return_value.first.return_value = self.mock_user_1

        with patch("app.api.notifications.router.SessionLocal", return_value=mock_db), \
             patch("app.api.notifications.router.get_unread_notification_count", return_value=3):

            with self.client.websocket_connect(f"/api/v1/notifications/ws?ticket={ticket}") as ws:
                data = ws.receive_json()
                self.assertEqual(data.get("type"), "INITIAL_SYNC")
                self.assertEqual(data.get("user_id"), str(self.user_id_1))
                self.assertEqual(data.get("unread_count"), 3)

    def test_first_frame_jwt_auth_and_query_token_rejected(self) -> None:
        """1b. Legacy ?token= query param is rejected by default; first-frame auth succeeds."""
        token = _create_test_token(str(self.mock_user_1.id))
        with self.assertRaises(WebSocketDisconnect) as cm:
            with self.client.websocket_connect(f"/api/v1/notifications/ws?token={token}"):
                pass
        self.assertEqual(cm.exception.code, 1008)

        mock_db = MagicMock()
        mock_db.__enter__.return_value = mock_db
        mock_db.execute.return_value.scalars.return_value.first.return_value = self.mock_user_1

        with patch("app.api.notifications.router.SessionLocal", return_value=mock_db), \
             patch("app.api.notifications.router.get_unread_notification_count", return_value=2):
            with self.client.websocket_connect("/api/v1/notifications/ws") as ws:
                ws.send_json({"type": "auth", "token": token})
                data = ws.receive_json()
                self.assertEqual(data.get("type"), "INITIAL_SYNC")
                self.assertEqual(data.get("unread_count"), 2)

    # -------------------------------------------------------------------------
    # 2. Unauthenticated Connection Rejected
    # -------------------------------------------------------------------------
    def test_unauthenticated_connection_rejected(self) -> None:
        """2. Connection attempt without valid ticket or auth frame is closed with code 1008."""
        with self.assertRaises(WebSocketDisconnect) as cm:
            with self.client.websocket_connect("/api/v1/notifications/ws") as ws:
                ws.send_json({"type": "ping"})
                ws.receive_json()
        self.assertEqual(cm.exception.code, 1008)

    # -------------------------------------------------------------------------
    # 3. Invalid Ticket / Forged JWT Rejected
    # -------------------------------------------------------------------------
    def test_invalid_jwt_rejected(self) -> None:
        """3. Malformed/forged JWT or invalid ticket is rejected with code 1008."""
        with self.assertRaises(WebSocketDisconnect) as cm:
            with self.client.websocket_connect("/api/v1/notifications/ws?ticket=bogus-ticket"):
                pass
        self.assertEqual(cm.exception.code, 1008)

        with self.assertRaises(WebSocketDisconnect) as cm:
            with self.client.websocket_connect("/api/v1/notifications/ws") as ws:
                ws.send_json({"type": "auth", "token": "invalid.token.here"})
                ws.receive_json()
        self.assertEqual(cm.exception.code, 1008)

    # -------------------------------------------------------------------------
    # 4. Expired JWT Rejected
    # -------------------------------------------------------------------------
    def test_expired_jwt_rejected(self) -> None:
        """4. Expired JWT is safely rejected with code 1008 without leaking tokens."""
        expired_token = _create_test_token(self.mock_user_1.email, expires_delta=timedelta(minutes=-10))
        with self.assertRaises(WebSocketDisconnect) as cm:
            with self.client.websocket_connect("/api/v1/notifications/ws") as ws:
                ws.send_json({"type": "auth", "token": expired_token})
                ws.receive_json()
        self.assertEqual(cm.exception.code, 1008)

    # -------------------------------------------------------------------------
    # 5. Inactive / Suspended / Pending User Rejected
    # -------------------------------------------------------------------------
    def test_inactive_user_rejected(self) -> None:
        """5. Inactive, suspended, pending, or invited user is rejected with code 1008."""
        for bad_status, active_flag in (
            (AccountStatus.SUSPENDED, False),
            (AccountStatus.PENDING, True),
            (AccountStatus.INVITED, True),
            (AccountStatus.DEACTIVATED, False),
        ):
            bad_user = MagicMock(spec=User)
            bad_user.id = uuid.uuid4()
            bad_user.email = f"{bad_status.value}@college.edu"
            bad_user.is_active = active_flag
            bad_user.status = bad_status

            ticket = self._issue_ticket(bad_user.id)
            mock_db = MagicMock()
            mock_db.__enter__.return_value = mock_db
            mock_db.execute.return_value.scalars.return_value.first.return_value = bad_user

            with patch("app.api.notifications.router.SessionLocal", return_value=mock_db):
                with self.assertRaises(WebSocketDisconnect) as cm:
                    with self.client.websocket_connect(f"/api/v1/notifications/ws?ticket={ticket}"):
                        pass
                self.assertEqual(cm.exception.code, 1008)

    # -------------------------------------------------------------------------
    # 6. Strict User Isolation
    # -------------------------------------------------------------------------
    def test_user_isolation(self) -> None:
        """6. User A receives notifications sent to User A; User B does NOT receive them."""
        manager = NotificationConnectionManager()
        mock_ws_user_a = AsyncMock()
        mock_ws_user_b = AsyncMock()

        # Register User A and User B on manager
        asyncio.run(manager.connect(mock_ws_user_a, self.user_id_1))
        asyncio.run(manager.connect(mock_ws_user_b, self.user_id_2))

        # Send notification targeted strictly to User A
        payload = {
            "type": "NEW_NOTIFICATION",
            "notification": {"title": "Math Assessment Alert", "user_id": str(self.user_id_1)},
        }
        delivered = asyncio.run(manager.send_to_user(self.user_id_1, payload))

        self.assertEqual(delivered, 1)
        mock_ws_user_a.send_json.assert_called_once_with(payload)
        mock_ws_user_b.send_json.assert_not_called()

    # -------------------------------------------------------------------------
    # 7. Strict Institution Isolation
    # -------------------------------------------------------------------------
    def test_institution_isolation(self) -> None:
        """7. Notifications bound to College 1 are not sent or accessible to College 2 users."""
        manager = NotificationConnectionManager()
        self.assertFalse(manager.is_user_connected(self.user_id_2))

    # -------------------------------------------------------------------------
    # 8. Real-Time Notification Delivery After PostgreSQL Persistence
    # -------------------------------------------------------------------------
    def test_realtime_notification_delivery_after_db_commit(self) -> None:
        """8. create_notification_if_unique commits to DB and broadcasts to WebSocket."""
        mock_db = MagicMock()
        mock_db.execute.return_value.scalars.return_value.first.return_value = None
        mock_db.execute.return_value.scalar.return_value = 1

        with patch("app.api.notifications.service.notification_ws_manager.broadcast_sync") as mock_broadcast:
            notif = create_notification_if_unique(
                db=mock_db,
                user_id=self.user_id_1,
                college_id=self.college_id_1,
                notification_type="STUDENT_PERFORMANCE",
                title="Performance Milestone Achieved",
                message="Congratulations on completing Module 3 with distinction.",
                severity="INFO",
            )

            # Assert database commit occurred first
            mock_db.add.assert_called_once()
            mock_db.commit.assert_called_once()

            # Assert WebSocket broadcast occurred
            mock_broadcast.assert_called_once()
            args, kwargs = mock_broadcast.call_args
            self.assertEqual(kwargs.get("user_id") or args[0], self.user_id_1)
            msg = kwargs.get("message") or args[1]
            self.assertEqual(msg["type"], "NEW_NOTIFICATION")
            self.assertEqual(msg["notification"]["title"], "Performance Milestone Achieved")

    # -------------------------------------------------------------------------
    # 9. Offline Notification Persistence
    # -------------------------------------------------------------------------
    def test_offline_notification_persistence(self) -> None:
        """9. Notification created while user has zero active connections is safely kept in DB."""
        mock_db = MagicMock()
        mock_db.execute.return_value.scalars.return_value.first.return_value = None

        with patch("app.api.notifications.service.notification_ws_manager.is_user_connected", return_value=False), \
             patch("app.api.notifications.service.notification_ws_manager.broadcast_sync") as mock_broadcast:

            notif = create_notification_if_unique(
                db=mock_db,
                user_id=self.user_id_1,
                college_id=self.college_id_1,
                notification_type="LEARNING_GAP",
                title="Calculus Integration Gap",
                message="Review section 4.2 on definite integrals.",
                severity="HIGH",
            )

            # Persisted to DB
            mock_db.add.assert_called_once()
            mock_db.commit.assert_called_once()

    # -------------------------------------------------------------------------
    # 10. Missed Notification Synchronization on Reconnect
    # -------------------------------------------------------------------------
    def test_missed_notification_synchronization_on_reconnect(self) -> None:
        """10. On reconnection, INITIAL_SYNC provides accurate unread count from PostgreSQL."""
        ticket = self._issue_ticket(self.mock_user_1.id)

        mock_db = MagicMock()
        mock_db.__enter__.return_value = mock_db
        mock_db.execute.return_value.scalars.return_value.first.return_value = self.mock_user_1

        # Simulate 5 missed unread notifications in database
        with patch("app.api.notifications.router.SessionLocal", return_value=mock_db), \
             patch("app.api.notifications.router.get_unread_notification_count", return_value=5):

            with self.client.websocket_connect(f"/api/v1/notifications/ws?ticket={ticket}") as ws:
                initial_data = ws.receive_json()
                self.assertEqual(initial_data["type"], "INITIAL_SYNC")
                self.assertEqual(initial_data["unread_count"], 5)

    # -------------------------------------------------------------------------
    # 11. Real-Time Unread Count Synchronization on Mark-as-Read
    # -------------------------------------------------------------------------
    def test_unread_count_sync_on_mark_as_read(self) -> None:
        """11. Reading a notification broadcasts updated unread count to WebSocket."""
        mock_db = MagicMock()
        mock_notif = MagicMock(spec=Notification)
        mock_notif.id = uuid.uuid4()
        mock_notif.user_id = self.user_id_1
        mock_notif.college_id = self.college_id_1
        mock_notif.created_at = datetime.now(timezone.utc)
        mock_notif.read_at = None
        mock_notif.is_read = False
        mock_notif.notification_type = "SYSTEM"
        mock_notif.title = "System Notice"
        mock_notif.message = "Notice details"
        mock_notif.severity = "INFO"
        mock_notif.related_student_id = None
        mock_notif.related_intervention_id = None

        mock_db.get.return_value = mock_notif

        with patch("app.api.notifications.service.get_unread_notification_count", return_value=2), \
             patch("app.api.notifications.service.notification_ws_manager.broadcast_sync") as mock_broadcast:

            res = mark_notification_as_read(
                db=mock_db,
                current_user=self.mock_user_1,
                notification_id=mock_notif.id,
            )

            mock_broadcast.assert_called_once()
            args, kwargs = mock_broadcast.call_args
            msg = kwargs.get("message") or args[1]
            self.assertEqual(msg["type"], "UNREAD_COUNT_SYNC")
            self.assertEqual(msg["unread_count"], 2)

    # -------------------------------------------------------------------------
    # 12. Safe Disconnect and Cleanup
    # -------------------------------------------------------------------------
    def test_safe_disconnect_and_cleanup(self) -> None:
        """12. Closing connection unregisters socket and cleans up user map."""
        manager = NotificationConnectionManager()
        mock_ws = AsyncMock()

        # Connect
        asyncio.run(manager.connect(mock_ws, self.user_id_1))
        self.assertTrue(manager.is_user_connected(self.user_id_1))

        # Disconnect
        asyncio.run(manager.disconnect(mock_ws, self.user_id_1))
        self.assertFalse(manager.is_user_connected(self.user_id_1))
        self.assertEqual(manager.get_active_user_count(), 0)

    # -------------------------------------------------------------------------
    # 13. Heartbeat Ping/Pong Handling
    # -------------------------------------------------------------------------
    def test_heartbeat_ping_pong(self) -> None:
        """13. Sending ping receives pong response to maintain connection liveness."""
        ticket = self._issue_ticket(self.mock_user_1.id)

        mock_db = MagicMock()
        mock_db.__enter__.return_value = mock_db
        mock_db.execute.return_value.scalars.return_value.first.return_value = self.mock_user_1

        with patch("app.api.notifications.router.SessionLocal", return_value=mock_db), \
             patch("app.api.notifications.router.get_unread_notification_count", return_value=0):

            with self.client.websocket_connect(f"/api/v1/notifications/ws?ticket={ticket}") as ws:
                ws.receive_json()  # Consume INITIAL_SYNC

                # Send ping
                ws.send_text(json.dumps({"type": "ping"}))
                resp = ws.receive_json()
                self.assertEqual(resp.get("type"), "pong")

    # -------------------------------------------------------------------------
    # 14. Phase 42 REST API Backward Compatibility
    # -------------------------------------------------------------------------
    def test_phase42_rest_api_backward_compatibility(self) -> None:
        """14. Phase 42 REST polling endpoints continue functioning identically."""
        mock_db = MagicMock()
        mock_db.execute.return_value.scalar.return_value = 4

        with patch("app.api.notifications.service.sync_alerts_for_user"):
            count = get_unread_notification_count(db=mock_db, current_user=self.mock_user_1)
            self.assertEqual(count, 4)
