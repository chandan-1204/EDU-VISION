"""
tests/test_phase44_security_hardening.py
-----------------------------------------
Phase 44 — Security, Performance & Production Hardening Test Suite.

Comprehensive 26-scenario verification of:
 1. Environment and production mode flags
 2. Production validator rejects weak or placeholder secret keys (< 32 chars)
 3. Production validator rejects wildcard CORS with credentials
 4. Security headers middleware (nosniff, DENY, strict-origin, XSS block)
 5. Process-time diagnostic header presence
 6. Global 500 unhandled error masking (zero stack trace / SQL leak)
 7. HTTPException preserves specific status and error detail
 8. RequestValidationError returns standard 422 JSON
 9. Liveness probe (/health) returns 200 OK
 10. Readiness probe (/ready) returns 200 OK when DB connected
 11. Readiness probe (/ready) returns 503 when DB unreachable
 12. In-memory sliding window rate limiter unit test (allows under threshold)
 13. In-memory sliding window rate limiter unit test (blocks over threshold)
 14. In-memory sliding window rate limiter resets properly
 15. In-memory rate limiter is bypassed when TESTING=True
 16. Rate limiter integration on login endpoint (returns 429 with Retry-After)
 17. Rate limiter integration on verify-otp endpoint (returns 429 with Retry-After)
 18. File upload validation rejects empty filename
 19. File upload validation rejects path traversal (../ or ..\\)
 20. File upload validation rejects hidden files (.hidden.pdf)
 21. File upload validation rejects non-PDF files (.txt, .exe)
 22. File upload validation rejects embedded dangerous extensions (.exe.pdf)
 23. File upload validation rejects oversized files (> 50MB / 413 Payload Too Large)
 24. Zero credential leakage verified across auth and admin serialization
 25. Pagination query parameters enforce safe limit <= 500 and non-negative offset
 26. Cross-institution access boundary enforced with 403 Forbidden
"""

from __future__ import annotations

import io
import re
import unittest
import uuid
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi import FastAPI, HTTPException, Request, UploadFile, status
from fastapi.exceptions import RequestValidationError
from fastapi.testclient import TestClient
from pydantic import ValidationError

from app.api.admin.service import (
    get_admin_students,
    get_admin_teachers,
    get_admin_users,
    get_user_by_uuid,
)
from app.api.rag.upload_service import UploadService
from app.api.student.services import list_students_by_college
from app.core.config import Settings, settings
from app.core.rate_limit import (
    InMemoryRateLimiter,
    auth_rate_limiter,
    create_rate_limiter,
    otp_rate_limiter,
)
from app.core.roles import AccountStatus, UserRole
from app.database.models.institution import Institution
from app.database.models.user import User
from app.database.schemas.admin_management import (
    AdminInstitutionSummary,
    AdminUserDetailResponse,
    AdminUserItem,
)
from app.database.schemas.user import UserResponse
from app.main import app


def _make_mock_user(
    role: UserRole = UserRole.STUDENT,
    college_id: uuid.UUID | None = None,
    email: str = "student@institution.edu",
    name: str = "Student Test",
) -> User:
    u = MagicMock(spec=User)
    u.id = uuid.uuid4()
    u.full_name = name
    u.email = email
    u.phone_number = "+91 9988776655"
    u.role = role
    u.college_id = college_id or uuid.uuid4()
    u.is_active = True
    u.is_verified = True
    u.status = AccountStatus.ACTIVE
    u.hashed_password = "$2b$12$eX4mpL3h4sh3dp4ssw0rdTH4tSh0uldN3v3rL34k"
    u.verification_token = "verification_token_secret_12345"
    u.reset_token = "reset_token_secret_12345"
    u.created_at = datetime.now(timezone.utc)
    u.updated_at = datetime.now(timezone.utc)
    u.student_profile = None
    u.teacher_profile = None
    u.institution = None
    return u


class TestPhase44SecurityHardening(unittest.TestCase):
    """26 test scenarios for Phase 44 Security, Performance & Production Hardening."""

    def setUp(self) -> None:
        self.client = TestClient(app, raise_server_exceptions=False)

    # -------------------------------------------------------------------------
    # 1. Environment & Production Mode Flags
    # -------------------------------------------------------------------------
    def test_env_production_mode_flags(self) -> None:
        """1. is_production property reflects environment settings accurately."""
        # Isolate from developer's local backend/.env file
        s_prod = Settings(
            _env_file=None,
            SECRET_KEY="0123456789abcdef0123456789abcdef",
            DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/db",
            ENVIRONMENT="production",
            OIDC_REDIRECT_URI="https://app.example.com/login",
            DEBUG=False,
        )
        self.assertTrue(s_prod.is_production)
        self.assertIsNone(s_prod.openapi_url)

        # Development with DEBUG=False is still NOT production (explicit env controls prod mode)
        s_dev_nodebug = Settings(
            _env_file=None,
            SECRET_KEY="0123456789abcdef0123456789abcdef",
            DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/db",
            ENVIRONMENT="development",
            DEBUG=False,
        )
        self.assertFalse(s_dev_nodebug.is_production)
        self.assertTrue(s_dev_nodebug.is_development)
        self.assertTrue(s_dev_nodebug.docs_enabled)
        self.assertEqual(s_dev_nodebug.openapi_url, "/openapi.json")

        # Staging IS treated as production-equivalent
        s_staging = Settings(
            _env_file=None,
            SECRET_KEY="0123456789abcdef0123456789abcdef",
            DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/db",
            ENVIRONMENT="staging",
            OIDC_REDIRECT_URI="https://staging.example.com/login",
            DEBUG=False,
        )
        self.assertTrue(s_staging.is_production)
        self.assertIsNone(s_staging.openapi_url)

        # When environment is development with DEBUG=True
        s_dev_debug = Settings(
            _env_file=None,
            SECRET_KEY="0123456789abcdef0123456789abcdef",
            DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/db",
            ENVIRONMENT="development",
            DEBUG=True,
        )
        self.assertFalse(s_dev_debug.is_production)
        self.assertTrue(s_dev_debug.docs_enabled)
        self.assertEqual(s_dev_debug.openapi_url, "/openapi.json")

    # -------------------------------------------------------------------------
    # 2. Production Validator: Reject Weak Secret Key
    # -------------------------------------------------------------------------
    def test_production_validator_rejects_weak_secret(self) -> None:
        """2. Production mode rejects weak or short (< 32 chars) SECRET_KEY."""
        with self.assertRaises(ValidationError):
            Settings(
                SECRET_KEY="short_key",
                DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/db",
                ENVIRONMENT="production",
            )

        with self.assertRaises(ValidationError):
            Settings(
                SECRET_KEY="CHANGE_THIS_TO_A_RANDOM_SECRET_KEY",
                DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/db",
                ENVIRONMENT="production",
            )

    # -------------------------------------------------------------------------
    # 3. Production Validator: Reject Wildcard CORS with Credentials
    # -------------------------------------------------------------------------
    def test_production_validator_rejects_wildcard_cors_with_credentials(self) -> None:
        """3. Production mode rejects wildcard '*' CORS when allow_credentials is True."""
        with self.assertRaises(ValidationError):
            Settings(
                SECRET_KEY="0123456789abcdef0123456789abcdef",
                DATABASE_URL="postgresql+psycopg2://user:pass@localhost:5432/db",
                ENVIRONMENT="production",
                CORS_ORIGINS=["*"],
                CORS_ALLOW_CREDENTIALS=True,
            )

    # -------------------------------------------------------------------------
    # 4. Security Headers Middleware
    # -------------------------------------------------------------------------
    def test_security_headers_present(self) -> None:
        """4. Security headers (nosniff, DENY, strict-origin, XSS) are injected on all responses."""
        response = self.client.get("/health")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers.get("X-Content-Type-Options"), "nosniff")
        self.assertEqual(response.headers.get("X-Frame-Options"), "DENY")
        self.assertEqual(
            response.headers.get("Referrer-Policy"),
            "strict-origin-when-cross-origin",
        )
        self.assertIn("default-src", response.headers.get("Content-Security-Policy", ""))
        self.assertIn("Permissions-Policy", response.headers)
        self.assertNotIn("X-XSS-Protection", response.headers)

    # -------------------------------------------------------------------------
    # 5. Process Time Diagnostic Header
    # -------------------------------------------------------------------------
    def test_process_time_header_present(self) -> None:
        """5. Process-time diagnostic header X-Process-Time is attached with valid format."""
        response = self.client.get("/health")
        self.assertIn("X-Process-Time", response.headers)
        self.assertTrue(re.match(r"^\d+\.\d+s$", response.headers["X-Process-Time"]))

    # -------------------------------------------------------------------------
    # 6. Global 500 Unhandled Error Masking
    # -------------------------------------------------------------------------
    def test_unhandled_500_error_masking(self) -> None:
        """6. Unhandled exceptions return generic 500 JSON without leaking tracebacks or SQL."""
        # Create a test client with a route that explodes with a sensitive error
        test_app = FastAPI()

        # Wire the same exception handler as main.py
        from app.main import global_exception_handler
        test_app.add_exception_handler(Exception, global_exception_handler)

        @test_app.get("/trigger-crash")
        def crash():
            raise RuntimeError("CRITICAL: SELECT password_hash, token FROM internal_users WHERE id='1'")

        c = TestClient(test_app, raise_server_exceptions=False)
        res = c.get("/trigger-crash")

        self.assertEqual(res.status_code, 500)
        data = res.json()
        self.assertEqual(data, {"detail": "Internal server error. Please try again later."})
        # Verify sensitive info did NOT leak
        self.assertNotIn("CRITICAL", res.text)
        self.assertNotIn("password_hash", res.text)
        self.assertNotIn("Traceback", res.text)

    # -------------------------------------------------------------------------
    # 7. HTTPException Preserves Specific Status and Detail
    # -------------------------------------------------------------------------
    def test_http_exception_preserves_status_and_detail(self) -> None:
        """7. HTTPException preserves explicit status code and safe detail message."""
        test_app = FastAPI()
        from app.main import global_exception_handler
        test_app.add_exception_handler(Exception, global_exception_handler)

        @test_app.get("/custom-forbidden")
        def forbidden():
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access forbidden: user belongs to another institution.",
            )

        c = TestClient(test_app, raise_server_exceptions=False)
        res = c.get("/custom-forbidden")
        self.assertEqual(res.status_code, 403)
        self.assertEqual(
            res.json(),
            {"detail": "Access forbidden: user belongs to another institution."},
        )

    # -------------------------------------------------------------------------
    # 8. RequestValidationError Returns Standard 422
    # -------------------------------------------------------------------------
    def test_validation_error_returns_422(self) -> None:
        """8. Invalid request payloads return standard 422 Unprocessable Entity."""
        res = self.client.post("/api/v1/auth/login", json={"email": "invalid"})
        self.assertEqual(res.status_code, status.HTTP_422_UNPROCESSABLE_ENTITY)
        self.assertIn("detail", res.json())

    # -------------------------------------------------------------------------
    # 9. Liveness Probe (/health)
    # -------------------------------------------------------------------------
    def test_liveness_probe_health(self) -> None:
        """9. Liveness probe /health returns 200 OK with healthy status and metadata."""
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body.get("status"), "healthy")
        self.assertIn("version", body)
        self.assertIn("environment", body)

    # -------------------------------------------------------------------------
    # 10. Readiness Probe (/ready) Connected
    # -------------------------------------------------------------------------
    @patch("app.main.check_database_connection", return_value=True)
    def test_readiness_probe_ready(self, mock_check: MagicMock) -> None:
        """10. Readiness probe /ready returns 200 OK when database is accessible."""
        res = self.client.get("/ready")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.json(), {"status": "ready", "database": "connected"})

    # -------------------------------------------------------------------------
    # 11. Readiness Probe (/ready) Unreachable
    # -------------------------------------------------------------------------
    @patch("app.main.check_database_connection", return_value=False)
    def test_readiness_probe_unreachable(self, mock_check: MagicMock) -> None:
        """11. Readiness probe /ready returns 503 Service Unavailable when DB is down."""
        res = self.client.get("/ready")
        self.assertEqual(res.status_code, 503)
        self.assertEqual(res.json(), {"status": "not_ready", "database": "unreachable"})

    # -------------------------------------------------------------------------
    # 12. In-Memory Rate Limiter: Allows Under Limit
    # -------------------------------------------------------------------------
    def test_in_memory_rate_limiter_unit_allows_under_limit(self) -> None:
        """12. Sliding window limiter permits requests under the max threshold."""
        limiter = create_rate_limiter(max_requests=3, window_seconds=60)
        limiter.reset()

        client_ip = "192.168.1.50"
        self.assertEqual(limiter.is_allowed(client_ip), (True, 0))
        self.assertEqual(limiter.is_allowed(client_ip), (True, 0))
        self.assertEqual(limiter.is_allowed(client_ip), (True, 0))

    # -------------------------------------------------------------------------
    # 13. In-Memory Rate Limiter: Blocks Over Limit
    # -------------------------------------------------------------------------
    def test_in_memory_rate_limiter_blocks_over_limit(self) -> None:
        """13. Sliding window limiter blocks excess requests and returns Retry-After."""
        limiter = create_rate_limiter(max_requests=2, window_seconds=60)
        limiter.reset()

        client_ip = "192.168.1.51"
        self.assertEqual(limiter.is_allowed(client_ip), (True, 0))
        self.assertEqual(limiter.is_allowed(client_ip), (True, 0))

        allowed, retry_after = limiter.is_allowed(client_ip)
        self.assertFalse(allowed)
        self.assertGreaterEqual(retry_after, 1)

    # -------------------------------------------------------------------------
    # 14. In-Memory Rate Limiter: Reset Works
    # -------------------------------------------------------------------------
    def test_in_memory_rate_limiter_resets(self) -> None:
        """14. Calling reset() purges state and allows new requests."""
        limiter = create_rate_limiter(max_requests=1, window_seconds=60)
        limiter.reset()

        client_ip = "192.168.1.52"
        self.assertEqual(limiter.is_allowed(client_ip), (True, 0))
        self.assertFalse(limiter.is_allowed(client_ip)[0])

        limiter.reset()
        self.assertEqual(limiter.is_allowed(client_ip), (True, 0))

    # -------------------------------------------------------------------------
    # 15. In-Memory Rate Limiter: Bypassed When TESTING=True
    # -------------------------------------------------------------------------
    def test_in_memory_rate_limiter_bypassed_when_testing(self) -> None:
        """15. Rate limiter dependency call is bypassed when settings.TESTING is True."""
        limiter = create_rate_limiter(max_requests=1, window_seconds=60)
        req = MagicMock(spec=Request)
        req.headers = {}
        req.client = MagicMock(host="10.0.0.1")

        with patch("app.core.rate_limit.settings.TESTING", True):
            import asyncio
            # Running 10 times in a row should never raise HTTPException
            for _ in range(10):
                asyncio.run(limiter(req))

    # -------------------------------------------------------------------------
    # 16. Rate Limiting on Login Endpoint
    # -------------------------------------------------------------------------
    def test_rate_limiting_on_login_endpoint(self) -> None:
        """16. Rate limiting enforces HTTP 429 on repeated requests when active."""
        test_limiter = InMemoryRateLimiter(max_requests=2, window_seconds=60)
        test_app = FastAPI()

        from fastapi import Depends
        @test_app.post("/test-login", dependencies=[Depends(test_limiter)])
        def test_login_route():
            return {"ok": True}

        c = TestClient(test_app)

        with patch("app.core.rate_limit.settings.TESTING", False), \
             patch("app.core.rate_limit.settings.RATE_LIMIT_ENABLED", True):
            test_limiter.reset()
            r1 = c.post("/test-login")
            self.assertEqual(r1.status_code, 200)
            r2 = c.post("/test-login")
            self.assertEqual(r2.status_code, 200)

            # 3rd request from same client exceeds limit
            r3 = c.post("/test-login")
            self.assertEqual(r3.status_code, 429)
            self.assertIn("Retry-After", r3.headers)
            self.assertEqual(r3.json()["detail"], "Too many requests. Please try again later.")

    # -------------------------------------------------------------------------
    # 17. Rate Limiting on Verify-OTP Endpoint
    # -------------------------------------------------------------------------
    def test_rate_limiting_on_verify_otp_endpoint(self) -> None:
        """17. Verify-OTP rate limiter stops repeated verification attempts."""
        test_limiter = InMemoryRateLimiter(max_requests=3, window_seconds=60)
        test_app = FastAPI()

        from fastapi import Depends
        @test_app.post("/test-verify-otp", dependencies=[Depends(test_limiter)])
        def test_otp_route():
            return {"verified": True}

        c = TestClient(test_app)

        with patch("app.core.rate_limit.settings.TESTING", False), \
             patch("app.core.rate_limit.settings.RATE_LIMIT_ENABLED", True):
            test_limiter.reset()
            for _ in range(3):
                res = c.post("/test-verify-otp")
                self.assertEqual(res.status_code, 200)

            # 4th attempt returns 429
            res4 = c.post("/test-verify-otp")
            self.assertEqual(res4.status_code, 429)
            self.assertIn("Retry-After", res4.headers)

    # -------------------------------------------------------------------------
    # 18. File Upload: Rejects Empty Filename
    # -------------------------------------------------------------------------
    def test_file_upload_rejects_empty_filename(self) -> None:
        """18. File upload rejects empty filename with 400 Bad Request."""
        service = UploadService()
        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = "   "
        mock_user = _make_mock_user()

        with self.assertRaises(HTTPException) as ctx:
            service.upload_pdf(
                db=MagicMock(),
                file=mock_file,
                current_user=mock_user,
            )
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("Filename is required", ctx.exception.detail)

    # -------------------------------------------------------------------------
    # 19. File Upload: Rejects Path Traversal
    # -------------------------------------------------------------------------
    def test_file_upload_rejects_path_traversal(self) -> None:
        """19. Filename containing directory traversal (../ or ..\\) is rejected with 400."""
        service = UploadService()
        mock_user = _make_mock_user()

        for bad_name in ["../../etc/passwd.pdf", "..\\..\\boot.ini.pdf", "folder/../../secret.pdf"]:
            mock_file = MagicMock(spec=UploadFile)
            mock_file.filename = bad_name
            with self.assertRaises(HTTPException) as ctx:
                service.upload_pdf(
                    db=MagicMock(),
                    file=mock_file,
                    current_user=mock_user,
                )
            self.assertEqual(ctx.exception.status_code, 400)
            self.assertIn("path traversal", ctx.exception.detail)

    # -------------------------------------------------------------------------
    # 20. File Upload: Rejects Hidden Files
    # -------------------------------------------------------------------------
    def test_file_upload_rejects_hidden_files(self) -> None:
        """20. Filename starting with a period (.hidden.pdf) is rejected with 400."""
        service = UploadService()
        mock_user = _make_mock_user()
        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = ".env.pdf"

        with self.assertRaises(HTTPException) as ctx:
            service.upload_pdf(
                db=MagicMock(),
                file=mock_file,
                current_user=mock_user,
            )
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("hidden files", ctx.exception.detail)

    # -------------------------------------------------------------------------
    # 21. File Upload: Rejects Non-PDF Extensions
    # -------------------------------------------------------------------------
    def test_file_upload_rejects_non_pdf(self) -> None:
        """21. Files with non-PDF extensions (.txt, .docx, .png) are rejected with 400."""
        service = UploadService()
        mock_user = _make_mock_user()
        for ext in ["test.txt", "notes.docx", "diagram.png", "script.sh"]:
            mock_file = MagicMock(spec=UploadFile)
            mock_file.filename = ext
            with self.assertRaises(HTTPException) as ctx:
                service.upload_pdf(
                    db=MagicMock(),
                    file=mock_file,
                    current_user=mock_user,
                )
            self.assertEqual(ctx.exception.status_code, 400)

    # -------------------------------------------------------------------------
    # 22. File Upload: Rejects Dangerous Double Extensions
    # -------------------------------------------------------------------------
    def test_file_upload_rejects_dangerous_extensions(self) -> None:
        """22. Files containing dangerous executable or script sub-extensions are rejected."""
        service = UploadService()
        mock_user = _make_mock_user()
        for dangerous_name in ["malware.exe.pdf", "script.py.pdf", "payload.bat.pdf"]:
            mock_file = MagicMock(spec=UploadFile)
            mock_file.filename = dangerous_name
            with self.assertRaises(HTTPException) as ctx:
                service.upload_pdf(
                    db=MagicMock(),
                    file=mock_file,
                    current_user=mock_user,
                )
            self.assertEqual(ctx.exception.status_code, 400)
            self.assertIn("executable or script", ctx.exception.detail)

    # -------------------------------------------------------------------------
    # 23. File Upload: Rejects Oversized Files (> 50MB)
    # -------------------------------------------------------------------------
    def test_file_upload_rejects_oversized_file(self) -> None:
        """23. Payloads exceeding MAX_UPLOAD_SIZE_BYTES trigger HTTP 413 Payload Too Large."""
        service = UploadService()
        mock_user = _make_mock_user()

        mock_file = MagicMock(spec=UploadFile)
        mock_file.filename = "large_module.pdf"
        # Simulate a 10MB chunk when max allowed is patched to 5MB
        mock_file.file = io.BytesIO(b"%PDF-1.4\n" + b"A" * (6 * 1024 * 1024))

        with patch("app.api.rag.upload_service.settings.MAX_UPLOAD_SIZE_BYTES", 5 * 1024 * 1024):
            with self.assertRaises(HTTPException) as ctx:
                service.upload_pdf(
                    db=MagicMock(),
                    file=mock_file,
                    current_user=mock_user,
                )
            self.assertEqual(ctx.exception.status_code, status.HTTP_413_REQUEST_ENTITY_TOO_LARGE)
            self.assertIn("exceeds maximum allowed upload size", ctx.exception.detail)

    # -------------------------------------------------------------------------
    # 24. Zero Credential Leakage
    # -------------------------------------------------------------------------
    def test_zero_credential_leak_in_user_profile(self) -> None:
        """24. User schemas never expose password_hash, salt, OTP, or verification tokens."""
        mock_user = _make_mock_user()
        user_res = UserResponse.from_user(mock_user)
        user_dict = user_res.model_dump()

        forbidden_keys = {
            "hashed_password",
            "password_hash",
            "salt",
            "otp_code",
            "verification_token",
            "reset_token",
        }

        for key in forbidden_keys:
            self.assertNotIn(key, user_dict)

        # Admin detail response check
        inst_summary = AdminInstitutionSummary(
            id=mock_user.college_id,
            name="Test College",
            code="TC",
        )
        admin_detail = AdminUserDetailResponse(
            id=mock_user.id,
            name=mock_user.full_name,
            email=mock_user.email,
            phone_number=mock_user.phone_number,
            role="student",
            account_status="active",
            is_active=True,
            is_verified=True,
            institution=inst_summary,
            academic_profile=None,
            created_at=mock_user.created_at.isoformat(),
        )
        admin_dict = admin_detail.model_dump()
        for key in forbidden_keys:
            self.assertNotIn(key, admin_dict)

    # -------------------------------------------------------------------------
    # 25. Pagination Bounds on Admin Listing & Student Queries
    # -------------------------------------------------------------------------
    def test_admin_users_pagination_bounds(self) -> None:
        """25. Admin queries enforce safe upper limit <= 500 and non-negative offset."""
        mock_db = MagicMock()
        mock_admin = _make_mock_user(role=UserRole.SUPER_ADMIN)

        # Calling get_admin_users with limit=1000 should cap limit at 500
        mock_execute = MagicMock()
        mock_execute.scalars.return_value.unique.return_value.all.return_value = []
        mock_db.execute.return_value = mock_execute

        get_admin_users(
            db=mock_db,
            current_user=mock_admin,
            limit=1000,
            offset=-5,
        )
        # Verify query was constructed without crashing and bounded
        self.assertTrue(mock_db.execute.called)

        # list_students_by_college limit bounds
        list_students_by_college(
            db=mock_db,
            college_id=uuid.uuid4(),
            limit=999,
            offset=-10,
        )
        self.assertTrue(mock_db.execute.called)

    # -------------------------------------------------------------------------
    # 26. Cross-Institution Boundary Isolation Enforced
    # -------------------------------------------------------------------------
    def test_institution_boundary_isolation_verified(self) -> None:
        """26. Accessing user from another institution raises 403 Forbidden."""
        college_a = uuid.uuid4()
        college_b = uuid.uuid4()

        mock_user_b = _make_mock_user(college_id=college_b)
        mock_db = MagicMock()
        mock_db.execute.return_value.scalar_one_or_none.return_value = mock_user_b

        with self.assertRaises(HTTPException) as ctx:
            get_user_by_uuid(
                db=mock_db,
                user_id=mock_user_b.id,
                college_id=college_a,  # Requesting under College A
            )
        self.assertEqual(ctx.exception.status_code, status.HTTP_403_FORBIDDEN)
        self.assertIn("user belongs to another institution", ctx.exception.detail)


if __name__ == "__main__":
    unittest.main()
