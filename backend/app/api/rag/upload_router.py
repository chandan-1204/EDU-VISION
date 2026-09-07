"""
app/api/rag/upload_router.py
----------------------------

PDF upload API for EDU VISION.
"""

from typing import Optional

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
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
    title: Optional[str] = Form(default=None),
    subject: Optional[str] = Form(default=None),
    semester: Optional[str] = Form(default=None),
    branch: Optional[str] = Form(default=None),
    module: Optional[int] = Form(default=None),
    academic_year: Optional[str] = Form(default=None),
    access_scope: Optional[str] = Form(default=None),
    visibility: Optional[str] = Form(default=None),
    current_user: User = Depends(
        get_current_active_user
    ),
    db: Session = Depends(get_db),
) -> UploadResponse:
    """
    Upload a PDF and automatically index it with Phase 32 resource metadata.

    Available to authenticated students and teachers.
    """

    return service.upload_pdf(
        db=db,
        file=file,
        current_user=current_user,
        title=title,
        subject=subject,
        semester=semester,
        branch=branch,
        module=module,
        academic_year=academic_year,
        access_scope=access_scope,
        visibility=visibility,
    )