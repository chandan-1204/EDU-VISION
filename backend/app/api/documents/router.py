"""
app/api/documents/router.py
--------------------------------

Document management API for EDU VISION.
"""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.api.auth.dependencies import get_current_active_user
from app.api.documents.service import DocumentService
from app.database.database import get_db
from app.database.models.user import User
from app.database.schemas.document import (
    DocumentListResponse,
    DocumentResponse,
)


router = APIRouter(
    prefix="/documents",
    tags=["Documents"],
)


# ---------------------------------------------------------------------
# List User Documents
# ---------------------------------------------------------------------

@router.get(
    "",
    response_model=DocumentListResponse,
)
def list_documents(
    current_user: User = Depends(
        get_current_active_user
    ),
    db: Session = Depends(get_db),
) -> DocumentListResponse:
    """
    Return documents belonging to the authenticated user.
    """

    documents = DocumentService.list_user_documents(
        db,
        owner_id=current_user.id,
    )

    return DocumentListResponse(
        documents=documents,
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
    current_user: User = Depends(
        get_current_active_user
    ),
    db: Session = Depends(get_db),
) -> DocumentResponse:
    """
    Return a specific document owned by the authenticated user.
    """

    document = DocumentService.get(
        db,
        document_id=document_id,
        owner_id=current_user.id,
    )

    return document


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
    current_user: User = Depends(
        get_current_active_user
    ),
    db: Session = Depends(get_db),
) -> Response:
    """
    Delete a document owned by the authenticated user.
    """

    DocumentService.delete(
        db,
        document_id=document_id,
        owner_id=current_user.id,
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)