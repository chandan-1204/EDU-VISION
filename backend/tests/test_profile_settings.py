"""
tests/test_profile_settings.py
-------------------------------
Unit & integration tests for Profile & Settings endpoints:
- PATCH /auth/me
- POST /auth/change-password
- GET /students/me/activities
"""

import unittest
from unittest.mock import MagicMock
import uuid
from datetime import datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.auth.dependencies import get_current_active_user
from app.api.auth.router import router as auth_router
from app.api.student.router import router as student_router
from app.core.roles import AccountStatus, UserRole
from app.core.security import hash_password, verify_password
from app.database.database import get_db
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User


class TestProfileAndSettings(unittest.TestCase):
    def setUp(self):
        self.app = FastAPI()
        self.app.include_router(auth_router, prefix="/api/v1")
        self.app.include_router(student_router, prefix="/api/v1")

        self.mock_user_id = uuid.uuid4()
        self.mock_college_id = uuid.uuid4()

        # Mock student profile
        self.mock_sp = StudentProfile(
            id=uuid.uuid4(),
            user_id=self.mock_user_id,
            college_id=self.mock_college_id,
            usn="1SZ23CS001",
            branch="Computer Science & Engineering",
            semester=4,
            section="A",
        )

        # Mock active student user
        self.mock_user = User(
            id=self.mock_user_id,
            full_name="Chandan PR",
            email="chandan@example.com",
            phone_number="+91 9876543210",
            hashed_password=hash_password("OldPassword123!"),
            role=UserRole.STUDENT,
            is_active=True,
            is_verified=True,
            status=AccountStatus.ACTIVE,
            college_id=self.mock_college_id,
        )
        self.mock_user.student_profile = self.mock_sp

        self.mock_db = MagicMock()

        self.app.dependency_overrides[get_current_active_user] = lambda: self.mock_user
        self.app.dependency_overrides[get_db] = lambda: self.mock_db
        self.client = TestClient(self.app)

    def tearDown(self):
        self.app.dependency_overrides.clear()

    def test_update_profile_success(self):
        payload = {
            "full_name": "Chandan Gowda",
            "phone_number": "+91 9999999999",
        }
        res = self.client.patch("/api/v1/auth/me", json=payload)
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["full_name"], "Chandan Gowda")
        self.assertEqual(data["phone_number"], "+91 9999999999")
        self.assertEqual(self.mock_user.full_name, "Chandan Gowda")
        self.assertEqual(self.mock_user.phone_number, "+91 9999999999")
        self.assertTrue(self.mock_db.commit.called)

    def test_student_cannot_self_modify_academic_cohort(self):
        payload = {
            "full_name": "Chandan Gowda",
            "semester": 5,
            "section": "B",
        }
        res = self.client.patch("/api/v1/auth/me", json=payload)
        self.assertEqual(res.status_code, 403)
        self.assertEqual(self.mock_sp.semester, 4)
        self.assertEqual(self.mock_sp.section, "A")

    def test_change_password_invalid_current_fails(self):
        payload = {
            "current_password": "WrongPassword123!",
            "new_password": "NewSecretPassword123!",
        }
        res = self.client.post("/api/v1/auth/change-password", json=payload)
        self.assertEqual(res.status_code, 400)
        self.assertIn("Current password is incorrect", res.json()["detail"])

    def test_change_password_success(self):
        payload = {
            "current_password": "OldPassword123!",
            "new_password": "NewSecretPassword123!",
        }
        res = self.client.post("/api/v1/auth/change-password", json=payload)
        self.assertEqual(res.status_code, 200)
        self.assertIn("Password changed successfully", res.json()["message"])
        self.assertTrue(verify_password("NewSecretPassword123!", self.mock_user.hashed_password))
        self.assertTrue(self.mock_db.commit.called)

    def test_get_student_activities_empty_fallback(self):
        # When no attempts exist, returns empty list
        with unittest.mock.patch(
            "app.api.student.router.get_attempts_for_student",
            return_value=[],
        ):
            res = self.client.get("/api/v1/students/me/activities")
            self.assertEqual(res.status_code, 200)
            self.assertEqual(res.json(), [])

    def test_get_student_activities_populated(self):
        mock_att = MagicMock()
        mock_att.id = uuid.uuid4()
        mock_att.topic = "Design & Analysis of Algorithms"
        mock_att.score_percentage = 85.0
        mock_att.submitted_at = datetime.utcnow()

        with unittest.mock.patch(
            "app.api.student.router.get_attempts_for_student",
            return_value=[mock_att],
        ):
            res = self.client.get("/api/v1/students/me/activities")
            self.assertEqual(res.status_code, 200)
            items = res.json()
            self.assertEqual(len(items), 1)
            self.assertEqual(items[0]["title"], "Completed Design & Analysis of Algorithms")
            self.assertEqual(items[0]["score_percentage"], 85.0)


if __name__ == "__main__":
    unittest.main()
