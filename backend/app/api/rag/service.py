"""
app/api/rag/service.py
----------------------

Business logic for the EDU VISION RAG module.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from fastapi import HTTPException, status

from app.ai.rag_pipeline import RAGPipeline
from app.api.rag.schemas import (
    AskResponse,
    AskSourceResponse,
    ChatResponse,
    SourceResponse,
)

if TYPE_CHECKING:
    from sqlalchemy.orm import Session
    from app.database.models.user import User


class RAGService:
    """
    Service layer for AI chat.
    """

    def __init__(self) -> None:
        self.pipeline = RAGPipeline()

    def chat(
        self,
        question: str,
        document_id: UUID | str | None = None,
        current_user: User | None = None,
        db: Session | None = None,
    ) -> ChatResponse:
        """
        Generate an AI response with document security filtering.
        """

        user_id = current_user.id if current_user else None

        try:
            result = self.pipeline.ask(
                question=question,
                document_id=document_id,
                user_id=user_id,
                db=db,
            )
        except PermissionError as exc:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=str(exc),
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            )

        sources = []
        for item in result.get("sources", []):
            source_name = (
                item.get("source")
                or item.get("filename")
                or item.get("original_name")
                or "Unknown Document"
            )
            page_num = item.get("page", 0)
            try:
                page_num = int(page_num)
            except (ValueError, TypeError):
                page_num = 0

            sources.append(
                SourceResponse(
                    source=str(source_name),
                    page=page_num,
                )
            )

        return ChatResponse(
            answer=result["answer"],
            sources=sources,
        )

    def ask(
        self,
        question: str,
        document_id: UUID | str | None = None,
        top_k: int = 5,
        current_user: User | None = None,
        db: Session | None = None,
    ) -> AskResponse:
        """
        Ask a question to the EDU VISION AI system.
        """

        user_id = current_user.id if current_user else None

        try:
            result = self.pipeline.ask(
                question=question,
                top_k=top_k,
                document_id=document_id,
                user_id=user_id,
                db=db,
            )
        except PermissionError as exc:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=str(exc),
            )
        except ValueError as exc:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=str(exc),
            )

        sources = []
        for item in result.get("sources", []):
            source_name = (
                item.get("source")
                or item.get("filename")
                or item.get("original_name")
                or "Unknown Document"
            )
            page_num = item.get("page", 0)
            try:
                page_num = int(page_num)
            except (ValueError, TypeError):
                page_num = 0

            doc_id_val = item.get("document_id")
            score_val = item.get("score")

            sources.append(
                AskSourceResponse(
                    source=str(source_name),
                    page=page_num,
                    document_id=str(doc_id_val) if doc_id_val else None,
                    score=float(score_val) if score_val is not None else None,
                )
            )

        doc_id_resp = (
            UUID(str(document_id))
            if document_id and isinstance(document_id, (str, UUID))
            else document_id
        )

        return AskResponse(
            answer=result["answer"],
            sources=sources,
            document_id=doc_id_resp,
        )