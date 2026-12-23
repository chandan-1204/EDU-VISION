"""
tests/test_phase31_identity_rbac.py
------------------------------------
Phase 31 — Verified Identity, Registration & RBAC Test Suite.

Covers all 22 required security scenarios:
  1.  test_public_registration_creates_student_pending
  2.  test_public_registration_cannot_set_teacher_or_admin_role
  3.  test_public_registration_requires_college_and_usn
  4.  test_public_registration_duplicate_email_rejected
  5.  test_public_registration_duplicate_usn_in_same_college_rejected
  6.  test_public_registration_same_usn_different_colleges_allowed
  7.  test_pending_user_cannot_login
  8.  test_invited_user_cannot_login
  9.  test_otp_verified_user_cannot_login_without_approval
  10. test_suspended_user_cannot_login
  11. test_deactivated_user_cannot_login
  12. test_verify_otp_invalid_code_rejected
  13. test_verify_otp_single_use_enforced
  14. test_verify_otp_expired_code_rejected
  15. test_verify_otp_pending_moves_to_otp_verified
  16. test_verify_otp_invited_moves_to_active
  17. test_resend_otp_generates_new_and_invalidates_previous
  18. test_admin_can_provision_student_as_invited
  19. test_admin_can_provision_teacher_as_invited
  20. test_admin_cannot_provision_for_another_college
  21. test_admin_cannot_modify_super_admin_or_peer_admin
  22. test_admin_can_approve_pending_student_to_active
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import unittest
from unittest.mock import MagicMock, patch
import uuid

from fastapi import FastAPI, HTTPException, status
from fastapi.testclient import TestClient

from app.api.admin.router import router as admin_router
from app.api.auth.dependencies import (
    get_current_active_user,
    require_admin,
    require_super_admin,
)
from app.api.auth.otp_service import (
    OTP_EXPIRE_MINUTES,
    generate_and_store_otp,
    verify_user_otp,
)
from app.api.auth.router import router as auth_router
from app.api.auth.service import (
    authenticate_user,
    get_user_by_email,
    login_user,
    register_user,
    resend_account_otp,
    verify_account_otp,
)
from app.api.institution.router import router as institution_router
from app.core.roles import AccountStatus, UserRole
from app.core.security import hash_password
from app.database.database import get_db
from app.database.models.email_otp import EmailOTP
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.teacher_profile import ApprovalStatus, TeacherProfile
from app.database.models.user import User
from app.database.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    ResendOTPRequest,
    VerifyOTPRequest,
)
from app.database.schemas.provisioning import (
    AdminProvisionRequest,
    StudentProvisionRequest,
    TeacherProvisionRequest,
    UpdateUserStatusRequest,
)
from app.api.admin.service import (
    provision_admin_user,
    provision_student_user,
    provision_teacher_user,
    update_user_status,
)


app = FastAPI()
app.include_router(auth_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")
app.include_router(institution_router, prefix="/api/v1")


class TestPhase31IdentityAndRBAC(unittest.TestCase):
    """
    Comprehensive automated security and RBAC test suite for Phase 31.
    """

    def setUp(self) -> None:
        self.client = TestClient(app)
        self.now = datetime.now(timezone.utc)

        # ── Setup College SZ & College XX ──
        self.college_sz_id = uuid.uuid4()
        self.college_sz = Institution(
            id=self.college_sz_id,
            code="SZ",
            name="Sampoorna Group of Institutions",
            is_active=True,
        )

        self.college_xx_id = uuid.uuid4()
        self.college_xx = Institution(
            id=self.college_xx_id,
            code="XX",
            name="Other College",
            is_active=True,
        )

        # ── Setup Users ──
        # Active Admin in College SZ
        self.admin_sz_id = uuid.uuid4()
        self.admin_sz = User(
            id=self.admin_sz_id,
            email="admin_sz@sampoorna.ac.in",
            full_name="SZ College Admin",
            role=UserRole.ADMIN,
            status=AccountStatus.ACTIVE,
            college_id=self.college_sz_id,
            is_active=True,
            is_verified=True,
            hashed_password=hash_password("AdminPass123!"),
        )
        self.admin_sz.institution = self.college_sz

        # Active Super Admin (unbounded)
        self.super_admin_id = uuid.uuid4()
        self.super_admin = User(
            id=self.super_admin_id,
            email="superadmin@eduvision.ac.in",
            full_name="Global Super Admin",
            role=UserRole.SUPER_ADMIN,
            status=AccountStatus.ACTIVE,
            college_id=None,
            is_active=True,
            is_verified=True,
            hashed_password=hash_password("SuperPass123!"),
        )

        # Active Admin in College XX
        self.admin_xx_id = uuid.uuid4()
        self.admin_xx = User(
            id=self.admin_xx_id,
            email="admin_xx@other.ac.in",
            full_name="XX College Admin",
            role=UserRole.ADMIN,
            status=AccountStatus.ACTIVE,
            college_id=self.college_xx_id,
            is_active=True,
            is_verified=True,
            hashed_password=hash_password("AdminPass123!"),
        )
        self.admin_xx.institution = self.college_xx

        # Mock DB
        self.mock_db = MagicMock()

    def tearDown(self) -> None:
        app.dependency_overrides.clear()

    # =========================================================================
    # Test 1: Public registration creates STUDENT with status PENDING & OTP
    # =========================================================================
    def test_public_registration_creates_student_pending(self) -> None:
        """
        Public registration must create a user with role=STUDENT and status=PENDING.
        StudentProfile must be linked and an OTP generated.
        """
        payload = RegisterRequest(
            full_name="Test Student",
            email="student@sz.edu",
            password="Password123!",
            confirm_password="Password123!",
            college_id=self.college_sz_id,
            usn="1SZ23CI001",
            branch="CSE",
            semester=4,
            section="A",
        )

        # Mock DB behavior: email not found, institution found & active, USN not found
        self.mock_db.execute.side_effect = [
            MagicMock(scalar_one_or_none=MagicMock(return_value=None)),           # email check
            MagicMock(scalar_one_or_none=MagicMock(return_value=self.college_sz)), # institution check
            MagicMock(scalar_one_or_none=MagicMock(return_value=None)),           # usn check
            MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[])))), # active OTPs
        ]

        user_resp = register_user(self.mock_db, payload)

        self.assertEqual(user_resp.role, UserRole.STUDENT)
        self.assertEqual(user_resp.status, AccountStatus.PENDING.value)
        self.assertEqual(user_resp.usn, "1SZ23CI001")
        self.assertEqual(user_resp.college_id, self.college_sz_id)
        # Verify user added to DB has status PENDING
        added_user = self.mock_db.add.call_args_list[0][0][0]
        self.assertIsInstance(added_user, User)
        self.assertEqual(added_user.role, UserRole.STUDENT)
        self.assertEqual(added_user.status, AccountStatus.PENDING)

    # =========================================================================
    # Test 2: Public registration cannot assign TEACHER or ADMIN role
    # =========================================================================
    def test_public_registration_cannot_set_teacher_or_admin_role(self) -> None:
        """
        Public registration must strictly reject ADMIN and SUPER_ADMIN roles at both
        schema validation and service layer (defense-in-depth).
        """
        from pydantic import ValidationError

        for forbidden_role in ("admin", "super_admin", UserRole.ADMIN, UserRole.SUPER_ADMIN):
            with self.assertRaises(ValidationError):
                RegisterRequest(
                    full_name="Attacker Trying To Be Admin",
                    email="attacker@sz.edu",
                    password="Password123!",
                    confirm_password="Password123!",
                    college_id=self.college_sz_id,
                    usn="1SZ23CI999",
                    role=forbidden_role,
                )

        # Defense-in-depth: even if a constructed object bypasses schema validation,
        # register_user() must still refuse ADMIN/SUPER_ADMIN with HTTP 403.
        bypassed_payload = RegisterRequest.model_construct(
            full_name="Attacker Bypassing Schema",
            email="bypass@sz.edu",
            password="Password123!",
            confirm_password="Password123!",
            college_id=self.college_sz_id,
            usn="1SZ23CI998",
            role=UserRole.ADMIN,
        )
        with self.assertRaises(HTTPException) as ctx:
            register_user(self.mock_db, bypassed_payload)
        self.assertEqual(ctx.exception.status_code, 403)

    def test_verify_otp_cannot_activate_invited_admin(self) -> None:
        """
        OTP verification alone must never activate an INVITED ADMIN or SUPER_ADMIN account.
        """
        admin_user = User(
            id=uuid.uuid4(),
            email="invited_admin@sz.edu",
            full_name="Invited Admin",
            role=UserRole.ADMIN,
            status=AccountStatus.INVITED,
            college_id=self.college_sz_id,
            is_verified=False,
        )
        otp_record = EmailOTP(
            id=uuid.uuid4(),
            user_id=admin_user.id,
            otp="112233",
            is_used=False,
            expires_at=self.now + timedelta(minutes=15),
        )
        self.mock_db.execute.side_effect = [
            MagicMock(scalar_one_or_none=MagicMock(return_value=admin_user)),
            MagicMock(scalars=MagicMock(return_value=MagicMock(first=MagicMock(return_value=otp_record)))),
        ]
        with self.assertRaises(HTTPException) as ctx:
            verify_account_otp(self.mock_db, VerifyOTPRequest(email="invited_admin@sz.edu", otp="112233"))
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertNotEqual(admin_user.status, AccountStatus.ACTIVE)

    # =========================================================================
    # Test 3: Public registration requires college_id and usn
    # =========================================================================
    def test_public_registration_requires_college_and_usn(self) -> None:
        """
        Missing college_id or missing USN must be rejected with 400 Bad Request.
        """
        # Missing college_id
        payload_no_college = RegisterRequest(
            full_name="Student No College",
            email="nocollege@sz.edu",
            password="Password123!",
            confirm_password="Password123!",
            college_id=None,
            usn="1SZ23CI001",
        )
        self.mock_db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=None))
        with self.assertRaises(HTTPException) as ctx:
            register_user(self.mock_db, payload_no_college)
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("College is required", ctx.exception.detail)

        # Missing USN
        payload_no_usn = RegisterRequest(
            full_name="Student No USN",
            email="nousn@sz.edu",
            password="Password123!",
            confirm_password="Password123!",
            college_id=self.college_sz_id,
            usn="",
        )
        self.mock_db.execute.side_effect = [
            MagicMock(scalar_one_or_none=MagicMock(return_value=None)),
            MagicMock(scalar_one_or_none=MagicMock(return_value=self.college_sz)),
        ]
        with self.assertRaises(HTTPException) as ctx:
            register_user(self.mock_db, payload_no_usn)
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("USN is required", ctx.exception.detail)

    # =========================================================================
    # Test 4: Public registration duplicate email rejected
    # =========================================================================
    def test_public_registration_duplicate_email_rejected(self) -> None:
        """
        Duplicate email registration must raise 409 Conflict.
        """
        payload = RegisterRequest(
            full_name="Duplicate Email",
            email="existing@sz.edu",
            password="Password123!",
            confirm_password="Password123!",
            college_id=self.college_sz_id,
            usn="1SZ23CI002",
        )
        # Email exists
        self.mock_db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=self.admin_sz))

        with self.assertRaises(HTTPException) as ctx:
            register_user(self.mock_db, payload)
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertIn("Email already registered", ctx.exception.detail)

    # =========================================================================
    # Test 5: Duplicate USN in same college rejected (409 Conflict)
    # =========================================================================
    def test_public_registration_duplicate_usn_in_same_college_rejected(self) -> None:
        """
        Two registrations with the same USN in the same college must raise 409 Conflict.
        """
        payload = RegisterRequest(
            full_name="Duplicate USN Student",
            email="dup_usn@sz.edu",
            password="Password123!",
            confirm_password="Password123!",
            college_id=self.college_sz_id,
            usn="1SZ23CI001",
        )
        existing_profile = StudentProfile(
            id=uuid.uuid4(),
            user_id=uuid.uuid4(),
            college_id=self.college_sz_id,
            usn="1SZ23CI001",
        )

        self.mock_db.execute.side_effect = [
            MagicMock(scalar_one_or_none=MagicMock(return_value=None)),           # email check
            MagicMock(scalar_one_or_none=MagicMock(return_value=self.college_sz)), # institution check
            MagicMock(scalar_one_or_none=MagicMock(return_value=existing_profile)),# usn check -> exists!
        ]

        with self.assertRaises(HTTPException) as ctx:
            register_user(self.mock_db, payload)
        self.assertEqual(ctx.exception.status_code, 409)
        self.assertIn("USN is already registered in this college", ctx.exception.detail)

    # =========================================================================
    # Test 6: Same USN in different colleges allowed (scoped uniqueness)
    # =========================================================================
    def test_public_registration_same_usn_different_colleges_allowed(self) -> None:
        """
        The same USN in College SZ and College XX must be allowed because USN uniqueness is scoped to college.
        """
        payload_sz = RegisterRequest(
            full_name="Student SZ",
            email="sz_student@sz.edu",
            password="Password123!",
            confirm_password="Password123!",
            college_id=self.college_sz_id,
            usn="1XX23CI001",
        )
        payload_xx = RegisterRequest(
            full_name="Student XX",
            email="xx_student@xx.edu",
            password="Password123!",
            confirm_password="Password123!",
            college_id=self.college_xx_id,
            usn="1XX23CI001",
        )

        # Test SZ registration succeeds
        self.mock_db.execute.side_effect = [
            MagicMock(scalar_one_or_none=MagicMock(return_value=None)),
            MagicMock(scalar_one_or_none=MagicMock(return_value=self.college_sz)),
            MagicMock(scalar_one_or_none=MagicMock(return_value=None)),
            MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[])))),
        ]
        resp_sz = register_user(self.mock_db, payload_sz)
        self.assertEqual(resp_sz.usn, "1XX23CI001")
        self.assertEqual(resp_sz.college_id, self.college_sz_id)

        # Test XX registration succeeds with identical USN
        self.mock_db.execute.side_effect = [
            MagicMock(scalar_one_or_none=MagicMock(return_value=None)),
            MagicMock(scalar_one_or_none=MagicMock(return_value=self.college_xx)),
            MagicMock(scalar_one_or_none=MagicMock(return_value=None)),
            MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[])))),
        ]
        resp_xx = register_user(self.mock_db, payload_xx)
        self.assertEqual(resp_xx.usn, "1XX23CI001")
        self.assertEqual(resp_xx.college_id, self.college_xx_id)

    # =========================================================================
    # Test 7: Pending user cannot login (403 Forbidden)
    # =========================================================================
    def test_pending_user_cannot_login(self) -> None:
        """
        User with status PENDING cannot authenticate even with valid password.
        """
        pwd = "ValidPassword123!"
        pending_user = User(
            id=uuid.uuid4(),
            email="pending@sz.edu",
            full_name="Pending Student",
            role=UserRole.STUDENT,
            status=AccountStatus.PENDING,
            college_id=self.college_sz_id,
            is_active=True,
            is_verified=False,
            hashed_password=hash_password(pwd),
        )
        self.mock_db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=pending_user))

        login_req = LoginRequest(email="pending@sz.edu", password=pwd)
        with self.assertRaises(HTTPException) as ctx:
            authenticate_user(self.mock_db, login_req)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("Account pending verification", ctx.exception.detail)

    # =========================================================================
    # Test 8: Invited user cannot login (403 Forbidden)
    # =========================================================================
    def test_invited_user_cannot_login(self) -> None:
        """
        User with status INVITED cannot authenticate until OTP is verified.
        """
        pwd = "ValidPassword123!"
        invited_user = User(
            id=uuid.uuid4(),
            email="invited@sz.edu",
            full_name="Invited Student",
            role=UserRole.STUDENT,
            status=AccountStatus.INVITED,
            college_id=self.college_sz_id,
            is_active=True,
            is_verified=False,
            hashed_password=hash_password(pwd),
        )
        self.mock_db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=invited_user))

        login_req = LoginRequest(email="invited@sz.edu", password=pwd)
        with self.assertRaises(HTTPException) as ctx:
            authenticate_user(self.mock_db, login_req)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("Account pending verification", ctx.exception.detail)

    # =========================================================================
    # Test 9: OTP_VERIFIED user cannot login without admin approval (403 Forbidden)
    # =========================================================================
    def test_otp_verified_user_cannot_login_without_approval(self) -> None:
        """
        Self-registered student who verified OTP but is not yet approved by admin cannot login.
        """
        pwd = "ValidPassword123!"
        otp_verified_user = User(
            id=uuid.uuid4(),
            email="otp_verified@sz.edu",
            full_name="Verified Student",
            role=UserRole.STUDENT,
            status=AccountStatus.OTP_VERIFIED,
            college_id=self.college_sz_id,
            is_active=True,
            is_verified=True,
            hashed_password=hash_password(pwd),
        )
        self.mock_db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=otp_verified_user))

        login_req = LoginRequest(email="otp_verified@sz.edu", password=pwd)
        with self.assertRaises(HTTPException) as ctx:
            authenticate_user(self.mock_db, login_req)
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("Awaiting institution administrator approval", ctx.exception.detail)

    # =========================================================================
    # Test 10: Suspended user cannot login (403 Forbidden)
    # =========================================================================
    def test_suspended_user_cannot_login(self) -> None:
        """
        Suspended user cannot authenticate.
        """
        pwd = "ValidPassword123!"
        suspended_user = User(
            id=uuid.uuid4(),
            email="suspended@sz.edu",
            full_name="Suspended User",
            role=UserRole.STUDENT,
            status=AccountStatus.SUSPENDED,
            college_id=self.college_sz_id,
            is_active=False,
            is_verified=True,
            hashed_password=hash_password(pwd),
        )
        self.mock_db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=suspended_user))

        login_req = LoginRequest(email="suspended@sz.edu", password=pwd)
        with self.assertRaises(HTTPException) as ctx:
            authenticate_user(self.mock_db, login_req)
        self.assertEqual(ctx.exception.status_code, 403)

    # =========================================================================
    # Test 11: Deactivated user cannot login (403 Forbidden)
    # =========================================================================
    def test_deactivated_user_cannot_login(self) -> None:
        """
        Deactivated user cannot authenticate.
        """
        pwd = "ValidPassword123!"
        deactivated_user = User(
            id=uuid.uuid4(),
            email="deactivated@sz.edu",
            full_name="Deactivated User",
            role=UserRole.STUDENT,
            status=AccountStatus.DEACTIVATED,
            college_id=self.college_sz_id,
            is_active=False,
            is_verified=True,
            hashed_password=hash_password(pwd),
        )
        self.mock_db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=deactivated_user))

        login_req = LoginRequest(email="deactivated@sz.edu", password=pwd)
        with self.assertRaises(HTTPException) as ctx:
            authenticate_user(self.mock_db, login_req)
        self.assertEqual(ctx.exception.status_code, 403)

    # =========================================================================
    # Test 12: Verify OTP invalid code rejected (400 Bad Request)
    # =========================================================================
    def test_verify_otp_invalid_code_rejected(self) -> None:
        """
        Submitting an incorrect OTP code must return 400 Bad Request.
        """
        user = User(
            id=uuid.uuid4(),
            email="student@sz.edu",
            full_name="Student",
            role=UserRole.STUDENT,
            status=AccountStatus.PENDING,
            college_id=self.college_sz_id,
        )
        # OTP query returns None (no match)
        self.mock_db.execute.return_value = MagicMock(
            scalars=MagicMock(return_value=MagicMock(first=MagicMock(return_value=None)))
        )

        with self.assertRaises(HTTPException) as ctx:
            verify_user_otp(self.mock_db, user, "999999")
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("Invalid or already used", ctx.exception.detail)

    # =========================================================================
    # Test 13: Verify OTP single use enforced
    # =========================================================================
    def test_verify_otp_single_use_enforced(self) -> None:
        """
        After an OTP is successfully verified, is_used must be True and subsequent attempt rejected.
        """
        user = User(
            id=uuid.uuid4(),
            email="student@sz.edu",
            full_name="Student",
            role=UserRole.STUDENT,
            status=AccountStatus.PENDING,
            college_id=self.college_sz_id,
        )
        otp_record = EmailOTP(
            id=uuid.uuid4(),
            user_id=user.id,
            otp="123456",
            is_used=False,
            expires_at=self.now + timedelta(minutes=15),
        )

        # First verification succeeds and sets is_used = True
        self.mock_db.execute.return_value = MagicMock(
            scalars=MagicMock(return_value=MagicMock(first=MagicMock(return_value=otp_record)))
        )
        result = verify_user_otp(self.mock_db, user, "123456")
        self.assertTrue(result)
        self.assertTrue(otp_record.is_used)

        # Second verification: now query returns None because EmailOTP.is_used == False condition
        self.mock_db.execute.return_value = MagicMock(
            scalars=MagicMock(return_value=MagicMock(first=MagicMock(return_value=None)))
        )
        with self.assertRaises(HTTPException) as ctx:
            verify_user_otp(self.mock_db, user, "123456")
        self.assertEqual(ctx.exception.status_code, 400)

    # =========================================================================
    # Test 14: Verify OTP expired code rejected (400 Bad Request)
    # =========================================================================
    def test_verify_otp_expired_code_rejected(self) -> None:
        """
        OTP record with expires_at in the past must be rejected with 400 Bad Request.
        """
        user = User(
            id=uuid.uuid4(),
            email="student@sz.edu",
            full_name="Student",
            role=UserRole.STUDENT,
            status=AccountStatus.PENDING,
            college_id=self.college_sz_id,
        )
        expired_otp = EmailOTP(
            id=uuid.uuid4(),
            user_id=user.id,
            otp="123456",
            is_used=False,
            expires_at=self.now - timedelta(minutes=5), # expired!
        )
        self.mock_db.execute.return_value = MagicMock(
            scalars=MagicMock(return_value=MagicMock(first=MagicMock(return_value=expired_otp)))
        )

        with self.assertRaises(HTTPException) as ctx:
            verify_user_otp(self.mock_db, user, "123456")
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("expired", ctx.exception.detail.lower())

    # =========================================================================
    # Test 15: Verify OTP transitions PENDING -> OTP_VERIFIED
    # =========================================================================
    def test_verify_otp_pending_moves_to_otp_verified(self) -> None:
        """
        Self-registered student with PENDING status moves to OTP_VERIFIED after OTP verification.
        """
        user = User(
            id=uuid.uuid4(),
            email="pending@sz.edu",
            full_name="Pending Student",
            role=UserRole.STUDENT,
            status=AccountStatus.PENDING,
            college_id=self.college_sz_id,
            is_verified=False,
        )
        otp_record = EmailOTP(
            id=uuid.uuid4(),
            user_id=user.id,
            otp="654321",
            is_used=False,
            expires_at=self.now + timedelta(minutes=15),
        )

        self.mock_db.execute.side_effect = [
            MagicMock(scalar_one_or_none=MagicMock(return_value=user)), # get_user_by_email
            MagicMock(scalars=MagicMock(return_value=MagicMock(first=MagicMock(return_value=otp_record)))), # verify_user_otp
        ]

        resp = verify_account_otp(self.mock_db, VerifyOTPRequest(email="pending@sz.edu", otp="654321"))
        self.assertTrue(resp.success)
        self.assertEqual(resp.status, AccountStatus.OTP_VERIFIED.value)
        self.assertEqual(user.status, AccountStatus.OTP_VERIFIED)
        self.assertTrue(user.is_verified)
        self.assertIn("awaiting administrator approval", resp.message.lower())

    # =========================================================================
    # Test 16: Verify OTP transitions INVITED -> ACTIVE
    # =========================================================================
    def test_verify_otp_invited_moves_to_active(self) -> None:
        """
        Admin pre-provisioned user with INVITED status transitions directly to ACTIVE upon OTP verification.
        """
        user = User(
            id=uuid.uuid4(),
            email="invited@sz.edu",
            full_name="Invited Teacher",
            role=UserRole.TEACHER,
            status=AccountStatus.INVITED,
            college_id=self.college_sz_id,
            is_verified=False,
        )
        otp_record = EmailOTP(
            id=uuid.uuid4(),
            user_id=user.id,
            otp="112233",
            is_used=False,
            expires_at=self.now + timedelta(minutes=15),
        )

        self.mock_db.execute.side_effect = [
            MagicMock(scalar_one_or_none=MagicMock(return_value=user)),
            MagicMock(scalars=MagicMock(return_value=MagicMock(first=MagicMock(return_value=otp_record)))),
        ]

        resp = verify_account_otp(self.mock_db, VerifyOTPRequest(email="invited@sz.edu", otp="112233"))
        self.assertTrue(resp.success)
        self.assertEqual(resp.status, AccountStatus.ACTIVE.value)
        self.assertEqual(user.status, AccountStatus.ACTIVE)
        self.assertTrue(user.is_verified)
        self.assertIn("now active", resp.message.lower())

    # =========================================================================
    # Test 17: Resend OTP generates new and invalidates previous
    # =========================================================================
    def test_resend_otp_generates_new_and_invalidates_previous(self) -> None:
        """
        Resend OTP invalidates existing unused OTPs and generates a new one.
        """
        user = User(
            id=uuid.uuid4(),
            email="pending@sz.edu",
            full_name="Student",
            role=UserRole.STUDENT,
            status=AccountStatus.PENDING,
            college_id=self.college_sz_id,
        )
        old_otp = EmailOTP(
            id=uuid.uuid4(),
            user_id=user.id,
            otp="111111",
            is_used=False,
            expires_at=self.now + timedelta(minutes=10),
        )

        self.mock_db.execute.side_effect = [
            MagicMock(scalar_one_or_none=MagicMock(return_value=user)), # get_user_by_email
            MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[old_otp])))), # generate_and_store_otp
        ]

        resp = resend_account_otp(self.mock_db, ResendOTPRequest(email="pending@sz.edu"))
        self.assertTrue(resp.success)
        self.assertTrue(old_otp.is_used) # previous invalidated!
        self.assertEqual(resp.status, AccountStatus.PENDING.value)

    # =========================================================================
    # Test 18: Admin can provision student as INVITED
    # =========================================================================
    def test_admin_can_provision_student_as_invited(self) -> None:
        """
        College Admin can provision a student in their college with status=INVITED and OTP.
        """
        payload = StudentProvisionRequest(
            full_name="Provisioned Student",
            email="prov_student@sz.edu",
            usn="1SZ23CI010",
            branch="CSE",
            semester=4,
            section="B",
        )

        self.mock_db.execute.side_effect = [
            MagicMock(scalar_one_or_none=MagicMock(return_value=self.college_sz)), # inst check
            MagicMock(scalar_one_or_none=MagicMock(return_value=None)),           # email check
            MagicMock(scalar_one_or_none=MagicMock(return_value=None)),           # usn check
            MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[])))), # active otps
        ]

        user = provision_student_user(self.mock_db, self.admin_sz, payload)
        self.assertEqual(user.role, UserRole.STUDENT)
        self.assertEqual(user.status, AccountStatus.INVITED)
        self.assertEqual(user.college_id, self.college_sz_id)
        # Verify student profile created
        added_sp = self.mock_db.add.call_args_list[1][0][0]
        self.assertIsInstance(added_sp, StudentProfile)
        self.assertEqual(added_sp.usn, "1SZ23CI010")

    # =========================================================================
    # Test 19: Admin can provision teacher as INVITED
    # =========================================================================
    def test_admin_can_provision_teacher_as_invited(self) -> None:
        """
        College Admin can provision a teacher in their college with status=INVITED and approved teacher profile.
        """
        payload = TeacherProvisionRequest(
            full_name="Dr. Suresh Patil",
            email="suresh@sz.edu",
            teacher_id="VTU-SZ-101",
            department="CSE",
        )

        self.mock_db.execute.side_effect = [
            MagicMock(scalar_one_or_none=MagicMock(return_value=self.college_sz)), # inst check
            MagicMock(scalar_one_or_none=MagicMock(return_value=None)),           # email check
            MagicMock(scalar_one_or_none=MagicMock(return_value=None)),           # teacher_id check
            MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[])))), # active otps
        ]

        user = provision_teacher_user(self.mock_db, self.admin_sz, payload)
        self.assertEqual(user.role, UserRole.TEACHER)
        self.assertEqual(user.status, AccountStatus.INVITED)
        self.assertEqual(user.college_id, self.college_sz_id)
        # Verify teacher profile
        added_tp = self.mock_db.add.call_args_list[1][0][0]
        self.assertIsInstance(added_tp, TeacherProfile)
        self.assertEqual(added_tp.teacher_id, "VTU-SZ-101")
        self.assertEqual(added_tp.approval_status, ApprovalStatus.APPROVED)

    # =========================================================================
    # Test 20: Admin cannot provision for another college
    # =========================================================================
    def test_admin_cannot_provision_for_another_college(self) -> None:
        """
        College Admin cannot provision students or teachers into another college.
        Target college is strictly bounded to caller's college_id.
        """
        payload = StudentProvisionRequest(
            full_name="Target XX Student",
            email="student@xx.edu",
            usn="1XX23CI099",
            college_id=self.college_xx_id, # Attempt to provision into College XX!
        )

        self.mock_db.execute.side_effect = [
            MagicMock(scalar_one_or_none=MagicMock(return_value=self.college_sz)), # Bound to admin's college!
            MagicMock(scalar_one_or_none=MagicMock(return_value=None)),
            MagicMock(scalar_one_or_none=MagicMock(return_value=None)),
            MagicMock(scalars=MagicMock(return_value=MagicMock(all=MagicMock(return_value=[])))),
        ]

        # Should be forced to admin_sz's college (self.college_sz_id), NOT self.college_xx_id
        user = provision_student_user(self.mock_db, self.admin_sz, payload)
        self.assertEqual(user.college_id, self.college_sz_id)
        self.assertNotEqual(user.college_id, self.college_xx_id)

    # =========================================================================
    # Test 21: Admin cannot modify super admin or peer admin (403 Forbidden)
    # =========================================================================
    def test_admin_cannot_modify_super_admin_or_peer_admin(self) -> None:
        """
        College Admin cannot modify status of Super Admin or another Admin in another college.
        """
        # Attempt to modify super admin
        self.mock_db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=self.super_admin))
        with self.assertRaises(HTTPException) as ctx:
            update_user_status(
                self.mock_db,
                self.admin_sz,
                self.super_admin_id,
                UpdateUserStatusRequest(status=AccountStatus.SUSPENDED),
            )
        self.assertEqual(ctx.exception.status_code, 403)
        self.assertIn("super administrator", ctx.exception.detail.lower())

        # Attempt to modify admin from College XX
        self.mock_db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=self.admin_xx))
        with self.assertRaises(HTTPException) as ctx2:
            update_user_status(
                self.mock_db,
                self.admin_sz,
                self.admin_xx_id,
                UpdateUserStatusRequest(status=AccountStatus.SUSPENDED),
            )
        self.assertEqual(ctx2.exception.status_code, 403)
        self.assertIn("another institution", ctx2.exception.detail.lower())

    # =========================================================================
    # Test 22: Admin can approve pending student to ACTIVE
    # =========================================================================
    def test_admin_can_approve_pending_student_to_active(self) -> None:
        """
        College Admin can approve an OTP_VERIFIED student in their college to ACTIVE status.
        After activation, student can log in.
        """
        pwd = "StudentSecret123!"
        student = User(
            id=uuid.uuid4(),
            email="student_to_approve@sz.edu",
            full_name="Student To Approve",
            role=UserRole.STUDENT,
            status=AccountStatus.OTP_VERIFIED,
            college_id=self.college_sz_id,
            is_active=True,
            is_verified=True,
            hashed_password=hash_password(pwd),
        )

        self.mock_db.execute.return_value = MagicMock(scalar_one_or_none=MagicMock(return_value=student))

        updated_student = update_user_status(
            self.mock_db,
            self.admin_sz,
            student.id,
            UpdateUserStatusRequest(status=AccountStatus.ACTIVE),
        )

        self.assertEqual(updated_student.status, AccountStatus.ACTIVE)
        self.assertTrue(updated_student.is_active)
        self.assertTrue(updated_student.is_verified)

        # Now student can log in successfully!
        auth_user = authenticate_user(
            self.mock_db,
            LoginRequest(email="student_to_approve@sz.edu", password=pwd),
        )
        self.assertEqual(auth_user.id, student.id)
        self.assertEqual(auth_user.status, AccountStatus.ACTIVE)


if __name__ == "__main__":
    unittest.main()
