"""
app/ai/rag_pipeline.py
----------------------

Retrieval-Augmented Generation pipeline
for EDU VISION.
"""

from __future__ import annotations

from app.ai.generator import Generator
from app.ai.retriever import Retriever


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
        )

        context = "\n\n".join(
            chunk["content"]
            for chunk in retrieved_chunks
        )

        answer = self.generator.generate(
            question=question,
            context=context,
        )

        return {
            "answer": answer,
            "sources": [
                chunk["metadata"]
                for chunk in retrieved_chunks
            ],
        }