"""
app/api/rag/router.py
---------------------

RAG API endpoints.
"""

from fastapi import APIRouter

from app.api.rag.schemas import ChatRequest, ChatResponse
from app.api.rag.service import RAGService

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
) -> ChatResponse:
    """
    Ask a question to the EDU VISION AI.
    """

    return service.chat(
        question=request.question,
    )