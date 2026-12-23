"""
app/api/documents/service.py
----------------------------

Document and study resource management service for EDU VISION.
"""

from __future__ import annotations

from pathlib import Path
import uuid

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.ai.vector_store import VectorStore
from app.core.config import settings
from app.core.roles import AccessScope, UserRole
from app.database.models.document import Document
from app.database.models.user import User
from app.database.repositories.document_repository import (
    create_document,
    delete_document,
    get_accessible_documents,
    get_document,
    get_user_documents,
    is_document_accessible,
    update_document_metadata,
)
from app.database.schemas.document import DocumentMetadataUpdate


class DocumentService:
    """
    Business logic for document and resource access control.
    """

    # -----------------------------------------------------------------
    # Create
    # -----------------------------------------------------------------

    @staticmethod
    def create(
        db: Session,
        *,
        owner_id: uuid.UUID,
        filename: str,
        original_name: str,
        file_path: str,
        file_size: int,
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
    ) -> Document:
        """
        Create and persist a document record with full resource metadata.
        """

        return create_document(
            db,
            owner_id=owner_id,
            filename=filename,
            original_name=original_name,
            file_path=file_path,
            file_size=file_size,
            mime_type=mime_type,
            title=title,
            subject=subject,
            semester=semester,
            branch=branch,
            module=module,
            academic_year=academic_year,
            owner_type=owner_type,
            visibility=visibility,
            access_scope=access_scope,
            total_pages=total_pages,
            total_chunks=total_chunks,
            college_id=college_id,
        )

    # -----------------------------------------------------------------
    # Get by ID
    # -----------------------------------------------------------------

    @staticmethod
    def get(
        db: Session,
        *,
        document_id: uuid.UUID,
        current_user: User,
    ) -> Document:
        """
        Get a document if accessible according to the user's role and scopes.
        """

        accessible, document = is_document_accessible(
            db,
            document_id=document_id,
            user=current_user,
        )

        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        if not accessible:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have access to this document.",
            )

        return document

    # -----------------------------------------------------------------
    # List Accessible Documents
    # -----------------------------------------------------------------

    @staticmethod
    def list_accessible(
        db: Session,
        *,
        current_user: User,
        branch: str | None = None,
        semester: str | None = None,
        subject: str | None = None,
        module: int | None = None,
        access_scope: str | None = None,
        mine_only: bool = False,
    ) -> list[Document]:
        """
        Return all documents that the current user is authorized to view.
        """

        return get_accessible_documents(
            db,
            user=current_user,
            branch=branch,
            semester=semester,
            subject=subject,
            module=module,
            access_scope=access_scope,
            mine_only=mine_only,
        )

    @staticmethod
    def list_user_documents(
        db: Session,
        *,
        owner_id: uuid.UUID,
    ) -> list[Document]:
        """
        Return documents uploaded by a specific user (legacy helper).
        """

        return get_user_documents(
            db,
            owner_id,
        )

    # -----------------------------------------------------------------
    # Update Metadata & Access Scope
    # -----------------------------------------------------------------

    @staticmethod
    def update(
        db: Session,
        *,
        document_id: uuid.UUID,
        current_user: User,
        payload: DocumentMetadataUpdate,
    ) -> Document:
        """
        Update resource metadata and access scope.
        Restricted to document owner, institution admin, or super admin.
        """

        document = get_document(db, document_id)
        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        # Authorization check
        can_manage = False
        if current_user.role == UserRole.SUPER_ADMIN:
            can_manage = True
        elif document.owner_id == current_user.id:
            can_manage = True
        elif (
            current_user.role == UserRole.ADMIN
            and document.college_id == current_user.college_id
        ):
            can_manage = True

        if not can_manage:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to update this resource.",
            )

        # Validate access scope & visibility if supplied
        scope_val = payload.access_scope
        if scope_val is not None:
            valid_scopes = {s.value for s in AccessScope}
            if scope_val.lower() not in valid_scopes:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid access_scope '{scope_val}'. Valid: {sorted(valid_scopes)}",
                )
            scope_val = scope_val.lower()
            # Students cannot publish resources beyond PRIVATE scope
            if current_user.role == UserRole.STUDENT and scope_val != AccessScope.PRIVATE.value:
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Students may only set their documents to private scope.",
                )

        vis_val = payload.visibility
        if vis_val is not None:
            valid_vis = {"private", "shared", "public"}
            if vis_val.lower() not in valid_vis:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid visibility '{vis_val}'. Valid: {sorted(valid_vis)}",
                )
            vis_val = vis_val.lower()
            if current_user.role == UserRole.STUDENT and vis_val != "private":
                raise HTTPException(
                    status_code=status.HTTP_403_FORBIDDEN,
                    detail="Students may only set document visibility to private.",
                )

        return update_document_metadata(
            db,
            document,
            title=payload.title,
            subject=payload.subject,
            semester=payload.semester,
            branch=payload.branch,
            module=payload.module,
            academic_year=payload.academic_year,
            access_scope=scope_val,
            visibility=vis_val,
        )

    # -----------------------------------------------------------------
    # Delete
    # -----------------------------------------------------------------

    @staticmethod
    def delete(
        db: Session,
        *,
        document_id: uuid.UUID,
        current_user: User,
    ) -> None:
        """
        Delete a document record, vector embeddings, and physical file.
        Restricted to document owner, institution admin, or super admin.
        """

        document = get_document(db, document_id)
        if document is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        can_manage = False
        if current_user.role == UserRole.SUPER_ADMIN:
            can_manage = True
        elif document.owner_id == current_user.id:
            can_manage = True
        elif (
            current_user.role == UserRole.ADMIN
            and document.college_id == current_user.college_id
        ):
            can_manage = True

        if not can_manage:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to delete this resource.",
            )

        # 1. Delete vector store chunks (Chroma or PGVector)
        vector_store = VectorStore()
        vector_store.delete_document(document.id)

        # 2. Delete from FileStorage (local or S3)
        from app.core.storage import get_file_storage
        storage = get_file_storage()

        if document.storage_key:
            try:
                storage.delete(document.storage_key)
            except Exception:
                pass

        if document.college_id:
            try:
                prefix = f"institutions/{document.college_id}/documents/{document.id}/"
                storage.delete_prefix(prefix)
            except Exception:
                pass

        # Legacy physical PDF file if present
        if document.file_path:
            file_path = Path(document.file_path)
            try:
                if file_path.exists():
                    file_path.unlink()
            except OSError:
                pass

        # Legacy diagram directory cleanup (rooted at settings.UPLOAD_DIR)
        upload_root = Path(settings.UPLOAD_DIR).resolve()
        diagram_dir = (upload_root / "diagrams" / str(document.id)).resolve()
        try:
            diagram_dir.relative_to(upload_root)
            if diagram_dir.exists() and diagram_dir.is_dir():
                import shutil
                shutil.rmtree(diagram_dir)
        except (ValueError, OSError):
            pass

        # 3. Delete PostgreSQL document record
        delete_document(
            db,
            document,
        )