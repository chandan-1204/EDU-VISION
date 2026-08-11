"""
app/api/rag/router.py
---------------------

RAG API endpoints.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.auth.dependencies import get_current_active_user
from app.api.rag.schemas import (
    AskRequest,
    AskResponse,
    ChatRequest,
    ChatResponse,
)
from app.api.rag.service import RAGService
from app.database.database import get_db
from app.database.models.user import User

router = APIRouter(
    prefix="/rag",
    tags=["RAG"],
)

service = RAGService()


@router.post(
    "/chat",
    response_model=ChatResponse,
)
def chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ChatResponse:
    """
    Ask a question to the EDU VISION AI.
    """

    return service.chat(
        question=request.question,
        document_id=request.document_id,
        current_user=current_user,
        db=db,
    )


@router.post(
    "/ask",
    response_model=AskResponse,
)
def ask(
    request: AskRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> AskResponse:
    """
    Ask a question to the EDU VISION AI system.

    Returns an answer generated strictly from documents accessible to the user.
    """

    return service.ask(
        question=request.question,
        document_id=request.document_id,
        top_k=request.top_k,
        current_user=current_user,
        db=db,
    )