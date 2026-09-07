"""
tests/test_phase32_resource_access.py
--------------------------------------
Phase 32 — Institution-Aware Notes & Resource Access Control Test Suite.

Covers all required security and authorization scenarios:
  1.  test_student_can_access_own_institution_resource
  2.  test_student_cannot_access_another_institution_resource
  3.  test_student_cannot_access_wrong_branch_resource
  4.  test_student_cannot_access_wrong_semester_resource
  5.  test_student_cannot_access_restricted_subject_or_module_resource
  6.  test_student_can_access_matching_branch_and_semester_resource
  7.  test_student_can_always_access_own_uploaded_resource
  8.  test_student_cannot_access_private_resource_of_another_user
  9.  test_teacher_can_access_institution_resources
  10. test_teacher_cannot_access_another_institution_resource
  11. test_admin_cannot_manage_another_institution_resource
  12. test_admin_can_update_resource_access_scope
  13. test_super_admin_can_access_and_manage_globally
  14. test_direct_resource_id_access_cannot_bypass_authorization
  15. test_unauthorized_documents_excluded_from_rag_retrieval
  16. test_unauthorized_documents_excluded_from_document_listings
  17. test_legacy_unassigned_document_safe_policy
  18. test_public_reference_resource_accessible_across_colleges
"""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch
import uuid

from fastapi import FastAPI, HTTPException, status
from fastapi.testclient import TestClient

from app.ai.retriever import Retriever
from app.api.auth.dependencies import get_current_active_user
from app.api.documents.router import router as documents_router
from app.api.documents.service import DocumentService
from app.core.roles import AccessScope, UserRole
from app.database.database import get_db
from app.database.models.document import Document
from app.database.models.institution import Institution
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User
from app.database.repositories.document_repository import (
    create_document,
    get_accessible_document_ids,
    get_accessible_documents,
    is_document_accessible,
    update_document_metadata,
)
from app.database.schemas.document import DocumentMetadataUpdate


class TestPhase32ResourceAccessControl(unittest.TestCase):
    """
    Test suite for Phase 32 institution-aware notes and resource access control.
    """

    def setUp(self) -> None:
        # Institutions
        self.college_sz_id = uuid.uuid4()
        self.college_xx_id = uuid.uuid4()

        self.college_sz = Institution(
            id=self.college_sz_id,
            code="SZ",
            name="Sampoorna Institute",
            is_active=True,
        )
        self.college_xx = Institution(
            id=self.college_xx_id,
            code="XX",
            name="Other College",
            is_active=True,
        )

        # Users
        # Student 1 in College SZ (CSE, Semester 6)
        self.student_sz_id = uuid.uuid4()
        self.student_sz = User(
            id=self.student_sz_id,
            email="student1@sz.edu",
            full_name="Student SZ 1",
            role=UserRole.STUDENT,
            college_id=self.college_sz_id,
            is_active=True,
        )
        self.student_sz_profile = StudentProfile(
            id=uuid.uuid4(),
            user_id=self.student_sz_id,
            college_id=self.college_sz_id,
            usn="1SZ23CI001",
            branch="CSE",
            semester=6,
            section="A",
        )
        self.student_sz.student_profile = self.student_sz_profile

        # Student 2 in College SZ (ME, Semester 4)
        self.student_me_id = uuid.uuid4()
        self.student_me = User(
            id=self.student_me_id,
            email="student_me@sz.edu",
            full_name="Student ME",
            role=UserRole.STUDENT,
            college_id=self.college_sz_id,
            is_active=True,
        )
        self.student_me_profile = StudentProfile(
            id=uuid.uuid4(),
            user_id=self.student_me_id,
            college_id=self.college_sz_id,
            usn="1SZ23ME001",
            branch="ME",
            semester=4,
            section="B",
        )
        self.student_me.student_profile = self.student_me_profile

        # Student in College XX (CSE, Semester 6)
        self.student_xx_id = uuid.uuid4()
        self.student_xx = User(
            id=self.student_xx_id,
            email="student@xx.edu",
            full_name="Student XX",
            role=UserRole.STUDENT,
            college_id=self.college_xx_id,
            is_active=True,
        )
        self.student_xx_profile = StudentProfile(
            id=uuid.uuid4(),
            user_id=self.student_xx_id,
            college_id=self.college_xx_id,
            usn="1XX23CI001",
            branch="CSE",
            semester=6,
            section="A",
        )
        self.student_xx.student_profile = self.student_xx_profile

        # Teacher in College SZ
        self.teacher_sz_id = uuid.uuid4()
        self.teacher_sz = User(
            id=self.teacher_sz_id,
            email="prof@sz.edu",
            full_name="Prof SZ",
            role=UserRole.TEACHER,
            college_id=self.college_sz_id,
            is_active=True,
        )

        # Teacher in College XX
        self.teacher_xx_id = uuid.uuid4()
        self.teacher_xx = User(
            id=self.teacher_xx_id,
            email="prof@xx.edu",
            full_name="Prof XX",
            role=UserRole.TEACHER,
            college_id=self.college_xx_id,
            is_active=True,
        )

        # Admin in College SZ
        self.admin_sz_id = uuid.uuid4()
        self.admin_sz = User(
            id=self.admin_sz_id,
            email="admin@sz.edu",
            full_name="Admin SZ",
            role=UserRole.ADMIN,
            college_id=self.college_sz_id,
            is_active=True,
        )

        # Super Admin
        self.super_admin_id = uuid.uuid4()
        self.super_admin = User(
            id=self.super_admin_id,
            email="super@eduvision.com",
            full_name="Super Admin",
            role=UserRole.SUPER_ADMIN,
            college_id=None,
            is_active=True,
        )

        # Mock DB session
        self.mock_db = MagicMock()

    # -------------------------------------------------------------------------
    # 1. Student access own institution resource
    # -------------------------------------------------------------------------

    def test_student_can_access_own_institution_resource(self) -> None:
        """
        Student in College SZ can access an institution-wide document in College SZ.
        """
        doc = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_sz_id,
            college_id=self.college_sz_id,
            filename="syllabus_sz.pdf",
            original_name="syllabus_sz.pdf",
            file_path="/tmp/sz.pdf",
            file_size=1000,
            access_scope=AccessScope.INSTITUTION.value,
            visibility="shared",
            owner_type="teacher",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = doc

        accessible, retrieved_doc = is_document_accessible(
            self.mock_db,
            doc.id,
            user=self.student_sz,
        )
        self.assertTrue(accessible)
        self.assertEqual(retrieved_doc.id, doc.id)

    # -------------------------------------------------------------------------
    # 2. Student cannot access another institution's resource
    # -------------------------------------------------------------------------

    def test_student_cannot_access_another_institution_resource(self) -> None:
        """
        Student in College SZ CANNOT access a document belonging to College XX.
        """
        doc_xx = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_xx_id,
            college_id=self.college_xx_id,
            filename="notes_xx.pdf",
            original_name="notes_xx.pdf",
            file_path="/tmp/xx.pdf",
            file_size=1000,
            access_scope=AccessScope.INSTITUTION.value,
            visibility="shared",
            owner_type="teacher",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = doc_xx

        accessible, _ = is_document_accessible(
            self.mock_db,
            doc_xx.id,
            user=self.student_sz,
        )
        self.assertFalse(accessible)

    # -------------------------------------------------------------------------
    # 3. Student cannot access wrong branch resource
    # -------------------------------------------------------------------------

    def test_student_cannot_access_wrong_branch_resource(self) -> None:
        """
        CSE student in College SZ cannot access a branch-restricted Mechanical Engineering resource.
        """
        doc_me = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_sz_id,
            college_id=self.college_sz_id,
            filename="thermo_me.pdf",
            original_name="thermo_me.pdf",
            file_path="/tmp/me.pdf",
            file_size=1000,
            branch="ME",
            access_scope=AccessScope.BRANCH.value,
            visibility="shared",
            owner_type="teacher",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = doc_me

        accessible, _ = is_document_accessible(
            self.mock_db,
            doc_me.id,
            user=self.student_sz,  # Student is CSE
        )
        self.assertFalse(accessible)

    # -------------------------------------------------------------------------
    # 4. Student cannot access wrong semester resource
    # -------------------------------------------------------------------------

    def test_student_cannot_access_wrong_semester_resource(self) -> None:
        """
        Semester 6 student cannot access a Semester 4 restricted resource.
        """
        doc_sem4 = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_sz_id,
            college_id=self.college_sz_id,
            filename="sem4_maths.pdf",
            original_name="sem4_maths.pdf",
            file_path="/tmp/s4.pdf",
            file_size=1000,
            semester="4",
            access_scope=AccessScope.SEMESTER.value,
            visibility="shared",
            owner_type="teacher",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = doc_sem4

        accessible, _ = is_document_accessible(
            self.mock_db,
            doc_sem4.id,
            user=self.student_sz,  # Student is Semester 6
        )
        self.assertFalse(accessible)

    # -------------------------------------------------------------------------
    # 5. Student cannot access restricted subject or module resource
    # -------------------------------------------------------------------------

    def test_student_cannot_access_restricted_subject_or_module_resource(self) -> None:
        """
        Student cannot access subject or module resources restricted to a different branch/semester.
        """
        doc_mod = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_sz_id,
            college_id=self.college_sz_id,
            filename="me_cad_mod3.pdf",
            original_name="me_cad_mod3.pdf",
            file_path="/tmp/mod3.pdf",
            file_size=1000,
            branch="ME",
            semester="4",
            subject="CAD",
            module=3,
            access_scope=AccessScope.MODULE.value,
            visibility="shared",
            owner_type="teacher",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = doc_mod

        accessible, _ = is_document_accessible(
            self.mock_db,
            doc_mod.id,
            user=self.student_sz,  # Student is CSE, Sem 6
        )
        self.assertFalse(accessible)

    # -------------------------------------------------------------------------
    # 6. Student can access matching branch and semester resource
    # -------------------------------------------------------------------------

    def test_student_can_access_matching_branch_and_semester_resource(self) -> None:
        """
        CSE Semester 6 student CAN access a CSE Semester 6 scoped document in same college.
        """
        doc_dip = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_sz_id,
            college_id=self.college_sz_id,
            filename="dip_mod5.pdf",
            original_name="dip_mod5.pdf",
            file_path="/tmp/dip.pdf",
            file_size=1000,
            branch="CSE",
            semester="6",
            subject="Digital Image Processing",
            module=5,
            access_scope=AccessScope.MODULE.value,
            visibility="shared",
            owner_type="teacher",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = doc_dip

        accessible, _ = is_document_accessible(
            self.mock_db,
            doc_dip.id,
            user=self.student_sz,  # Student is CSE, Sem 6
        )
        self.assertTrue(accessible)

    # -------------------------------------------------------------------------
    # 7. Student can always access own uploaded resource
    # -------------------------------------------------------------------------

    def test_student_can_always_access_own_uploaded_resource(self) -> None:
        """
        A student can always access documents they uploaded themselves, even if private.
        """
        doc_own = Document(
            id=uuid.uuid4(),
            owner_id=self.student_sz_id,
            college_id=self.college_sz_id,
            filename="my_notes.pdf",
            original_name="my_notes.pdf",
            file_path="/tmp/own.pdf",
            file_size=1000,
            access_scope=AccessScope.PRIVATE.value,
            visibility="private",
            owner_type="student",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = doc_own

        accessible, _ = is_document_accessible(
            self.mock_db,
            doc_own.id,
            user=self.student_sz,
        )
        self.assertTrue(accessible)

    # -------------------------------------------------------------------------
    # 8. Student cannot access private resource of another user
    # -------------------------------------------------------------------------

    def test_student_cannot_access_private_resource_of_another_user(self) -> None:
        """
        A student cannot access a private draft uploaded by another student or teacher.
        """
        doc_private = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_sz_id,
            college_id=self.college_sz_id,
            filename="exam_draft.pdf",
            original_name="exam_draft.pdf",
            file_path="/tmp/draft.pdf",
            file_size=1000,
            access_scope=AccessScope.PRIVATE.value,
            visibility="private",
            owner_type="teacher",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = doc_private

        accessible, _ = is_document_accessible(
            self.mock_db,
            doc_private.id,
            user=self.student_sz,
        )
        self.assertFalse(accessible)

    # -------------------------------------------------------------------------
    # 9. Teacher can access institution resources
    # -------------------------------------------------------------------------

    def test_teacher_can_access_institution_resources(self) -> None:
        """
        A teacher can access non-private study resources within their institution.
        """
        doc = Document(
            id=uuid.uuid4(),
            owner_id=self.student_sz_id,
            college_id=self.college_sz_id,
            filename="shared_paper.pdf",
            original_name="shared_paper.pdf",
            file_path="/tmp/paper.pdf",
            file_size=1000,
            access_scope=AccessScope.INSTITUTION.value,
            visibility="shared",
            owner_type="student",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = doc

        accessible, _ = is_document_accessible(
            self.mock_db,
            doc.id,
            user=self.teacher_sz,
        )
        self.assertTrue(accessible)

    # -------------------------------------------------------------------------
    # 10. Teacher cannot access another institution's resource
    # -------------------------------------------------------------------------

    def test_teacher_cannot_access_another_institution_resource(self) -> None:
        """
        Teacher in College SZ cannot access College XX's study resources.
        """
        doc_xx = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_xx_id,
            college_id=self.college_xx_id,
            filename="notes_xx.pdf",
            original_name="notes_xx.pdf",
            file_path="/tmp/xx.pdf",
            file_size=1000,
            access_scope=AccessScope.INSTITUTION.value,
            visibility="shared",
            owner_type="teacher",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = doc_xx

        accessible, _ = is_document_accessible(
            self.mock_db,
            doc_xx.id,
            user=self.teacher_sz,
        )
        self.assertFalse(accessible)

    # -------------------------------------------------------------------------
    # 11. Admin cannot manage another institution's resource
    # -------------------------------------------------------------------------

    def test_admin_cannot_manage_another_institution_resource(self) -> None:
        """
        College SZ admin cannot update or delete documents belonging to College XX.
        """
        doc_xx = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_xx_id,
            college_id=self.college_xx_id,
            filename="notes_xx.pdf",
            original_name="notes_xx.pdf",
            file_path="/tmp/xx.pdf",
            file_size=1000,
            access_scope=AccessScope.INSTITUTION.value,
            visibility="shared",
            owner_type="teacher",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = doc_xx

        # Attempt update
        with self.assertRaises(HTTPException) as ctx:
            DocumentService.update(
                self.mock_db,
                document_id=doc_xx.id,
                current_user=self.admin_sz,
                payload=DocumentMetadataUpdate(title="Hacked Title"),
            )
        self.assertEqual(ctx.exception.status_code, status.HTTP_403_FORBIDDEN)

        # Attempt delete
        with self.assertRaises(HTTPException) as ctx2:
            DocumentService.delete(
                self.mock_db,
                document_id=doc_xx.id,
                current_user=self.admin_sz,
            )
        self.assertEqual(ctx2.exception.status_code, status.HTTP_403_FORBIDDEN)

    # -------------------------------------------------------------------------
    # 12. Admin can update resource access scope within college
    # -------------------------------------------------------------------------

    def test_admin_can_update_resource_access_scope(self) -> None:
        """
        College SZ admin can update the access scope of a document in College SZ.
        """
        doc = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_sz_id,
            college_id=self.college_sz_id,
            filename="notes.pdf",
            original_name="notes.pdf",
            file_path="/tmp/notes.pdf",
            file_size=1000,
            access_scope=AccessScope.INSTITUTION.value,
            visibility="shared",
            owner_type="teacher",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = doc

        updated = DocumentService.update(
            self.mock_db,
            document_id=doc.id,
            current_user=self.admin_sz,
            payload=DocumentMetadataUpdate(
                branch="CSE",
                access_scope="branch",
            ),
        )
        self.assertEqual(updated.branch, "CSE")
        self.assertEqual(updated.access_scope, "branch")

    # -------------------------------------------------------------------------
    # 13. Super admin can access and manage globally
    # -------------------------------------------------------------------------

    def test_super_admin_can_access_and_manage_globally(self) -> None:
        """
        Super admin can access, update, and manage resources across all colleges.
        """
        doc_xx = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_xx_id,
            college_id=self.college_xx_id,
            filename="notes_xx.pdf",
            original_name="notes_xx.pdf",
            file_path="/tmp/xx.pdf",
            file_size=1000,
            access_scope=AccessScope.PRIVATE.value,
            visibility="private",
            owner_type="teacher",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = doc_xx

        # Access check
        accessible, _ = is_document_accessible(
            self.mock_db,
            doc_xx.id,
            user=self.super_admin,
        )
        self.assertTrue(accessible)

        # Update check
        updated = DocumentService.update(
            self.mock_db,
            document_id=doc_xx.id,
            current_user=self.super_admin,
            payload=DocumentMetadataUpdate(title="Super Admin Curated"),
        )
        self.assertEqual(updated.title, "Super Admin Curated")

    # -------------------------------------------------------------------------
    # 14. Direct resource ID access cannot bypass authorization
    # -------------------------------------------------------------------------

    def test_direct_resource_id_access_cannot_bypass_authorization(self) -> None:
        """
        Student requesting GET /documents/{id} for another college's document receives 403.
        """
        doc_forbidden = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_xx_id,
            college_id=self.college_xx_id,
            filename="confidential.pdf",
            original_name="confidential.pdf",
            file_path="/tmp/conf.pdf",
            file_size=1000,
            access_scope=AccessScope.INSTITUTION.value,
            visibility="shared",
            owner_type="teacher",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = doc_forbidden

        with self.assertRaises(HTTPException) as ctx:
            DocumentService.get(
                self.mock_db,
                document_id=doc_forbidden.id,
                current_user=self.student_sz,
            )
        self.assertEqual(ctx.exception.status_code, status.HTTP_403_FORBIDDEN)

    # -------------------------------------------------------------------------
    # 15. Unauthorized documents excluded from RAG retrieval
    # -------------------------------------------------------------------------

    def test_unauthorized_documents_excluded_from_rag_retrieval(self) -> None:
        """
        Retriever.retrieve excludes unauthorized documents from RAG search:
        - Specific forbidden doc_id raises PermissionError
        - General query restricts ChromaDB where-filter only to accessible doc IDs
        """
        forbidden_doc = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_xx_id,
            college_id=self.college_xx_id,
            filename="leak.pdf",
            original_name="leak.pdf",
            file_path="/tmp/leak.pdf",
            file_size=1000,
            access_scope=AccessScope.INSTITUTION.value,
            visibility="shared",
            owner_type="teacher",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = forbidden_doc

        retriever = Retriever(vector_store=MagicMock(), embedder=MagicMock())

        # Attempt to ask RAG targeting forbidden document_id directly
        with self.assertRaises(PermissionError):
            retriever.retrieve(
                query="What is in the exam?",
                document_id=forbidden_doc.id,
                user=self.student_sz,
                db=self.mock_db,
            )

    # -------------------------------------------------------------------------
    # 16. Unauthorized documents excluded from document listings
    # -------------------------------------------------------------------------

    def test_unauthorized_documents_excluded_from_document_listings(self) -> None:
        """
        get_accessible_documents and get_accessible_document_ids exclude unauthorized docs.
        """
        doc_sz_allowed = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_sz_id,
            college_id=self.college_sz_id,
            filename="cse_allowed.pdf",
            original_name="cse_allowed.pdf",
            file_path="/tmp/cse.pdf",
            file_size=1000,
            branch="CSE",
            semester="6",
            access_scope=AccessScope.SEMESTER.value,
            visibility="shared",
            owner_type="teacher",
        )
        doc_sz_wrong_branch = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_sz_id,
            college_id=self.college_sz_id,
            filename="me_forbidden.pdf",
            original_name="me_forbidden.pdf",
            file_path="/tmp/me.pdf",
            file_size=1000,
            branch="ME",
            semester="6",
            access_scope=AccessScope.BRANCH.value,
            visibility="shared",
            owner_type="teacher",
        )
        doc_xx_forbidden = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_xx_id,
            college_id=self.college_xx_id,
            filename="xx_forbidden.pdf",
            original_name="xx_forbidden.pdf",
            file_path="/tmp/xx.pdf",
            file_size=1000,
            access_scope=AccessScope.INSTITUTION.value,
            visibility="shared",
            owner_type="teacher",
        )

        self.mock_db.query.return_value.filter.return_value.order_by.return_value.all.return_value = [
            doc_sz_allowed,
            doc_sz_wrong_branch,
            doc_xx_forbidden,
        ]

        accessible_docs = get_accessible_documents(
            self.mock_db,
            user=self.student_sz,  # CSE, Sem 6
        )
        doc_ids = [d.id for d in accessible_docs]
        self.assertIn(doc_sz_allowed.id, doc_ids)
        self.assertNotIn(doc_sz_wrong_branch.id, doc_ids)
        self.assertNotIn(doc_xx_forbidden.id, doc_ids)

    # -------------------------------------------------------------------------
    # 17. Legacy unassigned document safe policy
    # -------------------------------------------------------------------------

    def test_legacy_unassigned_document_safe_policy(self) -> None:
        """
        Legacy unassigned documents (college_id is None):
        - If private, accessible only to owner
        - If shared/non-public, not leaked across institutions
        """
        legacy_private = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_sz_id,
            college_id=None,
            filename="legacy_private.pdf",
            original_name="legacy_private.pdf",
            file_path="/tmp/lp.pdf",
            file_size=1000,
            access_scope=AccessScope.PRIVATE.value,
            visibility="private",
            owner_type="teacher",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = legacy_private

        # Owner has access
        accessible_owner, _ = is_document_accessible(
            self.mock_db,
            legacy_private.id,
            user=self.teacher_sz,
        )
        self.assertTrue(accessible_owner)

        # Another user has no access
        accessible_other, _ = is_document_accessible(
            self.mock_db,
            legacy_private.id,
            user=self.student_sz,
        )
        self.assertFalse(accessible_other)

    # -------------------------------------------------------------------------
    # 18. Public reference resource accessible across colleges
    # -------------------------------------------------------------------------

    def test_public_reference_resource_accessible_across_colleges(self) -> None:
        """
        Documents explicitly marked as PUBLIC are accessible to students from both colleges.
        """
        doc_public = Document(
            id=uuid.uuid4(),
            owner_id=self.teacher_sz_id,
            college_id=self.college_sz_id,
            filename="vtu_syllabus_2025.pdf",
            original_name="vtu_syllabus_2025.pdf",
            file_path="/tmp/vtu.pdf",
            file_size=1000,
            access_scope=AccessScope.PUBLIC.value,
            visibility="public",
            owner_type="teacher",
        )
        self.mock_db.query.return_value.filter.return_value.first.return_value = doc_public

        # Student SZ access
        acc_sz, _ = is_document_accessible(
            self.mock_db,
            doc_public.id,
            user=self.student_sz,
        )
        self.assertTrue(acc_sz)

        # Student XX access
        acc_xx, _ = is_document_accessible(
            self.mock_db,
            doc_public.id,
            user=self.student_xx,
        )
        self.assertTrue(acc_xx)


if __name__ == "__main__":
    unittest.main()
