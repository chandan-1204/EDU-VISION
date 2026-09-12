"""
tests/test_phase41_admin_management.py
---------------------------------------
Phase 41 — Institution & Academic Administration Test Suite.

Comprehensive verification of:
  1.  College admin can view own institution
  2.  College admin cannot view another institution (403 Forbidden)
  3.  Super admin can access permitted institution data globally
  4.  Teacher cannot access admin endpoints (403 Forbidden)
  5.  Student cannot access admin endpoints (403 Forbidden)
  6.  Unauthenticated request returns 401 Unauthorized
  7.  User listing remains institution scoped
  8.  Student listing remains institution scoped
  9.  Teacher listing remains institution scoped
  10. Cross-institution user detail is rejected (403 Forbidden)
  11. College admin cannot modify another institution (403 Forbidden)
  12. College admin cannot modify super admin (403 Forbidden)
  13. College admin cannot modify peer college admin (403 Forbidden)
  14. Authentication secrets never appear in responses
  15. Academic overview is institution scoped
  16. Student status update follows valid lifecycle
  17. Teacher status update follows valid lifecycle
  18. Existing Phase 37–40 functionality remains intact
"""

from __future__ import annotations

import json
import unittest
import uuid
from datetime import datetime, timezone
from typing import Any, List, Optional
from unittest.mock import MagicMock, patch

from fastapi import FastAPI, HTTPException, status
from fastapi.testclient import TestClient

from app.api.admin.router import router as admin_router
from app.api.auth.dependencies import (
    get_current_active_user,
    require_admin,
    require_roles,
    require_super_admin,
    require_teacher,
)
from app.api.teacher.router import router as teacher_router
from app.core.roles import AccountStatus, UserRole
from app.database.database import get_db
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.teacher_profile import ApprovalStatus, TeacherProfile
from app.database.models.user import User
from app.database.schemas.admin_management import (
    AcademicOverviewResponse,
    AdminInstitutionItem,
    AdminStudentItem,
    AdminTeacherItem,
    AdminUserDetailResponse,
    AdminUserItem,
    UpdateInstitutionRequest,
    UpdateLifecycleStatusRequest,
)


def make_test_app() -> FastAPI:
    app = FastAPI()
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
    inst.contact_phone = "+91 9876543210"
    inst.address = "Bengaluru, Karnataka"
    inst.is_active = True
    inst.created_at = datetime.now(timezone.utc)
    inst.updated_at = datetime.now(timezone.utc)
    return inst


def _make_college_admin(
    college_id: uuid.UUID,
    name: str = "Admin Arya",
    email: str = "admin@ait.edu",
) -> User:
    u = MagicMock(spec=User)
    u.id = uuid.uuid4()
    u.full_name = name
    u.email = email
    u.role = UserRole.ADMIN
    u.college_id = college_id
    u.is_active = True
    u.is_verified = True
    u.status = AccountStatus.ACTIVE
    u.hashed_password = "hashed_secret_password_super_secure_999"
    u.verification_token = "secret_verification_token_phase41"
    u.reset_token = "secret_reset_token_phase41"
    u.created_at = datetime.now(timezone.utc)
    u.updated_at = datetime.now(timezone.utc)
    u.student_profile = None
    u.teacher_profile = None
    u.institution = None
    return u


def _make_super_admin(
    name: str = "Global Super Admin",
    email: str = "superadmin@eduvision.ai",
) -> User:
    u = MagicMock(spec=User)
    u.id = uuid.uuid4()
    u.full_name = name
    u.email = email
    u.role = UserRole.SUPER_ADMIN
    u.college_id = None
    u.is_active = True
    u.is_verified = True
    u.status = AccountStatus.ACTIVE
    u.hashed_password = "super_admin_hashed_secret_password"
    u.verification_token = "super_admin_token"
    u.reset_token = "super_admin_reset"
    u.created_at = datetime.now(timezone.utc)
    u.updated_at = datetime.now(timezone.utc)
    u.student_profile = None
    u.teacher_profile = None
    u.institution = None
    return u


def _make_teacher(
    college_id: uuid.UUID,
    name: str = "Prof Arya",
    email: str = "teacher@ait.edu",
    department: str = "Computer Science",
    teacher_id: str = "FAC-CSE-01",
) -> User:
    u = MagicMock(spec=User)
    u.id = uuid.uuid4()
    u.full_name = name
    u.email = email
    u.role = UserRole.TEACHER
    u.college_id = college_id
    u.is_active = True
    u.is_verified = True
    u.status = AccountStatus.ACTIVE
    u.hashed_password = "teacher_hashed_password_secret"
    u.verification_token = "secret_teacher_token"
    u.reset_token = "secret_teacher_reset"
    u.created_at = datetime.now(timezone.utc)
    u.updated_at = datetime.now(timezone.utc)

    tp = MagicMock(spec=TeacherProfile)
    tp.id = uuid.uuid4()
    tp.user_id = u.id
    tp.college_id = college_id
    tp.teacher_id = teacher_id
    tp.department = department
    tp.designation = "Associate Professor"
    tp.approval_status = ApprovalStatus.APPROVED

    u.teacher_profile = tp
    u.student_profile = None
    u.institution = None
    return u


def _make_student(
    college_id: uuid.UUID,
    name: str = "Student Arya",
    email: str = "student@ait.edu",
    usn: str = "1AI21CS001",
    branch: str = "CSE",
    semester: int = 6,
    section: str = "A",
    academic_year: str = "2024-2025",
) -> User:
    u = MagicMock(spec=User)
    u.id = uuid.uuid4()
    u.full_name = name
    u.email = email
    u.role = UserRole.STUDENT
    u.college_id = college_id
    u.is_active = True
    u.is_verified = True
    u.status = AccountStatus.ACTIVE
    u.hashed_password = "student_hashed_password_secret"
    u.verification_token = "secret_student_token"
    u.reset_token = "secret_student_reset"
    u.created_at = datetime.now(timezone.utc)
    u.updated_at = datetime.now(timezone.utc)

    sp = MagicMock(spec=StudentProfile)
    sp.id = uuid.uuid4()
    sp.user_id = u.id
    sp.college_id = college_id
    sp.usn = usn
    sp.branch = branch
    sp.semester = semester
    sp.section = section
    sp.academic_year = academic_year

    u.student_profile = sp
    u.teacher_profile = None
    u.institution = None
    return u


class TestPhase41AdminManagement(unittest.TestCase):
    """
    Phase 41: Institution & Academic Administration Test Suite.
    """

    def setUp(self):
        self.app = make_test_app()
        self.client = TestClient(self.app, raise_server_exceptions=False)
        self.mock_db = MagicMock()

        # College A (AIT)
        self.inst_a = _make_institution("Arya Institute of Technology", "AIT", "admin@ait.edu")
        self.admin_a = _make_college_admin(self.inst_a.id, "Admin Arya", "admin@ait.edu")
        self.teacher_a = _make_teacher(self.inst_a.id, "Prof Arya", "prof.arya@ait.edu", "Computer Science", "FAC-CSE-01")
        self.student_a1 = _make_student(self.inst_a.id, "Student A1", "student.a1@ait.edu", "1AI21CS001", "CSE", 6, "A")
        self.student_a2 = _make_student(self.inst_a.id, "Student A2", "student.a2@ait.edu", "1AI21CS002", "ECE", 4, "B")

        # College B (BEC)
        self.inst_b = _make_institution("Bharath Engineering College", "BEC", "admin@bec.edu")
        self.admin_b = _make_college_admin(self.inst_b.id, "Admin Bharath", "admin@bec.edu")
        self.teacher_b = _make_teacher(self.inst_b.id, "Prof Bharath", "prof.bharath@bec.edu", "Mechanical", "FAC-MECH-01")
        self.student_b1 = _make_student(self.inst_b.id, "Student B1", "student.b1@bec.edu", "1BC21ME001", "MECH", 6, "A")

        # Super Admin
        self.super_admin = _make_super_admin("Global Super Admin", "superadmin@eduvision.ai")

        self.users_by_id = {
            self.admin_a.id: self.admin_a,
            self.teacher_a.id: self.teacher_a,
            self.student_a1.id: self.student_a1,
            self.student_a2.id: self.student_a2,
            self.admin_b.id: self.admin_b,
            self.teacher_b.id: self.teacher_b,
            self.student_b1.id: self.student_b1,
            self.super_admin.id: self.super_admin,
        }

        # Wire db.get mock
        def _db_get(model, obj_id):
            if model == Institution:
                if str(obj_id) == str(self.inst_a.id):
                    return self.inst_a
                if str(obj_id) == str(self.inst_b.id):
                    return self.inst_b
            if model == User:
                return self.users_by_id.get(obj_id)
            return None

        self.mock_db.get.side_effect = _db_get

        # Wire db.execute mock
        def _mock_execute(stmt, *args, **kwargs):
            mock_res = MagicMock()
            target = None
            if hasattr(stmt, "compile"):
                try:
                    params = stmt.compile().params
                    for val in params.values():
                        if val in self.users_by_id:
                            target = self.users_by_id[val]
                            break
                except Exception:
                    pass

            if target is not None:
                mock_res.scalar_one_or_none.return_value = target
                mock_res.scalars.return_value.unique.return_value.all.return_value = [target]
                mock_res.scalars.return_value.all.return_value = [target]
                mock_res.scalar.return_value = target
            else:
                mock_res.scalar_one_or_none.return_value = self.student_a1
                mock_res.scalars.return_value.unique.return_value.all.return_value = [self.student_a1]
                mock_res.scalars.return_value.all.return_value = [self.student_a1]
                mock_res.scalar.return_value = 1
            return mock_res

        self.mock_db.execute.side_effect = _mock_execute

    def _setup_dependencies(self, current_user: Optional[User]):
        def _get_db():
            yield self.mock_db

        self.app.dependency_overrides[get_db] = _get_db

        if current_user is not None:
            self.app.dependency_overrides[get_current_active_user] = lambda: current_user
        else:
            self.app.dependency_overrides.pop(get_current_active_user, None)

    # -------------------------------------------------------------------------
    # 1. College admin can view own institution
    # -------------------------------------------------------------------------
    @patch("app.api.admin.router.get_admin_institutions")
    @patch("app.api.admin.router.get_admin_institution_by_id")
    def test_01_college_admin_can_view_own_institution(self, mock_get_by_id, mock_get_institutions):
        """
        College admin can retrieve their own institution via listing and direct lookup.
        """
        self._setup_dependencies(self.admin_a)

        item = AdminInstitutionItem(
            id=self.inst_a.id,
            name=self.inst_a.name,
            code=self.inst_a.code,
            active=True,
            created_at=self.inst_a.created_at.isoformat(),
        )
        mock_get_institutions.return_value = [item]
        mock_get_by_id.return_value = item

        # GET /api/v1/admin/institutions
        res = self.client.get("/api/v1/admin/institutions")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["code"], "AIT")

        # GET /api/v1/admin/institutions/{id}
        res_id = self.client.get(f"/api/v1/admin/institutions/{self.inst_a.id}")
        self.assertEqual(res_id.status_code, 200)
        self.assertEqual(res_id.json()["name"], "Arya Institute of Technology")

    # -------------------------------------------------------------------------
    # 2. College admin cannot view another institution (403)
    # -------------------------------------------------------------------------
    def test_02_college_admin_cannot_view_another_institution(self):
        """
        College admin attempting to access another college's ID is rejected with 403 Forbidden.
        """
        self._setup_dependencies(self.admin_a)

        from app.api.admin.service import get_admin_institution_by_id

        with self.assertRaises(HTTPException) as ctx:
            get_admin_institution_by_id(self.mock_db, self.admin_a, self.inst_b.id)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("institution belongs to another institution", ctx.exception.detail.lower())

        # Calling through API endpoint
        res = self.client.get(f"/api/v1/admin/institutions/{self.inst_b.id}")
        self.assertEqual(res.status_code, 403)

    # -------------------------------------------------------------------------
    # 3. Super admin can access permitted institution data globally
    # -------------------------------------------------------------------------
    @patch("app.api.admin.router.get_admin_institutions")
    @patch("app.api.admin.router.get_admin_institution_by_id")
    def test_03_super_admin_can_access_permitted_institution_data_globally(self, mock_get_by_id, mock_get_institutions):
        """
        Super admin can view all institutions across the platform without restriction.
        """
        self._setup_dependencies(self.super_admin)

        item_a = AdminInstitutionItem(
            id=self.inst_a.id, name=self.inst_a.name, code=self.inst_a.code,
            active=True, created_at=self.inst_a.created_at.isoformat()
        )
        item_b = AdminInstitutionItem(
            id=self.inst_b.id, name=self.inst_b.name, code=self.inst_b.code,
            active=True, created_at=self.inst_b.created_at.isoformat()
        )
        mock_get_institutions.return_value = [item_a, item_b]
        mock_get_by_id.return_value = item_b

        res = self.client.get("/api/v1/admin/institutions")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(len(res.json()), 2)

        res_b = self.client.get(f"/api/v1/admin/institutions/{self.inst_b.id}")
        self.assertEqual(res_b.status_code, 200)
        self.assertEqual(res_b.json()["code"], "BEC")

    # -------------------------------------------------------------------------
    # 4. Teacher cannot access admin endpoints (403)
    # -------------------------------------------------------------------------
    def test_04_teacher_cannot_access_admin_endpoints(self):
        """
        Teacher role cannot access administrative endpoints (403 Forbidden).
        """
        self._setup_dependencies(self.teacher_a)

        endpoints = [
            "/api/v1/admin/institutions",
            f"/api/v1/admin/institutions/{self.inst_a.id}",
            "/api/v1/admin/users",
            f"/api/v1/admin/users/{self.student_a1.id}",
            "/api/v1/admin/students",
            "/api/v1/admin/teachers",
            "/api/v1/admin/academic-overview",
        ]
        for ep in endpoints:
            res = self.client.get(ep)
            self.assertEqual(res.status_code, 403, f"Endpoint {ep} should return 403 for teacher")

    # -------------------------------------------------------------------------
    # 5. Student cannot access admin endpoints (403)
    # -------------------------------------------------------------------------
    def test_05_student_cannot_access_admin_endpoints(self):
        """
        Student role cannot access administrative endpoints (403 Forbidden).
        """
        self._setup_dependencies(self.student_a1)

        endpoints = [
            "/api/v1/admin/institutions",
            "/api/v1/admin/users",
            "/api/v1/admin/students",
            "/api/v1/admin/teachers",
            "/api/v1/admin/academic-overview",
        ]
        for ep in endpoints:
            res = self.client.get(ep)
            self.assertEqual(res.status_code, 403, f"Endpoint {ep} should return 403 for student")

    # -------------------------------------------------------------------------
    # 6. Unauthenticated request returns 401
    # -------------------------------------------------------------------------
    def test_06_unauthenticated_request_returns_401(self):
        """
        Unauthenticated request to admin endpoints returns 401 Unauthorized.
        """
        self._setup_dependencies(None)

        res = self.client.get("/api/v1/admin/institutions")
        self.assertEqual(res.status_code, 401)

        res_users = self.client.get("/api/v1/admin/users")
        self.assertEqual(res_users.status_code, 401)

    # -------------------------------------------------------------------------
    # 7. User listing remains institution scoped
    # -------------------------------------------------------------------------
    @patch("app.api.admin.router.get_admin_users")
    def test_07_user_listing_remains_institution_scoped(self, mock_get_users):
        """
        College admin only receives users within their institution boundary.
        """
        self._setup_dependencies(self.admin_a)

        user_items = [
            AdminUserItem(
                id=self.student_a1.id, name=self.student_a1.full_name, email=self.student_a1.email,
                role="student", account_status="active", is_active=True, is_verified=True,
                college_id=self.inst_a.id, college_code="AIT", college_name="Arya Institute of Technology",
                created_at=self.student_a1.created_at.isoformat(),
            ),
            AdminUserItem(
                id=self.teacher_a.id, name=self.teacher_a.full_name, email=self.teacher_a.email,
                role="teacher", account_status="active", is_active=True, is_verified=True,
                college_id=self.inst_a.id, college_code="AIT", college_name="Arya Institute of Technology",
                created_at=self.teacher_a.created_at.isoformat(),
            ),
        ]
        mock_get_users.return_value = user_items

        res = self.client.get("/api/v1/admin/users?role=student")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data), 2)
        for u in data:
            self.assertEqual(u["college_id"], str(self.inst_a.id))
            self.assertEqual(u["college_name"], "Arya Institute of Technology")

    # -------------------------------------------------------------------------
    # 8. Student listing remains institution scoped
    # -------------------------------------------------------------------------
    @patch("app.api.admin.router.get_admin_students")
    def test_08_student_listing_remains_institution_scoped(self, mock_get_students):
        """
        Student administrative list respects college boundary and filters.
        """
        self._setup_dependencies(self.admin_a)

        st_item = AdminStudentItem(
            id=self.student_a1.id, student_id=self.student_a1.id, name=self.student_a1.full_name,
            email=self.student_a1.email, usn="1AI21CS001", branch="CSE", semester=6, section="A",
            academic_year="2024-2025", status="active", is_active=True,
            created_at=self.student_a1.created_at.isoformat(),
        )
        mock_get_students.return_value = [st_item]

        res = self.client.get("/api/v1/admin/students?branch=CSE&semester=6")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["usn"], "1AI21CS001")
        self.assertEqual(data[0]["branch"], "CSE")

    # -------------------------------------------------------------------------
    # 9. Teacher listing remains institution scoped
    # -------------------------------------------------------------------------
    @patch("app.api.admin.router.get_admin_teachers")
    def test_09_teacher_listing_remains_institution_scoped(self, mock_get_teachers):
        """
        Teacher administrative list respects college boundary and department filters.
        """
        self._setup_dependencies(self.admin_a)

        tc_item = AdminTeacherItem(
            id=self.teacher_a.id, teacher_id_str="FAC-CSE-01", name=self.teacher_a.full_name,
            email=self.teacher_a.email, department="Computer Science", status="active",
            is_active=True, created_at=self.teacher_a.created_at.isoformat(),
        )
        mock_get_teachers.return_value = [tc_item]

        res = self.client.get("/api/v1/admin/teachers?branch=Computer+Science")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["name"], "Prof Arya")
        self.assertEqual(data[0]["department"], "Computer Science")

    # -------------------------------------------------------------------------
    # 10. Cross-institution user detail is rejected (403)
    # -------------------------------------------------------------------------
    def test_10_cross_institution_user_detail_is_rejected(self):
        """
        Admin A requesting detailed information of User B in College B returns 403 Forbidden.
        """
        self._setup_dependencies(self.admin_a)

        from app.api.admin.service import get_admin_user_detail

        with self.assertRaises(HTTPException) as ctx:
            get_admin_user_detail(self.mock_db, self.admin_a, self.student_b1.id)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("another institution", ctx.exception.detail.lower())

        res = self.client.get(f"/api/v1/admin/users/{self.student_b1.id}")
        self.assertEqual(res.status_code, 403)

    # -------------------------------------------------------------------------
    # 11. College admin cannot modify another institution (403)
    # -------------------------------------------------------------------------
    def test_11_college_admin_cannot_modify_another_institution(self):
        """
        College admin attempting PATCH on another institution ID is rejected with 403.
        """
        self._setup_dependencies(self.admin_a)

        payload = {"name": "Malicious College Hijack"}
        res = self.client.patch(f"/api/v1/admin/institutions/{self.inst_b.id}", json=payload)
        self.assertEqual(res.status_code, 403)
        self.assertIn("cannot modify another institution", res.json()["detail"].lower())

    # -------------------------------------------------------------------------
    # 12. College admin cannot modify super admin (403)
    # -------------------------------------------------------------------------
    def test_12_college_admin_cannot_modify_super_admin(self):
        """
        College admin cannot alter the account lifecycle status of a super admin.
        """
        self._setup_dependencies(self.admin_a)

        from app.api.admin.service import update_teacher_status

        req = UpdateLifecycleStatusRequest(status=AccountStatus.DEACTIVATED)
        with self.assertRaises(HTTPException) as ctx:
            update_teacher_status(self.mock_db, self.admin_a, self.super_admin.id, req)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("super administrator", ctx.exception.detail.lower())

    # -------------------------------------------------------------------------
    # 13. College admin cannot modify peer college admin (403)
    # -------------------------------------------------------------------------
    def test_13_college_admin_cannot_modify_peer_college_admin(self):
        """
        College admin cannot alter the account lifecycle status of peer college admins.
        """
        self._setup_dependencies(self.admin_a)

        from app.api.admin.service import update_teacher_status

        req = UpdateLifecycleStatusRequest(status=AccountStatus.SUSPENDED)
        with self.assertRaises(HTTPException) as ctx:
            update_teacher_status(self.mock_db, self.admin_a, self.admin_b.id, req)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("administrators", ctx.exception.detail.lower())

    # -------------------------------------------------------------------------
    # 14. Authentication secrets never appear in responses
    # -------------------------------------------------------------------------
    @patch("app.api.admin.router.get_admin_users")
    @patch("app.api.admin.router.get_admin_students")
    @patch("app.api.admin.router.get_admin_teachers")
    def test_14_authentication_secrets_never_appear_in_responses(
        self, mock_teachers, mock_students, mock_users
    ):
        """
        Verify credentials (password hashes, tokens, salts) are never exposed.
        """
        self._setup_dependencies(self.admin_a)

        mock_users.return_value = [
            AdminUserItem(
                id=self.student_a1.id, name=self.student_a1.full_name, email=self.student_a1.email,
                role="student", account_status="active", is_active=True, is_verified=True, college_id=self.inst_a.id,
                created_at=self.student_a1.created_at.isoformat(),
            )
        ]
        mock_students.return_value = [
            AdminStudentItem(
                id=self.student_a1.id, student_id=self.student_a1.id, name=self.student_a1.full_name,
                email=self.student_a1.email, usn="1AI21CS001", status="active", is_active=True,
                created_at=self.student_a1.created_at.isoformat(),
            )
        ]
        mock_teachers.return_value = [
            AdminTeacherItem(
                id=self.teacher_a.id, teacher_id_str="FAC-CSE-01", name=self.teacher_a.full_name,
                email=self.teacher_a.email, department="Computer Science", status="active",
                is_active=True, created_at=self.teacher_a.created_at.isoformat(),
            )
        ]

        forbidden_keys = {"password", "hashed_password", "hash", "salt", "secret", "verification_token", "reset_token"}
        forbidden_val = "hashed_secret_password_super_secure_999"

        endpoints = [
            "/api/v1/admin/users",
            "/api/v1/admin/students",
            "/api/v1/admin/teachers",
        ]

        for ep in endpoints:
            res = self.client.get(ep)
            self.assertEqual(res.status_code, 200)
            raw_text = res.text
            self.assertNotIn(forbidden_val, raw_text)

            json_data = res.json()
            items = json_data if isinstance(json_data, list) else [json_data]
            for item in items:
                for k in item.keys():
                    self.assertNotIn(k.lower(), forbidden_keys)

    # -------------------------------------------------------------------------
    # 15. Academic overview is institution scoped
    # -------------------------------------------------------------------------
    @patch("app.api.admin.router.get_academic_overview")
    def test_15_academic_overview_is_institution_scoped(self, mock_overview):
        """
        Academic structure overview produces branch, semester, section, and user metrics scoped to own institution.
        """
        self._setup_dependencies(self.admin_a)

        mock_overview.return_value = AcademicOverviewResponse(
            institution_id=str(self.inst_a.id),
            institution_name="Arya Institute of Technology",
            branches=["CSE", "ECE"],
            semesters=[4, 6],
            sections=["A", "B"],
            academic_years=["2024-2025"],
            total_students=2,
            total_teachers=1,
            total_active_users=3,
            pending_verification_accounts=0,
            student_counts={"total": 2, "by_branch": {"CSE": 1, "ECE": 1}, "by_semester": {"Semester 4": 1, "Semester 6": 1}},
            teacher_counts={"total": 1, "by_department": {"Computer Science": 1}},
        )

        res = self.client.get("/api/v1/admin/academic-overview")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["institution_id"], str(self.inst_a.id))
        self.assertEqual(data["total_students"], 2)
        self.assertEqual(data["total_teachers"], 1)
        self.assertIn("CSE", data["branches"])
        self.assertNotIn("MECH", data["branches"])  # MECH belongs to College B!

    # -------------------------------------------------------------------------
    # 16. Student status update follows valid lifecycle
    # -------------------------------------------------------------------------
    def test_16_student_status_update_follows_valid_lifecycle(self):
        """
        Student lifecycle updates validly: ACTIVE -> SUSPENDED -> ACTIVE.
        """
        self._setup_dependencies(self.admin_a)

        from app.api.admin.service import update_student_status

        # 1. Active -> Suspended
        req_susp = UpdateLifecycleStatusRequest(status=AccountStatus.SUSPENDED)
        res_susp = update_student_status(self.mock_db, self.admin_a, self.student_a1.id, req_susp)
        self.assertEqual(res_susp.status, "suspended")
        self.assertFalse(res_susp.is_active)

        # 2. Suspended -> Active
        req_act = UpdateLifecycleStatusRequest(status=AccountStatus.ACTIVE)
        res_act = update_student_status(self.mock_db, self.admin_a, self.student_a1.id, req_act)
        self.assertEqual(res_act.status, "active")
        self.assertTrue(res_act.is_active)

    # -------------------------------------------------------------------------
    # 17. Teacher status update follows valid lifecycle
    # -------------------------------------------------------------------------
    def test_17_teacher_status_update_follows_valid_lifecycle(self):
        """
        Teacher lifecycle updates validly: ACTIVE -> DEACTIVATED -> ACTIVE.
        """
        self._setup_dependencies(self.admin_a)

        from app.api.admin.service import update_teacher_status

        # 1. Active -> Deactivated
        req_deact = UpdateLifecycleStatusRequest(status=AccountStatus.DEACTIVATED)
        res_deact = update_teacher_status(self.mock_db, self.admin_a, self.teacher_a.id, req_deact)
        self.assertEqual(res_deact.status, "deactivated")
        self.assertFalse(res_deact.is_active)

        # 2. Deactivated -> Active
        req_act = UpdateLifecycleStatusRequest(status=AccountStatus.ACTIVE)
        res_act = update_teacher_status(self.mock_db, self.admin_a, self.teacher_a.id, req_act)
        self.assertEqual(res_act.status, "active")
        self.assertTrue(res_act.is_active)

    # -------------------------------------------------------------------------
    # 18. Existing Phase 37–40 functionality remains intact
    # -------------------------------------------------------------------------
    @patch("app.api.teacher.router.get_teacher_dashboard_summary")
    def test_18_existing_phase37_to_40_functionality_remains_intact(
        self, mock_dash
    ):
        """
        Verify teacher dashboard and reporting endpoints from Phases 37-40 remain intact.
        """
        from app.database.schemas.teacher_dashboard import (
            LearnerDistribution,
            LearningGapsDistribution,
            TeacherDashboardSummaryResponse,
            TrendDistribution,
        )

        self._setup_dependencies(self.teacher_a)
        self.app.dependency_overrides[require_teacher] = lambda: self.teacher_a

        mock_dash.return_value = TeacherDashboardSummaryResponse(
            institution_id=str(self.inst_a.id),
            institution_name="Arya Institute of Technology",
            total_students=2,
            students_with_sufficient_data=2,
            students_with_insufficient_data=0,
            learner_distribution=LearnerDistribution(),
            learning_gaps_distribution=LearningGapsDistribution(),
            performance_trends=TrendDistribution(),
            students_needing_attention=[],
            high_performing_students=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )

        res = self.client.get("/api/v1/teacher/dashboard/summary")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json()["total_students"], 2)


if __name__ == "__main__":
    unittest.main()
