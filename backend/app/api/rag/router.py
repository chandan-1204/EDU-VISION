"""
app/api/rag/router.py
---------------------

RAG API endpoints.

Phase 14: /ask endpoint now accepts optional 'marks' field.
All existing endpoints and their signatures are preserved.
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
    Ask a VTU exam question to the EDU VISION AI system.

    Returns a structured exam-ready answer generated strictly from
    documents accessible to the user.

    Phase 14: Supports optional 'marks' field (5, 6, 7, 8, or 10).
    If marks is omitted, the appropriate level is estimated from the question.

    Response includes:
    - answer: Structured VTU exam answer
    - marks: Marks level used
    - subject: Identified subject area
    - topic: Identified topic
    - question_type: Classified question type
    - important_keywords: Key exam terms
    - sources: Retrieved textbook pages with scores
    - diagrams: Relevant textbook figures (if any)
    """

    return service.ask(
        question=request.question,
        document_id=request.document_id,
        top_k=request.top_k,
        marks=request.marks,
        current_user=current_user,
        db=db,
    )