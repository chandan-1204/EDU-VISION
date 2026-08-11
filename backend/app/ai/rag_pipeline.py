"""
app/ai/rag_pipeline.py
----------------------

Retrieval-Augmented Generation pipeline
for EDU VISION.
"""

from __future__ import annotations

from typing import TYPE_CHECKING
from uuid import UUID

from app.ai.generator import Generator
from app.ai.retriever import Retriever

if TYPE_CHECKING:
    from sqlalchemy.orm import Session


class RAGPipeline:
    """
    Complete RAG pipeline.

    Flow:
        Question
            ↓
        Retrieve Context
            ↓
        Generate Answer
            ↓
        Return Response
    """

    def __init__(
        self,
        retriever: Retriever | None = None,
        generator: Generator | None = None,
    ) -> None:

        self.retriever = retriever or Retriever()
        self.generator = generator or Generator()

    def ask(
        self,
        question: str,
        top_k: int = 5,
        document_id: UUID | str | None = None,
        user_id: UUID | str | None = None,
        db: Session | None = None,
        allowed_document_ids: list[UUID | str] | None = None,
    ) -> dict:
        """
        Ask a question using RAG.

        Returns:
            {
                "answer": "...",
                "sources": [...]
            }
        """

        retrieved_chunks = self.retriever.retrieve(
            query=question,
            top_k=top_k,
            document_id=document_id,
            user_id=user_id,
            db=db,
            allowed_document_ids=allowed_document_ids,
        )

        if not retrieved_chunks:
            return {
                "answer": "I couldn't find the answer in the uploaded study material.",
                "sources": [],
                "document_id": document_id,
            }

        context = "\n\n".join(
            chunk["content"]
            for chunk in retrieved_chunks
        )

        if not context.strip():
            return {
                "answer": "I couldn't find the answer in the uploaded study material.",
                "sources": [],
                "document_id": document_id,
            }

        answer = self.generator.generate(
            question=question,
            context=context,
        )

        sources = []
        for chunk in retrieved_chunks:
            meta = dict(chunk.get("metadata", {}))
            if "score" in chunk:
                meta["score"] = chunk["score"]
            sources.append(meta)

        return {
            "answer": answer,
            "sources": sources,
            "document_id": document_id,
        }