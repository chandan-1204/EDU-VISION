"""
app/api/rag/upload_router.py
----------------------------

PDF upload API for EDU VISION.
"""

from fastapi import (
    APIRouter,
    Depends,
    File,
    UploadFile,
)
from sqlalchemy.orm import Session

from app.api.auth.dependencies import (
    get_current_active_user,
)

from app.api.rag.upload_schema import UploadResponse
from app.api.rag.upload_service import UploadService

from app.database.database import get_db
from app.database.models.user import User


router = APIRouter(
    prefix="/rag",
    tags=["RAG Upload"],
)


service = UploadService()


@router.post(
    "/upload",
    response_model=UploadResponse,
)
def upload_pdf(
    file: UploadFile = File(...),
    current_user: User = Depends(
        get_current_active_user
    ),
    db: Session = Depends(get_db),
) -> UploadResponse:
    """
    Upload a PDF and automatically index it.

    Available to authenticated students and teachers.
    """

    return service.upload_pdf(
        db=db,
        file=file,
        current_user=current_user,
    )