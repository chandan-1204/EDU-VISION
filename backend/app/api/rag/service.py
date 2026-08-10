"""
app/api/rag/service.py
----------------------

Business logic for the EDU VISION RAG module.
"""

from __future__ import annotations

from app.ai.rag_pipeline import RAGPipeline
from app.api.rag.schemas import ChatResponse, SourceResponse


class RAGService:
    """
    Service layer for AI chat.
    """

    def __init__(self) -> None:
        self.pipeline = RAGPipeline()

    def chat(
        self,
        question: str,
    ) -> ChatResponse:
        """
        Generate an AI response.
        """

        result = self.pipeline.ask(question)

        sources = [
            SourceResponse(
                source=item["source"],
                page=item["page"],
            )
            for item in result["sources"]
        ]

        return ChatResponse(
            answer=result["answer"],
            sources=sources,
        )