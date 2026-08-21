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
    MockExamRequest,
    MockExamResponse,
    MockEvaluateRequest,
    MockEvaluateResponse,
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
    """

    return service.ask(
        question=request.question,
        document_id=request.document_id,
        top_k=request.top_k,
        marks=request.marks,
        current_user=current_user,
        db=db,
    )


@router.post(
    "/mock-exam",
    response_model=MockExamResponse,
)
def generate_mock_exam(
    request: MockExamRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> MockExamResponse:
    """
    Generate a VTU Mock Question Paper based on evidence from authorized documents.
    """

    res = service.generate_mock_exam(
        subject=request.subject,
        module=request.module,
        total_marks=request.total_marks or 50,
        num_questions=request.num_questions or 5,
        marks_per_question=request.marks,
        difficulty=request.difficulty or "medium",
        document_id=request.document_id,
        current_user=current_user,
        db=db,
    )
    return MockExamResponse(**res)


@router.post(
    "/mock-exam/evaluate",
    response_model=MockEvaluateResponse,
)
def evaluate_mock_answer(
    request: MockEvaluateRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> MockEvaluateResponse:
    """
    Evaluate student submitted answer against retrieved textbook context & scheme allocation.
    """

    res = service.evaluate_mock_answer(
        question=request.question,
        maximum_marks=request.maximum_marks,
        student_answer=request.student_answer,
        document_id=request.document_id,
        current_user=current_user,
        db=db,
    )
    return MockEvaluateResponse(**res)