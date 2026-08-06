"""
app/ai/retriever.py
-------------------

Semantic Retriever for EDU VISION.

Responsible for retrieving the most relevant
document chunks from ChromaDB.
"""

from __future__ import annotations

from typing import Any

from app.ai.embedder import Embedder
from app.ai.vector_store import VectorStore


class Retriever:
    """
    Semantic document retriever.
    """

    def __init__(
        self,
        vector_store: VectorStore | None = None,
        embedder: Embedder | None = None,
    ) -> None:

        self.vector_store = vector_store or VectorStore()
        self.embedder = embedder or Embedder()

    def retrieve(
        self,
        query: str,
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """
        Retrieve the most relevant chunks.

        Args:
            query:
                User's natural language question.

            top_k:
                Number of chunks to return.

        Returns:
            List of relevant chunks.
        """

        query_embedding = self.embedder.embed_query(query)

        results = self.vector_store.similarity_search(
            query_embedding=query_embedding,
            k=top_k,
        )

        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        retrieved = []

        for document, metadata, distance in zip(
            documents,
            metadatas,
            distances,
        ):
            retrieved.append(
                {
                    "content": document,
                    "metadata": metadata,
                    "score": round(1 - distance, 4),
                }
            )

        return retrieved