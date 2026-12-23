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
from app.core.rate_limit import chat_rate_limiter, rag_heavy_rate_limiter
from app.api.rag.schemas import (
    AskRequest,
    AskResponse,
    ChatRequest,
    ChatResponse,
    MockExamRequest,
    MockExamResponse,
    MockEvaluateRequest,
    MockEvaluateResponse,
    TrackPerformanceRequest,
    TrackPerformanceResponse,
    AdaptiveRecommendationsRequest,
    AdaptiveRecommendationsResponse,
    AdaptiveMockExamRequest,
    FullMockExamRequest,
    FullMockEvaluateRequest,
    FullMockEvaluateResponse,
    ExamReadinessRequest,
    ExamReadinessResponse,
    FinalRevisionRequest,
)
from app.api.rag.service import RAGService
from app.database.database import get_db
from app.database.models.user import User

router = APIRouter(
    prefix="/rag",
    tags=["RAG"],
)

_service: RAGService | None = None


def get_rag_service() -> RAGService:
    global _service
    if _service is None:
        _service = RAGService()
    return _service


class _LazyRAGServiceProxy:
    """Keeps backward compatibility for `app.api.rag.router.service` patching without eager model load."""

    def __getattr__(self, name: str):
        return getattr(get_rag_service(), name)


service = _LazyRAGServiceProxy()


@router.post(
    "/chat",
    response_model=ChatResponse,
    dependencies=[Depends(chat_rate_limiter)],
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
        history=request.history,
        current_user=current_user,
        db=db,
    )


@router.post(
    "/ask",
    response_model=AskResponse,
    dependencies=[Depends(rag_heavy_rate_limiter)],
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
    dependencies=[Depends(rag_heavy_rate_limiter)],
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
    dependencies=[Depends(rag_heavy_rate_limiter)],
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


@router.post(
    "/performance/track",
    response_model=TrackPerformanceResponse,
)
def track_performance(
    request: TrackPerformanceRequest,
    current_user: User = Depends(get_current_active_user),
) -> TrackPerformanceResponse:
    """
    Track and summarize student performance across mock examination evaluation attempts.
    """
    res = service.track_student_performance(evaluations=request.evaluations)
    return TrackPerformanceResponse(**res)


@router.post(
    "/adaptive/recommendations",
    response_model=AdaptiveRecommendationsResponse,
)
def get_adaptive_recommendations(
    request: AdaptiveRecommendationsRequest,
    current_user: User = Depends(get_current_active_user),
) -> AdaptiveRecommendationsResponse:
    """
    Generate adaptive study and revision recommendations based on student performance history.
    """
    res = service.get_adaptive_recommendations(
        evaluations=request.evaluations,
        subject=request.subject,
        module=request.module,
    )
    return AdaptiveRecommendationsResponse(**res)


@router.post(
    "/adaptive/mock-exam",
    response_model=MockExamResponse,
    dependencies=[Depends(rag_heavy_rate_limiter)],
)
def generate_adaptive_mock_exam(
    request: AdaptiveMockExamRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> MockExamResponse:
    """
    Generate an adaptive VTU Mock Question Paper targeted to the student's mastery profile.
    """
    res = service.generate_adaptive_mock_exam(
        evaluations=request.evaluations,
        subject=request.subject,
        module=request.module,
        total_marks=request.total_marks or 50,
        num_questions=request.num_questions or 5,
        document_id=request.document_id,
        current_user=current_user,
        db=db,
    )
    return MockExamResponse(**res)


@router.post(
    "/mock-exam/full",
    response_model=MockExamResponse,
    dependencies=[Depends(rag_heavy_rate_limiter)],
)
def generate_full_mock_exam(
    request: FullMockExamRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> MockExamResponse:
    """
    Generate a full 50-mark or 100-mark VTU mock examination paper covering multiple modules.
    """
    res = service.generate_full_mock_exam(
        subject=request.subject or "Computer Vision",
        modules=request.modules,
        total_marks=request.total_marks or 100,
        num_questions=request.num_questions or 10,
        difficulty=request.difficulty or "medium",
        document_id=request.document_id,
        current_user=current_user,
        db=db,
    )
    return MockExamResponse(**res)


@router.post(
    "/mock-exam/full/evaluate",
    response_model=FullMockEvaluateResponse,
    dependencies=[Depends(rag_heavy_rate_limiter)],
)
def evaluate_full_mock_exam(
    request: FullMockEvaluateRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> FullMockEvaluateResponse:
    """
    Evaluate a complete student submission for a full VTU mock examination.
    """
    res = service.evaluate_full_mock_exam(
        exam_paper=request.exam_paper,
        student_answers=request.student_answers,
        document_id=request.document_id,
        current_user=current_user,
        db=db,
    )
    return FullMockEvaluateResponse(**res)


@router.post(
    "/exam/readiness",
    response_model=ExamReadinessResponse,
)
def calculate_exam_readiness(
    request: ExamReadinessRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> ExamReadinessResponse:
    """
    Calculate deterministic VTU exam readiness metrics and improvement priorities.
    """
    res = service.calculate_exam_readiness(
        evaluations=request.evaluations,
        performance_summary=request.performance_summary,
        document_id=request.document_id,
        current_user=current_user,
        db=db,
    )
    return ExamReadinessResponse(**res)


@router.post(
    "/exam/final-revision",
)
def generate_final_revision(
    request: FinalRevisionRequest,
    current_user: User = Depends(get_current_active_user),
    db: Session = Depends(get_db),
) -> dict:
    """
    Generate an evidence-grounded final revision study roadmap.
    """
    return service.generate_final_revision_plan(
        evaluations=request.evaluations,
        document_id=request.document_id,
        current_user=current_user,
        db=db,
    )