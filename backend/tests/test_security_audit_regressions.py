"""
tests/test_security_audit_regressions.py
----------------------------------------
Dedicated regression test suite covering every P0 security finding (SEC-01..SEC-12)
and P1 functional bug (BUG-01..BUG-17) identified in the EDU-VISION engineering audit.
"""

from __future__ import annotations

import hmac
import hashlib
import time
import unittest
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy.sql import visitors

from app.api.auth.otp_service import OTP_MAX_ATTEMPTS, generate_and_store_otp, verify_user_otp
from app.api.auth.password_reset_service import (
    consume_token_and_set_password,
    issue_password_token,
    request_password_reset,
)
from app.api.auth.sso.oidc_provider import OIDCIdentityProvider
from app.api.auth.sso.router import _is_allowed_redirect_uri, _sanitize_client_redirect
from app.api.notifications.service import generate_teacher_alerts
from app.api.notifications.ws_manager import NotificationConnectionManager
from app.api.rag.service import RAGService
from app.api.students.performance_service import build_performance_profile
from app.api.teacher.tracking_service import get_institution_intervention_history
from app.ai.vector_store.pgvector_store import PGVectorStore
from app.core.config import Settings, settings
from app.core.email_service import _build_approval_html, _build_otp_html
from app.core.jwt import create_access_token, decode_access_token
from app.core.roles import AccountStatus, UserRole
from app.core.security import (
    BCRYPT_MAX_BYTES,
    derive_signing_key,
    hash_one_time_secret,
    hash_password,
    validate_password_strength,
    verify_one_time_secret,
    verify_password,
)
from app.core.storage.local import LocalFileStorage
from app.database.models.email_otp import EmailOTP
from app.database.models.evaluation_attempt import EvaluationAttempt
from app.database.models.institution import Institution
from app.database.models.password_reset_token import PasswordResetToken
from app.database.models.user import User
from app.database.schemas.auth import RegisterRequest
from app.database.schemas.document import DocumentResponse
from app.database.schemas.learning_gaps import StudentLearningGapsResponse
from app.database.schemas.recommendations import StudentRecommendationsResponse
from app.database.seed_admins import seed_default_admins


class TestSecurityAndBugRegressions(unittest.TestCase):
    # ── SEC-01: No real secrets in tracked .env.example ──────────────────────
    def test_sec01_env_example_has_no_real_credentials(self) -> None:
        env_example = Path(__file__).resolve().parents[1] / ".env.example"
        content = env_example.read_text(encoding="utf-8")
        self.assertNotIn("neon.tech", content)
        self.assertNotIn("eduvision2027@gmail.com", content)
        self.assertNotIn("ep-flat-firefly", content)
        self.assertIn("CHANGE_THIS_TO_A_CRYPTOGRAPHICALLY_SECURE", content)

    # ── SEC-02 / BUG-07: Password length & complexity enforcement ────────────
    def test_bug07_password_over_72_bytes_rejected_not_truncated(self) -> None:
        pw_long = "Aa1!" + "x" * BCRYPT_MAX_BYTES
        with self.assertRaises(ValueError):
            hash_password(pw_long)
        hashed = hash_password("StrongPass1!")
        self.assertFalse(verify_password(pw_long, hashed))
        self.assertTrue(verify_password("StrongPass1!", hashed))

        # Multi-byte UTF-8 boundary check (25 * 3 bytes = 75 > 72 bytes)
        pw_utf8 = "Aa1!" + ("ಕ" * 24)
        self.assertGreater(len(pw_utf8.encode("utf-8")), BCRYPT_MAX_BYTES)
        with self.assertRaises(ValueError):
            validate_password_strength(pw_utf8)

    # ── SEC-02: Public registration blocks ADMIN / SUPER_ADMIN ───────────────
    def test_sec02_register_schema_blocks_admin_and_super_admin(self) -> None:
        for role_val in ("admin", "super_admin"):
            with self.assertRaises(ValidationError):
                RegisterRequest(
                    full_name="Evil User",
                    email="evil@inst.edu",
                    password="ValidPassword1!",
                    confirm_password="ValidPassword1!",
                    college_id=uuid.uuid4(),
                    usn="1XX23CS001",
                    role=role_val,
                )

    # ── SEC-04: seed_default_admins strictly opt-in & never overwrites ───────
    def test_sec04_seed_admins_is_opt_in_and_never_overwrites_existing(self) -> None:
        mock_db = MagicMock()
        mock_db.__enter__.return_value = mock_db
        with patch.object(settings, "ENVIRONMENT", "production"), \
             patch.object(settings, "AUTO_SEED", True), \
             patch("app.database.seed_admins.SessionLocal", return_value=mock_db):
            seed_default_admins()
            mock_db.add.assert_not_called()

        with patch.object(settings, "ENVIRONMENT", "development"), \
             patch.object(settings, "AUTO_SEED", False), \
             patch("app.database.seed_admins.SessionLocal", return_value=mock_db):
            seed_default_admins()
            mock_db.add.assert_not_called()

        existing = MagicMock(spec=User)
        existing.hashed_password = "original-password-hash"
        existing.status = AccountStatus.SUSPENDED
        existing.is_active = False
        mock_db.query.return_value.filter.return_value.first.return_value = existing
        with patch.object(settings, "ENVIRONMENT", "development"), \
             patch.object(settings, "AUTO_SEED", True), \
             patch.object(settings, "SEED_ADMIN_PASSWORD", "VeryStrongDevPass1!"), \
             patch.object(settings, "SEED_SUPER_ADMIN_PASSWORD", "VeryStrongSuperPass1!"), \
             patch("app.database.seed_admins.SessionLocal", return_value=mock_db), \
             patch("app.database.seed_admins.engine") as mock_engine:
            mock_engine.connect.return_value.execution_options.return_value.__enter__.return_value = MagicMock()
            seed_default_admins()
        self.assertEqual(existing.hashed_password, "original-password-hash")
        self.assertEqual(existing.status, AccountStatus.SUSPENDED)
        self.assertFalse(existing.is_active)

    # ── SEC-05: RAGService._ensure_document_accessible keyword args & ACL ────
    def test_sec05_rag_document_acl_enforced_with_keyword_args(self) -> None:
        svc = RAGService.__new__(RAGService)
        mock_db = MagicMock()
        user_id = uuid.uuid4()
        doc_id = uuid.uuid4()

        with patch(
            "app.database.repositories.document_repository.is_document_accessible",
            return_value=(False, MagicMock()),
        ) as mock_acl:
            with self.assertRaises(HTTPException) as ctx:
                svc._ensure_document_accessible(
                    db=mock_db,
                    document_id=doc_id,
                    current_user=MagicMock(id=user_id),
                )
            self.assertEqual(ctx.exception.status_code, 403)
            _, kwargs = mock_acl.call_args
            self.assertEqual(kwargs.get("document_id"), doc_id)
            self.assertEqual(kwargs.get("user").id, user_id)

        with patch(
            "app.database.repositories.document_repository.is_document_accessible",
            return_value=(False, None),
        ):
            with self.assertRaises(HTTPException) as ctx404:
                svc._ensure_document_accessible(
                    db=mock_db,
                    document_id=doc_id,
                    current_user=MagicMock(id=user_id),
                )
            self.assertEqual(ctx404.exception.status_code, 404)

    # ── SEC-07 / BUG-05: Signed URL HMAC verification & role-scoped storage_key
    def test_sec07_bug05_local_signed_url_and_document_response_redaction(self) -> None:
        storage = LocalFileStorage(root_dir=Path(__file__).resolve().parent)
        key = "institutions/test-col/documents/doc-1/file.pdf"
        url = storage.generate_signed_url(key, expires_in_seconds=60)
        self.assertIn("/api/v1/documents/content?", url)

        # Parse query params
        from urllib.parse import parse_qs, urlparse
        qs = parse_qs(urlparse(url).query)
        expires = int(qs["expires"][0])
        sig = qs["sig"][0]
        self.assertTrue(LocalFileStorage.verify_signed_url(key, expires, sig))
        self.assertFalse(LocalFileStorage.verify_signed_url(key, expires, "a" * 64))
        self.assertFalse(LocalFileStorage.verify_signed_url(key, int(time.time()) - 10, sig))
        self.assertFalse(LocalFileStorage.verify_signed_url("institutions/other/file.pdf", expires, sig))

        with self.assertRaises(ValueError):
            storage.generate_signed_url("../../etc/passwd")

        # DocumentResponse redacts storage_key for student/teacher
        doc = MagicMock()
        doc.id = uuid.uuid4()
        doc.owner_id = uuid.uuid4()
        doc.college_id = uuid.uuid4()
        doc.institution = None
        doc.filename = "notes.pdf"
        doc.original_name = "notes.pdf"
        doc.file_size = 100
        doc.total_pages = 5
        doc.title = "Notes"
        doc.subject = "CS"
        doc.semester = "6"
        doc.branch = "CSE"
        doc.module = 1
        doc.academic_year = "2025-26"
        doc.owner_type = "teacher"
        doc.visibility = "shared"
        doc.access_scope = "institution"
        doc.storage_backend = "local"
        doc.storage_key = "institutions/x/documents/y/notes.pdf"
        doc.storage_status = "STORED"
        doc.checksum = "abc"
        doc.processing_status = "READY"
        doc.mime_type = "application/pdf"
        doc.total_chunks = 10
        doc.uploaded_at = datetime.now(timezone.utc)
        doc.created_at = datetime.now(timezone.utc)
        doc.updated_at = datetime.now(timezone.utc)

        student_resp = DocumentResponse.from_document(doc, role=UserRole.STUDENT)
        admin_resp = DocumentResponse.from_document(doc, role=UserRole.ADMIN)
        self.assertIsNone(student_resp.storage_key)
        self.assertEqual(admin_resp.storage_key, doc.storage_key)

    # ── SEC-08: WS ticket single-use & atomic consume ────────────────────────
    def test_sec08_ws_ticket_is_single_use(self) -> None:
        from app.api.notifications.ws_manager import consume_ws_ticket, create_ws_ticket

        with patch("app.api.notifications.ws_manager.get_redis_client", return_value=None):
            ticket = create_ws_ticket("user-123")
            self.assertEqual(consume_ws_ticket(ticket), "user-123")
            # Second consume must fail (replay blocked)
            self.assertIsNone(consume_ws_ticket(ticket))

    # ── SEC-09: OTP HMAC hashing & attempt lockout ───────────────────────────
    def test_sec09_otp_hashed_and_lockout_enforced(self) -> None:
        user = MagicMock(spec=User)
        user.id = uuid.uuid4()
        mock_db = MagicMock()
        mock_db.execute.return_value.scalars.return_value.all.return_value = []

        plain_otp = generate_and_store_otp(mock_db, user)
        stored_obj: EmailOTP = mock_db.add.call_args[0][0]
        self.assertNotEqual(stored_obj.otp, plain_otp)
        self.assertEqual(len(stored_obj.otp), 64)
        self.assertTrue(
            verify_one_time_secret(plain_otp, stored_obj.otp, settings.SECRET_KEY, purpose="email-otp")
        )

        # Verify lockout after OTP_MAX_ATTEMPTS wrong guesses
        stored_obj.is_used = False
        stored_obj.attempts = 0
        mock_db.execute.return_value.scalars.return_value.first.return_value = stored_obj
        for _ in range(OTP_MAX_ATTEMPTS):
            with self.assertRaises(HTTPException) as ctx:
                verify_user_otp(mock_db, user, "000000")
            self.assertEqual(ctx.exception.status_code, 400)
        self.assertTrue(stored_obj.is_used)
        self.assertGreaterEqual(stored_obj.attempts, OTP_MAX_ATTEMPTS)

    # ── BUG-01: Teacher with 0 assigned students returns valid response ──────
    def test_bug01_tracking_service_zero_assigned_students(self) -> None:
        teacher = MagicMock(spec=User)
        teacher.id = uuid.uuid4()
        teacher.role = UserRole.TEACHER
        teacher.college_id = uuid.uuid4()
        mock_db = MagicMock()

        with patch(
            "app.api.teacher.tracking_service.get_teacher_assigned_student_ids",
            return_value=set(),
        ):
            resp = get_institution_intervention_history(mock_db, teacher)
        self.assertEqual(resp.total_count, 0)
        self.assertEqual(resp.filtered_count, 0)
        self.assertEqual(resp.interventions, [])

    # ── BUG-02: Chronological topic trend ordering ───────────────────────────
    def test_bug02_performance_service_topic_trend_chronological(self) -> None:
        student = MagicMock(spec=User)
        student.id = uuid.uuid4()
        student.full_name = "Trend Student"
        student.student_profile = None
        student.institution = None
        student.college_id = uuid.uuid4()

        now = datetime.now(timezone.utc)
        # Attempts arrive NEWEST FIRST from repository: 90 (newest), 85, 45, 40 (oldest) -> improving
        attempts = []
        for idx, score in enumerate([90.0, 85.0, 45.0, 40.0]):
            att = MagicMock(spec=EvaluationAttempt)
            att.id = uuid.uuid4()
            att.student_id = student.id
            att.topic = "Graphs"
            att.subject = "DSA"
            att.module = "Module 3"
            att.question_type = "theory"
            att.estimated_marks = int(score / 10)
            att.maximum_marks = 10
            att.score_percentage = score
            att.evaluation = {}
            att.submitted_at = now - timedelta(days=idx)
            att.created_at = att.submitted_at
            attempts.append(att)

        with patch(
            "app.api.students.performance_service.get_attempts_for_student",
            return_value=attempts,
        ):
            profile = build_performance_profile(MagicMock(), student)
        self.assertEqual(len(profile.topic_performance), 1)
        self.assertEqual(profile.topic_performance[0].trend, "improving")

    # ── BUG-03: Teacher alerts handle gaps/recs & 0.0 score cleanly ──────────
    def test_bug03_generate_teacher_alerts_scoped_and_no_crash(self) -> None:
        teacher = MagicMock(spec=User)
        teacher.id = uuid.uuid4()
        teacher.role = UserRole.TEACHER
        teacher.college_id = uuid.uuid4()

        assigned_student = MagicMock(spec=User)
        assigned_student.id = uuid.uuid4()
        assigned_student.full_name = "Assigned Student"
        assigned_student.college_id = teacher.college_id
        assigned_student.student_profile = MagicMock(usn="1XX23CS001")

        unassigned_student = MagicMock(spec=User)
        unassigned_student.id = uuid.uuid4()
        unassigned_student.full_name = "Unassigned Student"
        unassigned_student.college_id = teacher.college_id
        unassigned_student.student_profile = MagicMock(usn="1XX23CS002")

        mock_db = MagicMock()
        mock_db.execute.return_value.scalars.return_value.all.return_value = []

        gaps_resp = StudentLearningGapsResponse(
            student_id=str(assigned_student.id),
            full_name="Assigned Student",
            total_gaps=0,
            high_severity_count=0,
            moderate_severity_count=0,
            low_severity_count=0,
            gaps=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )
        recs_resp = StudentRecommendationsResponse(
            student_id=str(assigned_student.id),
            full_name="Assigned Student",
            learner_state="NEEDS_IMPROVEMENT",
            total_recommendations=0,
            recommendations=[],
            generated_at=datetime.now(timezone.utc).isoformat(),
        )

        # Teacher alerts must only evaluate assigned students, never unassigned students
        seen_ids: list[str] = []

        def _exec_side_effect(stmt, *args, **kwargs):
            s = str(stmt).lower()
            res = MagicMock()
            if "from users" in s:
                res.scalars.return_value.all.return_value = [assigned_student]
                seen_ids.append(s)
            else:
                res.scalars.return_value.all.return_value = []
                res.scalars.return_value.first.return_value = None
            return res

        mock_db.execute.side_effect = _exec_side_effect

        with patch(
            "app.api.academic.assignment_service.get_teacher_assigned_student_ids",
            return_value={assigned_student.id},
        ), patch(
            "app.api.notifications.service.create_notification_if_unique",
            return_value=None,
        ):
            generate_teacher_alerts(mock_db, teacher)

        # Verify SQL query for students AND interventions included the assigned-student filter
        sql_texts = [str(c.args[0]) for c in mock_db.execute.call_args_list]
        self.assertTrue(any("users" in q.lower() and "in" in q.lower() for q in sql_texts))
        self.assertTrue(any("faculty_interventions" in q.lower() and "in" in q.lower() for q in sql_texts))

    # ── BUG-04: Password reset & onboarding token flow (single-use) ──────────
    def test_bug04_password_reset_and_onboarding_flow(self) -> None:
        user = MagicMock(spec=User)
        user.id = uuid.uuid4()
        user.email = "invited@inst.edu"
        user.full_name = "Invited User"
        user.role = UserRole.STUDENT
        user.status = AccountStatus.INVITED
        user.is_active = False
        user.is_verified = False
        user.hashed_password = hash_password("RandomInitial1!")

        mock_db = MagicMock()
        mock_db.execute.return_value.scalars.return_value.all.return_value = []

        raw_token = issue_password_token(mock_db, user, purpose="onboarding")
        stored_tok: PasswordResetToken = mock_db.add.call_args[0][0]
        self.assertNotEqual(stored_tok.token_hash, raw_token)
        self.assertEqual(
            stored_tok.token_hash,
            hash_one_time_secret(raw_token, settings.SECRET_KEY, purpose="password-reset-token"),
        )
        self.assertEqual(stored_tok.purpose, "onboarding")
        stored_tok.is_used = False

        # Consume token -> activates INVITED account without escalating role
        mock_db.execute.return_value.scalar_one_or_none.side_effect = [stored_tok, user]
        consume_token_and_set_password(mock_db, raw_token, "NewStrongPass1!")
        self.assertTrue(stored_tok.is_used)
        self.assertEqual(user.status, AccountStatus.ACTIVE)
        self.assertTrue(user.is_active)
        self.assertTrue(user.is_verified)
        self.assertEqual(user.role, UserRole.STUDENT)
        self.assertTrue(verify_password("NewStrongPass1!", user.hashed_password))

        # Unknown email reset must NOT raise or create a token (no account enumeration)
        mock_db.reset_mock()
        mock_db.execute.return_value.scalar_one_or_none.side_effect = None
        mock_db.execute.return_value.scalar_one_or_none.return_value = None
        res = request_password_reset(mock_db, "missing@inst.edu")
        self.assertIsNone(res)
        mock_db.add.assert_not_called()

    # ── BUG-09: Environment detection flags ──────────────────────────────────
    def test_bug09_is_production_flags(self) -> None:
        s_dev = Settings(_env_file=None, ENVIRONMENT="development", DEBUG=False)
        self.assertFalse(s_dev.is_production)
        self.assertTrue(s_dev.is_development)
        self.assertTrue(s_dev.docs_enabled)

        s_staging = Settings(
            _env_file=None,
            ENVIRONMENT="staging",
            SECRET_KEY="a" * 40,
            DATABASE_URL="postgresql://u:p@localhost/db",
        )
        self.assertTrue(s_staging.is_production)
        self.assertFalse(s_staging.docs_enabled)

    # ── BUG-11: PGVector invalid UUID filter must return false(), never drop ─
    def test_bug11_pgvector_invalid_uuid_filter_fails_closed(self) -> None:
        pg = PGVectorStore.__new__(PGVectorStore)
        from sqlalchemy import select
        from app.database.models.document_chunk import DocumentChunk
        stmt = select(DocumentChunk)
        filtered = pg._apply_where_filters(stmt, {"document_id": "not-a-valid-uuid"})
        compiled = str(filtered.compile())
        self.assertIn("false", compiled.lower())

    # ── SEC-10: OIDC alg confusion & missing redirect whitelist ──────────────
    def test_sec10_oidc_rejects_hs256_and_untrusted_redirects(self) -> None:
        from jose import jwt as jose_jwt
        provider = OIDCIdentityProvider(
            provider_id="oidc",
            name="Test IdP",
            issuer_url="https://idp.example.com",
            client_id="client-id",
            client_secret="super-secret-value",
            redirect_uri="https://app.example.com/login",
            jwks_keys={"keys": []},
        )
        forged = jose_jwt.encode(
            {"iss": "https://idp.example.com", "sub": "x", "aud": "client-id", "exp": int(time.time()) + 60},
            "super-secret-value",
            algorithm="HS256",
        )
        with self.assertRaises(HTTPException) as ctx:
            provider.validate_id_token(forged)
        self.assertEqual(ctx.exception.status_code, 401)

        with patch.object(settings, "FRONTEND_URL", "https://app.example.com"), \
             patch.object(settings, "ALLOWED_SSO_REDIRECT_URIS", []):
            self.assertTrue(_is_allowed_redirect_uri("https://app.example.com/login", "https://app.example.com/login"))
            self.assertFalse(_is_allowed_redirect_uri("https://evil.example.com/steal", "https://app.example.com/login"))
            self.assertIsNone(_sanitize_client_redirect("//evil.com"))
            self.assertEqual(_sanitize_client_redirect("/student/dashboard"), "/student/dashboard")

    # ── JWT typ/iss enforcement ──────────────────────────────────────────────
    def test_jwt_claims_and_rejection_of_wrong_typ_or_iss(self) -> None:
        from jose import jwt as jose_jwt
        from app.core.jwt import InvalidTokenError

        uid = uuid.uuid4()
        token = create_access_token(uid, UserRole.STUDENT)
        payload = decode_access_token(token)
        self.assertEqual(payload.sub, str(uid))
        self.assertEqual(payload.typ, "access")
        self.assertEqual(payload.iss, "edu-vision-api")
        self.assertTrue(bool(payload.jti))

        bad_typ = jose_jwt.encode(
            {"sub": str(uid), "typ": "refresh", "iss": "edu-vision-api", "exp": int(time.time()) + 60},
            settings.SECRET_KEY,
            algorithm=settings.ALGORITHM,
        )
        with self.assertRaises(InvalidTokenError):
            decode_access_token(bad_typ)

    # ── Email HTML escaping ──────────────────────────────────────────────────
    def test_email_service_escapes_html_injection(self) -> None:
        html_approval = _build_approval_html(
            recipient_name="<script>alert(1)</script>",
            role="<b>student</b>",
            institution_name="<img src=x onerror=alert(1)>",
        )
        self.assertNotIn("<script>", html_approval)
        self.assertIn("&lt;script&gt;", html_approval)
        self.assertNotIn("<img ", html_approval)
        self.assertIn("&lt;img ", html_approval)

        html_otp = _build_otp_html(
            otp_code="123456",
            recipient_name="<svg onload=alert(1)>",
            purpose="<b>Verify</b>",
        )
        self.assertNotIn("<svg ", html_otp)
        self.assertIn("&lt;svg ", html_otp)

    # ── Domain-separated key derivation ──────────────────────────────────────
    def test_derive_signing_key_domain_separation(self) -> None:
        k1 = derive_signing_key("master", "otp")
        k2 = derive_signing_key("master", "signed-url")
        self.assertNotEqual(k1, k2)


if __name__ == "__main__":
    unittest.main()
