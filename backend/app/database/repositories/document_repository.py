"""
app/database/repositories/document_repository.py
-------------------------------------------------

Database operations and resource access control for the Document model.
"""

from __future__ import annotations

import logging
import uuid
from typing import Optional

from sqlalchemy import and_, or_
from sqlalchemy.orm import Session

logger = logging.getLogger(__name__)

from app.core.roles import AccessScope, UserRole
from app.database.models.document import Document
from app.database.models.student_profile import StudentProfile
from app.database.models.user import User


def create_document(
    db: Session,
    *,
    owner_id: uuid.UUID,
    filename: str,
    original_name: str,
    file_path: str,
    file_size: int,
    document_id: uuid.UUID | None = None,
    mime_type: str = "application/pdf",
    title: str | None = None,
    subject: str | None = None,
    semester: str | None = None,
    branch: str | None = None,
    module: int | None = None,
    academic_year: str | None = None,
    owner_type: str = "student",
    visibility: str = "private",
    access_scope: str = AccessScope.INSTITUTION.value,
    total_pages: int | None = None,
    total_chunks: int | None = None,
    college_id: uuid.UUID | None = None,
    storage_backend: str = "local",
    storage_key: str | None = None,
    checksum: str | None = None,
    storage_status: str = "STORED",
    processing_status: str = "READY",
) -> Document:
    """Create and persist a document record with Phase 32 & Phase 52 metadata."""

    doc_kwargs = {
        "owner_id": owner_id,
        "college_id": college_id,
        "filename": filename,
        "original_name": original_name,
        "file_path": file_path,
        "file_size": file_size,
        "mime_type": mime_type,
        "title": title,
        "subject": subject,
        "semester": semester,
        "branch": branch,
        "module": module,
        "academic_year": academic_year,
        "owner_type": owner_type,
        "visibility": visibility,
        "access_scope": access_scope,
        "total_pages": total_pages,
        "total_chunks": total_chunks,
        "storage_backend": storage_backend,
        "storage_key": storage_key,
        "checksum": checksum,
        "storage_status": storage_status,
        "processing_status": processing_status,
    }
    if document_id is not None:
        doc_kwargs["id"] = document_id

    document = Document(**doc_kwargs)

    db.add(document)
    db.commit()
    db.refresh(document)

    return document


def get_document(
    db: Session,
    document_id: uuid.UUID | str,
) -> Document | None:
    """Get a document by its ID."""

    if isinstance(document_id, str):
        try:
            doc_uuid = uuid.UUID(document_id)
        except ValueError:
            return None
    else:
        doc_uuid = document_id

    return (
        db.query(Document)
        .filter(Document.id == doc_uuid)
        .first()
    )


def get_user_documents(
    db: Session,
    owner_id: uuid.UUID,
) -> list[Document]:
    """Get all documents belonging to a specific owner."""

    return (
        db.query(Document)
        .filter(Document.owner_id == owner_id)
        .order_by(Document.uploaded_at.desc())
        .all()
    )


def _check_document_permission(
    doc: Document | None,
    user: User | None,
    db: Session,
) -> bool:
    """
    Evaluates whether the authenticated user has access to a document.
    Enforces institutional isolation, scope rules, and curricular boundaries.
    """

    if doc is None:
        return False

    # 1. Unauthenticated / anonymous
    if user is None:
        return doc.access_scope == AccessScope.PUBLIC.value or (
            doc.visibility == "public" and doc.college_id is None
        )

    # 2. Super Administrator has global access
    if user.role == UserRole.SUPER_ADMIN:
        return True

    # 3. Document Owner always has access
    if doc.owner_id == user.id:
        return True

    # 4. Private resources are restricted exclusively to owner
    if doc.access_scope == AccessScope.PRIVATE.value or doc.visibility == "private":
        return False

    # 5. Public resources are accessible across all institutions
    if doc.access_scope == AccessScope.PUBLIC.value:
        return True

    # 6. Legacy documents with no college affiliation
    if doc.college_id is None:
        # Safe legacy policy: only accessible to owner, super admin, or public
        return doc.visibility == "public"

    # 7. Institutional boundary enforcement
    if doc.college_id != user.college_id:
        return False

    # 8. College Admin and Teacher have access to non-private resources within their college
    if user.role in (UserRole.ADMIN, UserRole.TEACHER):
        return True

    # 9. Student Access Evaluation
    if user.role == UserRole.STUDENT:
        # Retrieve student profile for branch / semester verification
        student_profile = getattr(user, "student_profile", None)
        if student_profile is None:
            student_profile = (
                db.query(StudentProfile)
                .filter(StudentProfile.user_id == user.id)
                .first()
            )

        scope = doc.access_scope or "institution"

        # INSTITUTION: accessible to any verified student in the same college
        if scope in (AccessScope.INSTITUTION.value, "institution", "shared"):
            return True

        # BRANCH: student must belong to the matching branch
        if scope == AccessScope.BRANCH.value:
            if not doc.branch:
                return True
            if not student_profile or not student_profile.branch:
                return False
            return doc.branch.strip().upper() == student_profile.branch.strip().upper()

        # SEMESTER: student must belong to the matching semester (+ branch if doc specifies it)
        if scope == AccessScope.SEMESTER.value:
            if doc.branch:
                if not student_profile or not student_profile.branch:
                    return False
                if doc.branch.strip().upper() != student_profile.branch.strip().upper():
                    return False

            if doc.semester:
                if not student_profile or student_profile.semester is None:
                    return False
                return str(doc.semester).strip().upper() == str(student_profile.semester).strip().upper()

            return True

        # SUBJECT: student must match semester/branch associated with the subject resource
        if scope == AccessScope.SUBJECT.value:
            if doc.branch:
                if not student_profile or not student_profile.branch:
                    return False
                if doc.branch.strip().upper() != student_profile.branch.strip().upper():
                    return False

            if doc.semester:
                if not student_profile or student_profile.semester is None:
                    return False
                if str(doc.semester).strip().upper() != str(student_profile.semester).strip().upper():
                    return False

            return True

        # MODULE: module-specific resource within a subject/semester/branch
        if scope == AccessScope.MODULE.value:
            if doc.branch:
                if not student_profile or not student_profile.branch:
                    return False
                if doc.branch.strip().upper() != student_profile.branch.strip().upper():
                    return False

            if doc.semester:
                if not student_profile or student_profile.semester is None:
                    return False
                if str(doc.semester).strip().upper() != str(student_profile.semester).strip().upper():
                    return False

            return True

    return False


def get_accessible_document_ids(
    db: Session,
    user_id: uuid.UUID | str | None = None,
    college_id: uuid.UUID | str | None = None,
    user: User | None = None,
) -> list[str]:
    """
    Get all document IDs accessible to the specified user as strings.
    Used by Retriever and RAG pipeline to prevent any data leaks.
    """

    resolved_user = user
    if resolved_user is None and user_id is not None:
        user_uuid = uuid.UUID(str(user_id)) if isinstance(user_id, str) else user_id
        try:
            with db.begin_nested():
                db_user = db.query(User).filter(User.id == user_uuid).first()
            if db_user is not None and isinstance(db_user, User):
                resolved_user = db_user
        except Exception as exc:
            logger.warning("User lookup failed in document_repository: %s", type(exc).__name__)
            resolved_user = None

    # Anonymous / unauthenticated: only public docs (or college-scoped if college_id passed)
    if resolved_user is None:
        resolved_college_uuid = None
        if college_id is not None:
            try:
                resolved_college_uuid = uuid.UUID(str(college_id))
            except (ValueError, AttributeError):
                resolved_college_uuid = None

        conds = [
            Document.access_scope == AccessScope.PUBLIC.value,
            and_(Document.visibility == "public", Document.college_id.is_(None)),
        ]
        if resolved_college_uuid is not None:
            conds.append(
                and_(
                    Document.college_id == resolved_college_uuid,
                    Document.visibility != "private",
                    Document.access_scope != AccessScope.PRIVATE.value,
                )
            )
        if user_id is not None:
            user_uuid = uuid.UUID(str(user_id)) if isinstance(user_id, str) else user_id
            conds.append(Document.owner_id == user_uuid)

        docs = db.query(Document.id).filter(or_(*conds)).all()
        return [str(d.id) for d in docs]

    # Super Admin: all docs
    if resolved_user.role == UserRole.SUPER_ADMIN:
        docs = db.query(Document.id).all()
        return [str(d.id) for d in docs]

    # Retrieve candidate documents:
    # 1. Owned by user
    # 2. Public documents
    # 3. Same college non-private documents
    candidates = (
        db.query(Document)
        .filter(
            or_(
                Document.owner_id == resolved_user.id,
                Document.access_scope == AccessScope.PUBLIC.value,
                and_(
                    Document.college_id == resolved_user.college_id,
                    Document.visibility != "private",
                    Document.access_scope != AccessScope.PRIVATE.value,
                ),
            )
        )
        .all()
    )

    accessible_ids = []
    for doc in candidates:
        if _check_document_permission(doc, resolved_user, db):
            accessible_ids.append(str(doc.id))

    return accessible_ids


def is_document_accessible(
    db: Session,
    document_id: uuid.UUID | str,
    user_id: uuid.UUID | str | None = None,
    college_id: uuid.UUID | str | None = None,
    user: User | None = None,
) -> tuple[bool, Document | None]:
    """
    Check if a document exists and is accessible to a user.
    Returns (is_accessible, document_object).
    """

    doc = get_document(db, document_id)
    if doc is None:
        return False, None

    # Owner check (can be checked directly via user_id or user.id)
    resolved_user_id = user.id if user is not None else user_id
    if resolved_user_id is not None and str(doc.owner_id) == str(resolved_user_id):
        return True, doc

    resolved_user = user
    if resolved_user is None and user_id is not None:
        user_uuid = uuid.UUID(str(user_id)) if isinstance(user_id, str) else user_id
        try:
            with db.begin_nested():
                db_user = db.query(User).filter(User.id == user_uuid).first()
            if db_user is not None and isinstance(db_user, User):
                resolved_user = db_user
        except Exception as exc:
            logger.warning("User lookup failed in document_repository: %s", type(exc).__name__)
            resolved_user = None

    if resolved_user is not None:
        accessible = _check_document_permission(doc, resolved_user, db)
        return accessible, doc

    # Fallback when user object is not available but college_id is provided
    resolved_college_uuid = None
    if college_id is not None:
        try:
            resolved_college_uuid = uuid.UUID(str(college_id))
        except (ValueError, AttributeError):
            resolved_college_uuid = None

    # Private document is strictly restricted to owner
    if (doc.access_scope == AccessScope.PRIVATE.value or doc.visibility == "private") and (
        resolved_user_id is None or str(doc.owner_id) != str(resolved_user_id)
    ):
        return False, doc

    # Public document
    if doc.access_scope == AccessScope.PUBLIC.value or (
        doc.visibility == "public" and doc.college_id is None
    ):
        return True, doc

    # Cross-college isolation when college_id is provided
    if doc.college_id is not None and resolved_college_uuid is not None:
        if doc.college_id != resolved_college_uuid:
            return False, doc
        # Same college and shared/institution document
        doc_scope = doc.access_scope or "institution"
        if (
            doc.visibility in ["shared", "public"]
            or doc.owner_type == "teacher"
            or doc_scope in (AccessScope.INSTITUTION.value, "institution", "shared")
        ):
            return True, doc

    return False, doc


def get_accessible_documents(
    db: Session,
    user: User,
    *,
    branch: str | None = None,
    semester: str | None = None,
    subject: str | None = None,
    module: int | None = None,
    access_scope: str | None = None,
    mine_only: bool = False,
) -> list[Document]:
    """
    Query and return all Document objects accessible to the user,
    with optional filtering by academic metadata.
    """

    if mine_only:
        query = db.query(Document).filter(Document.owner_id == user.id)
    elif user.role == UserRole.SUPER_ADMIN:
        query = db.query(Document)
    else:
        query = db.query(Document).filter(
            or_(
                Document.owner_id == user.id,
                Document.access_scope == AccessScope.PUBLIC.value,
                and_(
                    Document.college_id == user.college_id,
                    Document.visibility != "private",
                    Document.access_scope != AccessScope.PRIVATE.value,
                ),
            )
        )

    if branch:
        query = query.filter(Document.branch == branch)
    if semester:
        query = query.filter(Document.semester == semester)
    if subject:
        query = query.filter(Document.subject.ilike(f"%{subject}%"))
    if module is not None:
        query = query.filter(Document.module == module)
    if access_scope:
        query = query.filter(Document.access_scope == access_scope)

    candidates = query.order_by(Document.uploaded_at.desc()).all()

    # Apply fine-grained permission filter
    return [doc for doc in candidates if _check_document_permission(doc, user, db)]


def update_document_metadata(
    db: Session,
    document: Document,
    *,
    title: str | None = None,
    subject: str | None = None,
    semester: str | None = None,
    branch: str | None = None,
    module: int | None = None,
    academic_year: str | None = None,
    access_scope: str | None = None,
    visibility: str | None = None,
) -> Document:
    """Update metadata and access scope on an existing document."""

    if title is not None:
        document.title = title
    if subject is not None:
        document.subject = subject
    if semester is not None:
        document.semester = semester
    if branch is not None:
        document.branch = branch
    if module is not None:
        document.module = module
    if academic_year is not None:
        document.academic_year = academic_year
    if access_scope is not None:
        document.access_scope = access_scope
    if visibility is not None:
        document.visibility = visibility

    db.commit()
    db.refresh(document)
    return document


def delete_document(
    db: Session,
    document: Document,
) -> None:
    """Delete a document record."""

    db.delete(document)
    db.commit()