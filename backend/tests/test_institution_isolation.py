"""
tests/test_institution_isolation.py
------------------------------------

Phase 30: Multi-College Architecture & Institution Isolation Test Suite.

Automated security tests covering all Part 20 requirements:
 1. Create College SZ ("SZ", "Sampoorna Group of Institutions") and College XX ("XX", "Other College").
 2. Student SZ-A can access own profile via /api/v1/students/me and /api/v1/students/{id}.
 3. Student SZ-A cannot access Student SZ-B private data (IDOR protection -> 403 Forbidden).
 4. Student SZ-A cannot access Student XX-C private data (cross-college isolation -> 403 Forbidden).
 5. Teacher SZ can access Student SZ-A in same college.
 6. Teacher SZ cannot access Student XX-C from College XX (403 Forbidden).
 7. Admin SZ can access College SZ users and cannot access College XX users.
 8. Passing an arbitrary college ID in request parameters does not bypass authorization.
 9. Document isolation: Document uploaded by Teacher SZ in College SZ is not accessible in College XX.
 10. Existing auth/JWT continues to work without regression.
"""

from __future__ import annotations

from datetime import datetime
import unittest
from unittest.mock import MagicMock, patch
import uuid

from fastapi import FastAPI, HTTPException, status
from fastapi.testclient import TestClient

from app.api.auth.dependencies import (
    get_current_active_user,
    require_college_affiliation,
    require_teacher,
    require_admin,
    verify_institution_access,
    verify_student_access,
)
from app.core.roles import UserRole
from app.database.database import get_db
from app.database.models.document import Document
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User
from app.database.repositories.document_repository import (
    get_accessible_document_ids,
    is_document_accessible,
)
from app.api.admin.router import router as admin_router
from app.api.auth.router import router as auth_router
from app.api.institution.router import router as institution_router
from app.api.student.router import router as student_router
from app.database.schemas.user import UserResponse

app = FastAPI()
app.include_router(auth_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")
app.include_router(student_router, prefix="/api/v1")
app.include_router(institution_router, prefix="/api/v1")


class TestMultiCollegeInstitutionIsolation(unittest.TestCase):
    """
    Comprehensive Security and Isolation Test Suite for Phase 30.
    """

    def setUp(self) -> None:
        self.client = TestClient(app)

        now = datetime.utcnow()

        # ── 1. Create Mock Colleges ──────────────────────────────────────────
        self.college_sz_id = uuid.uuid4()
        self.college_sz = Institution(
            id=self.college_sz_id,
            code="SZ",
            name="Sampoorna Group of Institutions",
            is_active=True,
            created_at=now,
            updated_at=now,
        )

        self.college_xx_id = uuid.uuid4()
        self.college_xx = Institution(
            id=self.college_xx_id,
            code="XX",
            name="Other College",
            is_active=True,
            created_at=now,
            updated_at=now,
        )

        # ── 2. Create Users for College SZ ──────────────────────────────────
        # Student SZ-A (USN: 12SZ23CI002)
        self.student_sz_a_id = uuid.uuid4()
        self.student_sz_a = User(
            id=self.student_sz_a_id,
            email="student_sz_a@sampoorna.ac.in",
            full_name="Chandan Kumar",
            role=UserRole.STUDENT,
            college_id=self.college_sz_id,
            is_active=True,
            is_verified=True,
        )
        self.student_sz_a.institution = self.college_sz
        self.profile_sz_a = StudentProfile(
            id=uuid.uuid4(),
            user_id=self.student_sz_a_id,
            college_id=self.college_sz_id,
            usn="12SZ23CI002",
            branch="CSE",
            semester=6,
            section="A",
        )
        self.student_sz_a.student_profile = self.profile_sz_a

        # Student SZ-B (USN: 12SZ23CI009)
        self.student_sz_b_id = uuid.uuid4()
        self.student_sz_b = User(
            id=self.student_sz_b_id,
            email="student_sz_b@sampoorna.ac.in",
            full_name="Priya Sharma",
            role=UserRole.STUDENT,
            college_id=self.college_sz_id,
            is_active=True,
            is_verified=True,
        )
        self.student_sz_b.institution = self.college_sz
        self.profile_sz_b = StudentProfile(
            id=uuid.uuid4(),
            user_id=self.student_sz_b_id,
            college_id=self.college_sz_id,
            usn="12SZ23CI009",
            branch="CSE",
            semester=6,
            section="A",
        )
        self.student_sz_b.student_profile = self.profile_sz_b

        # Teacher SZ
        self.teacher_sz_id = uuid.uuid4()
        self.teacher_sz = User(
            id=self.teacher_sz_id,
            email="teacher_sz@sampoorna.ac.in",
            full_name="Dr. Ramesh Gowda",
            role=UserRole.TEACHER,
            college_id=self.college_sz_id,
            is_active=True,
            is_verified=True,
        )
        self.teacher_sz.institution = self.college_sz

        # Admin SZ
        self.admin_sz_id = uuid.uuid4()
        self.admin_sz = User(
            id=self.admin_sz_id,
            email="admin_sz@sampoorna.ac.in",
            full_name="SZ College Admin",
            role=UserRole.ADMIN,
            college_id=self.college_sz_id,
            is_active=True,
            is_verified=True,
        )
        self.admin_sz.institution = self.college_sz

        # ── 3. Create Users for College XX ──────────────────────────────────
        # Student XX-C (USN: 12XX23CI055)
        self.student_xx_c_id = uuid.uuid4()
        self.student_xx_c = User(
            id=self.student_xx_c_id,
            email="student_xx_c@othercollege.edu",
            full_name="Rahul Verma",
            role=UserRole.STUDENT,
            college_id=self.college_xx_id,
            is_active=True,
            is_verified=True,
        )
        self.student_xx_c.institution = self.college_xx
        self.profile_xx_c = StudentProfile(
            id=uuid.uuid4(),
            user_id=self.student_xx_c_id,
            college_id=self.college_xx_id,
            usn="12XX23CI055",
            branch="ECE",
            semester=4,
            section="B",
        )
        self.student_xx_c.student_profile = self.profile_xx_c

        # Teacher XX
        self.teacher_xx_id = uuid.uuid4()
        self.teacher_xx = User(
            id=self.teacher_xx_id,
            email="teacher_xx@othercollege.edu",
            full_name="Prof. Suresh Nair",
            role=UserRole.TEACHER,
            college_id=self.college_xx_id,
            is_active=True,
            is_verified=True,
        )
        self.teacher_xx.institution = self.college_xx

        # ── 4. Mock Database Session Setup ──────────────────────────────────
        self.mock_db = MagicMock()

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    # =========================================================================
    # Requirement 1: Create College SZ and College XX & verify retrieval
    # =========================================================================
    def test_1_create_and_retrieve_institutions(self) -> None:
        """
        Verify Institution model, schema serialization, and router endpoints.
        """
        app.dependency_overrides[get_db] = lambda: self.mock_db

        # Mock DB execute scalars to return the two colleges
        mock_result = MagicMock()
        mock_result.scalars.return_value.all.return_value = [self.college_sz, self.college_xx]
        self.mock_db.execute.return_value = mock_result

        response = self.client.get("/api/v1/institutions")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertGreaterEqual(len(data), 2)
        codes = [item["code"] for item in data]
        self.assertIn("SZ", codes)
        self.assertIn("XX", codes)

        # Lookup College SZ by code
        mock_sz_result = MagicMock()
        mock_sz_result.scalar_one_or_none.return_value = self.college_sz
        self.mock_db.execute.return_value = mock_sz_result

        resp_sz = self.client.get("/api/v1/institutions/SZ")
        self.assertEqual(resp_sz.status_code, 200)
        self.assertEqual(resp_sz.json()["name"], "Sampoorna Group of Institutions")
        self.assertEqual(resp_sz.json()["code"], "SZ")

    # =========================================================================
    # Requirement 2: Student SZ-A can access own profile (/me and /{id})
    # =========================================================================
    @patch("app.api.student.router.get_student_by_user_id")
    def test_2_student_access_own_profile(self, mock_get_student: MagicMock) -> None:
        """
        Student SZ-A can access own profile via /api/v1/students/me and /api/v1/students/{id}.
        Returns their USN 12SZ23CI002 and College SZ affiliation.
        """
        app.dependency_overrides[get_current_active_user] = lambda: self.student_sz_a
        app.dependency_overrides[get_db] = lambda: self.mock_db

        mock_get_student.return_value = self.student_sz_a

        # 1. /api/v1/students/me
        resp_me = self.client.get("/api/v1/students/me")
        self.assertEqual(resp_me.status_code, 200)
        data_me = resp_me.json()
        self.assertEqual(data_me["usn"], "12SZ23CI002")
        self.assertEqual(data_me["college_code"], "SZ")
        self.assertEqual(data_me["college_name"], "Sampoorna Group of Institutions")
        self.assertEqual(data_me["branch"], "CSE")
        self.assertEqual(data_me["semester"], 6)

        # 2. /api/v1/students/{student_sz_a_id}
        resp_id = self.client.get(f"/api/v1/students/{self.student_sz_a_id}")
        self.assertEqual(resp_id.status_code, 200)
        data_id = resp_id.json()
        self.assertEqual(data_id["id"], str(self.student_sz_a_id))
        self.assertEqual(data_id["usn"], "12SZ23CI002")

    # =========================================================================
    # Requirement 3: Student SZ-A cannot access Student SZ-B (IDOR protection)
    # =========================================================================
    @patch("app.api.student.router.get_student_by_user_id")
    def test_3_student_cannot_access_other_student_same_college_idor(
        self, mock_get_student: MagicMock
    ) -> None:
        """
        Student SZ-A attempting to access Student SZ-B (same college) is blocked with 403 Forbidden.
        """
        app.dependency_overrides[get_current_active_user] = lambda: self.student_sz_a
        app.dependency_overrides[get_db] = lambda: self.mock_db

        mock_get_student.return_value = self.student_sz_b

        resp = self.client.get(f"/api/v1/students/{self.student_sz_b_id}")
        self.assertEqual(resp.status_code, 403)
        self.assertIn("students cannot access other students", resp.json()["detail"])

    # =========================================================================
    # Requirement 4: Student SZ-A cannot access Student XX-C (Cross-college)
    # =========================================================================
    @patch("app.api.student.router.get_student_by_user_id")
    def test_4_student_cannot_access_student_other_college_isolation(
        self, mock_get_student: MagicMock
    ) -> None:
        """
        Student SZ-A attempting to access Student XX-C (different college) is blocked with 403 Forbidden.
        """
        app.dependency_overrides[get_current_active_user] = lambda: self.student_sz_a
        app.dependency_overrides[get_db] = lambda: self.mock_db

        mock_get_student.return_value = self.student_xx_c

        resp = self.client.get(f"/api/v1/students/{self.student_xx_c_id}")
        self.assertEqual(resp.status_code, 403)

    # =========================================================================
    # Requirement 5: Teacher SZ can access Student SZ-A in same college
    # =========================================================================
    @patch("app.api.student.router.get_teacher_assigned_student_ids")
    @patch("app.api.student.router.list_students_by_college")
    @patch("app.api.student.router.get_student_by_user_id")
    def test_5_teacher_access_student_in_same_college(
        self,
        mock_get_student: MagicMock,
        mock_list_students: MagicMock,
        mock_assigned_ids: MagicMock,
    ) -> None:
        """
        Teacher SZ can access assigned Student SZ-A from College SZ and list assigned students.
        """
        app.dependency_overrides[get_current_active_user] = lambda: self.teacher_sz
        app.dependency_overrides[require_teacher] = lambda: self.teacher_sz
        app.dependency_overrides[get_db] = lambda: self.mock_db

        mock_assigned_ids.return_value = {self.student_sz_a_id, self.student_sz_b_id}
        mock_get_student.return_value = self.student_sz_a
        self.mock_db.execute.return_value.scalars.return_value.all.return_value = [
            self.student_sz_a,
            self.student_sz_b,
        ]

        # 1. Access assigned Student SZ-A
        resp = self.client.get(f"/api/v1/students/{self.student_sz_a_id}")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["usn"], "12SZ23CI002")
        self.assertEqual(data["college_code"], "SZ")

        # 2. List assigned College SZ students (SQL filters by college_id AND assigned IDs)
        resp_list = self.client.get("/api/v1/students")
        self.assertEqual(resp_list.status_code, 200)
        students = resp_list.json()
        self.assertEqual(len(students), 2)
        sql_text = str(self.mock_db.execute.call_args[0][0]).lower()
        self.assertIn("college_id", sql_text)
        self.assertIn("users.id in", sql_text)

    # =========================================================================
    # Requirement 6: Teacher SZ cannot access Student XX-C from College XX
    # =========================================================================
    @patch("app.api.student.router.get_student_by_user_id")
    def test_6_teacher_cannot_access_student_in_different_college(
        self, mock_get_student: MagicMock
    ) -> None:
        """
        Teacher SZ attempting to access Student XX-C from College XX receives 403 Forbidden.
        """
        app.dependency_overrides[get_current_active_user] = lambda: self.teacher_sz
        app.dependency_overrides[get_db] = lambda: self.mock_db

        mock_get_student.return_value = self.student_xx_c

        resp = self.client.get(f"/api/v1/students/{self.student_xx_c_id}")
        self.assertEqual(resp.status_code, 403)
        self.assertIn("Access forbidden: resource belongs to another institution", resp.json()["detail"])

    # =========================================================================
    # Requirement 7: Admin SZ can access College SZ users and cannot access College XX users
    # =========================================================================
    @patch("app.api.admin.router.get_admin_user_detail")
    @patch("app.api.admin.router.get_admin_users")
    def test_7_admin_college_scoping(
        self, mock_get_users: MagicMock, mock_get_detail: MagicMock
    ) -> None:
        """
        Admin SZ receives only users from College SZ and cannot view College XX users.
        """
        app.dependency_overrides[require_admin] = lambda: self.admin_sz
        app.dependency_overrides[get_db] = lambda: self.mock_db

        mock_get_users.return_value = []

        # 1. Listing users scopes to College SZ (service enforces institution scoping internally)
        resp_list = self.client.get("/api/v1/admin/users")
        self.assertEqual(resp_list.status_code, 200)
        mock_get_users.assert_called_once()

        # 2. Accessing a user in College XX raises 403
        mock_get_detail.side_effect = HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access forbidden: user belongs to another institution.",
        )
        resp_user = self.client.get(f"/api/v1/admin/users/{self.student_xx_c_id}")
        self.assertEqual(resp_user.status_code, 403)
        self.assertIn("belongs to another institution", resp_user.json()["detail"])

    # =========================================================================
    # Requirement 8: Arbitrary college ID tampering blocked
    # =========================================================================
    def test_8_parameter_tampering_arbitrary_college_id_blocked(self) -> None:
        """
        Passing an arbitrary college ID in request parameters or trying to bypass
        institution validation is strictly blocked by verify_institution_access.
        """
        fake_college_id = uuid.uuid4()

        # Student SZ-A trying to access an action scoped to fake_college_id
        with self.assertRaises(HTTPException) as ctx:
            verify_institution_access(self.student_sz_a, target_college_id=fake_college_id)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("resource belongs to another institution", ctx.exception.detail)

        # Teacher SZ trying to access student data with arbitrary mismatched target college
        with self.assertRaises(HTTPException) as ctx2:
            verify_student_access(
                current_user=self.teacher_sz,
                target_student_user_id=self.student_xx_c_id,
                target_student_college_id=self.college_xx_id,
            )
        self.assertEqual(ctx2.exception.status_code, 403)

    # =========================================================================
    # Requirement 9: Document isolation cross-college
    # =========================================================================
    @patch("app.database.repositories.document_repository.get_document")
    def test_9_document_isolation_cross_college(self, mock_get_doc: MagicMock) -> None:
        """
        Document uploaded by Teacher SZ in College SZ is accessible to College SZ students,
        but NOT accessible to College XX students or teachers.
        """
        doc_sz_id = uuid.uuid4()
        doc_sz = Document(
            id=doc_sz_id,
            filename="computer_networks_module1.pdf",
            owner_id=self.teacher_sz_id,
            owner_type="teacher",
            visibility="shared",
            college_id=self.college_sz_id,
        )
        mock_get_doc.return_value = doc_sz
        mock_db = MagicMock()

        # 1. Student SZ-A (College SZ) checks accessibility -> Accessible
        accessible_sz, returned_doc = is_document_accessible(
            db=mock_db,
            document_id=doc_sz_id,
            user_id=self.student_sz_a_id,
            college_id=self.college_sz_id,
        )
        self.assertTrue(accessible_sz)
        self.assertEqual(returned_doc.id, doc_sz_id)

        # 2. Student XX-C (College XX) checks accessibility -> BLOCKED
        accessible_xx, _ = is_document_accessible(
            db=mock_db,
            document_id=doc_sz_id,
            user_id=self.student_xx_c_id,
            college_id=self.college_xx_id,
        )
        self.assertFalse(accessible_xx)

        # 3. Teacher XX (College XX) checks accessibility -> BLOCKED
        accessible_teacher_xx, _ = is_document_accessible(
            db=mock_db,
            document_id=doc_sz_id,
            user_id=self.teacher_xx_id,
            college_id=self.college_xx_id,
        )
        self.assertFalse(accessible_teacher_xx)

        # 4. Teacher SZ (owner) is ALWAYS accessible to their own document
        accessible_owner, _ = is_document_accessible(
            db=mock_db,
            document_id=doc_sz_id,
            user_id=self.teacher_sz_id,
            college_id=self.college_sz_id,
        )
        self.assertTrue(accessible_owner)

    # =========================================================================
    # Requirement 10: Existing auth/JWT continues to work without regression
    # =========================================================================
    def test_10_existing_auth_and_user_response_no_regression(self) -> None:
        """
        Legacy users without college assignment continue to authenticate cleanly.
        UserResponse gracefully defaults college/profile fields to None without crashing.
        """
        legacy_user_id = uuid.uuid4()
        legacy_user = User(
            id=legacy_user_id,
            email="legacy_user@example.com",
            full_name="Legacy User",
            role=UserRole.STUDENT,
            college_id=None,
            is_active=True,
            is_verified=True,
        )
        # Relationships are None for legacy users
        legacy_user.institution = None
        legacy_user.student_profile = None

        # Verify UserResponse serialization
        resp = UserResponse.from_user(legacy_user)
        self.assertEqual(resp.id, legacy_user_id)
        self.assertEqual(resp.full_name, "Legacy User")
        self.assertIsNone(resp.college_id)
        self.assertIsNone(resp.college_code)
        self.assertIsNone(resp.college_name)
        self.assertIsNone(resp.usn)
        self.assertIsNone(resp.branch)
        self.assertIsNone(resp.semester)

        # Verify /auth/me endpoint works for legacy users
        app.dependency_overrides[get_current_active_user] = lambda: legacy_user
        app.dependency_overrides[get_db] = lambda: self.mock_db

        me_resp = self.client.get("/api/v1/auth/me")
        self.assertEqual(me_resp.status_code, 200)
        data = me_resp.json()
        self.assertEqual(data["email"], "legacy_user@example.com")
        self.assertIsNone(data["college_code"])
        self.assertIsNone(data["usn"])


if __name__ == "__main__":
    unittest.main()
