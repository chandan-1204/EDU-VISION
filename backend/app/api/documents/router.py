"""
app/api/documents/router.py
--------------------------------

Document and study resource management API for EDU VISION.
"""

from __future__ import annotations

import uuid
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.auth.dependencies import get_current_active_user
from app.api.documents.service import DocumentService
from app.core.storage import get_file_storage
from app.database.database import get_db
from app.database.models.user import User
from app.database.schemas.document import (
    DocumentListResponse,
    DocumentMetadataUpdate,
    DocumentResponse,
)


router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


# ---------------------------------------------------------------------
# List Accessible Resources
# ---------------------------------------------------------------------

@router.get(
    "",
    response_model=DocumentListResponse,
)
def list_documents(
    branch: Optional[str] = Query(default=None, description="Filter by branch (e.g. CSE)"),
    semester: Optional[str] = Query(default=None, description="Filter by semester (e.g. 6)"),
    subject: Optional[str] = Query(default=None, description="Filter by subject keyword"),
    module: Optional[int] = Query(default=None, description="Filter by module number"),
    access_scope: Optional[str] = Query(default=None, description="Filter by access scope"),
    mine_only: bool = Query(default=False, description="List only resources uploaded by caller"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    """
    Return all study resources and documents accessible to the authenticated user.
    Enforces institutional boundary, visibility, and curricular matching.
    """

    documents = DocumentService.list_accessible(
        db,
        current_user=current_user,
        branch=branch,
        semester=semester,
        subject=subject,
        module=module,
        access_scope=access_scope,
        mine_only=mine_only,
    )

    return DocumentListResponse(
        documents=[DocumentResponse.from_document(doc) for doc in documents],
        total=len(documents),
    )


# ---------------------------------------------------------------------
# Get Document
# ---------------------------------------------------------------------

@router.get(
    "/{document_id}",
    response_model=DocumentResponse,
)
def get_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    """
    Return a specific document if accessible to the authenticated user.
    """

    document = DocumentService.get(
        db,
        document_id=document_id,
        current_user=current_user,
    )

    return DocumentResponse.from_document(document)


# ---------------------------------------------------------------------
# Update Document Metadata & Access Scope
# ---------------------------------------------------------------------

@router.patch(
    "/{document_id}",
    response_model=DocumentResponse,
)
def update_document_metadata(
    document_id: uuid.UUID,
    payload: DocumentMetadataUpdate,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    """
    Update document metadata or change resource access scope.
    Restricted to document owner, institution admin, or super admin.
    """

    document = DocumentService.update(
        db,
        document_id=document_id,
        current_user=current_user,
        payload=payload,
    )

    return DocumentResponse.from_document(document)


# ---------------------------------------------------------------------
# Delete Document
# ---------------------------------------------------------------------

@router.delete(
    "/{document_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    response_class=Response,
    response_model=None,
)
def delete_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> Response:
    """
    Delete a document and its indexed vector embeddings.
    Restricted to document owner, institution admin, or super admin.
    """

    DocumentService.delete(
        db,
        document_id=document_id,
        current_user=current_user,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------------------------------------------------------------------
# Download Document (Phase 52)
# ---------------------------------------------------------------------

@router.get(
    "/{document_id}/download",
)
def download_document(
    document_id: uuid.UUID,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> StreamingResponse:
    """
    Download a document binary via FileStorage.
    Authoritative access control validates institution and resource scope.
    """

    document = DocumentService.get(
        db,
        document_id=document_id,
        current_user=current_user,
    )

    storage = get_file_storage()
    clean_filename = document.original_name or "document.pdf"
    content_type = document.mime_type or "application/pdf"

    # 1. Try primary storage_key via FileStorage
    if document.storage_key and storage.exists(document.storage_key):
        stream = storage.open_stream(document.storage_key)
        if isinstance(stream, bytes):
            import io
            stream = io.BytesIO(stream)
        elif not hasattr(stream, "read"):
            def iter_chunks():
                for c in stream:
                    yield c
            return StreamingResponse(
                iter_chunks(),
                media_type=content_type,
                headers={"Content-Disposition": f'attachment; filename="{clean_filename}"'},
            )

        return StreamingResponse(
            stream,
            media_type=content_type,
            headers={"Content-Disposition": f'attachment; filename="{clean_filename}"'},
        )

    # 2. Fallback to legacy file_path on local disk
    if document.file_path:
        local_p = Path(document.file_path)
        if local_p.is_file():
            return StreamingResponse(
                open(local_p, "rb"),
                media_type=content_type,
                headers={"Content-Disposition": f'attachment; filename="{clean_filename}"'},
            )

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Document file content not found in storage.",
    )


# ---------------------------------------------------------------------
# Signed Access URL (Phase 52)
# ---------------------------------------------------------------------

@router.get(
    "/{document_id}/access-url",
)
def get_document_access_url(
    document_id: uuid.UUID,
    expires_in: int = Query(default=3600, ge=60, le=86400, description="Expiration in seconds"),
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> dict[str, str | int]:
    """
    Generate a short-lived pre-signed URL for direct secure object retrieval.
    """

    document = DocumentService.get(
        db,
        document_id=document_id,
        current_user=current_user,
    )

    if not document.storage_key:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Document does not have a managed storage key.",
        )

    storage = get_file_storage()
    url = storage.generate_signed_url(
        key=document.storage_key,
        expires_in_seconds=expires_in,
    )

    return {
        "access_url": url,
        "expires_in": expires_in,
        "storage_backend": storage.backend_name,
    }