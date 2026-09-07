"""
app/api/documents/router.py
--------------------------------

Document and study resource management API for EDU VISION.
"""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.auth.dependencies import get_current_active_user
from app.api.documents.service import DocumentService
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