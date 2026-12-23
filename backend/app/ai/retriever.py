"""
app/ai/retriever.py
-------------------

Semantic Retriever for EDU VISION.

Responsible for retrieving the most relevant
document chunks from ChromaDB.
"""

from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.ai.embedder import Embedder
from app.ai.vector_store import VectorStore
from app.database.repositories.document_repository import (
    get_accessible_document_ids,
    is_document_accessible,
)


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
        document_id: UUID | str | None = None,
        user_id: UUID | str | None = None,
        db: Session | None = None,
        allowed_document_ids: list[UUID | str] | None = None,
        user: Any | None = None,
    ) -> list[dict[str, Any]]:
        """
        Retrieve the most relevant chunks with document accessibility filtering.

        Args:
            query: User's natural language question.
            top_k: Number of chunks to return.
            document_id: Optional specific document filter.
            user_id: Authenticated user ID for permission check.
            db: Database session for document accessibility checks.
            allowed_document_ids: Explicit list of allowed document IDs (overrides db check if supplied).
            user: Optional User model instance (for fast access without re-querying).

        Returns:
            List of relevant chunks with score and metadata.
        """

        where_filter: dict | None = None

        # Case 1: Explicit allowed_document_ids passed
        if allowed_document_ids is not None:
            allowed_str_ids = [str(doc_id) for doc_id in allowed_document_ids]

            if document_id is not None:
                doc_str_id = str(document_id)
                if doc_str_id not in allowed_str_ids:
                    raise PermissionError(
                        f"Access denied to document {document_id}"
                    )
                where_filter = {"document_id": doc_str_id}
            else:
                if not allowed_str_ids:
                    return []
                if len(allowed_str_ids) == 1:
                    where_filter = {"document_id": allowed_str_ids[0]}
                else:
                    where_filter = {"document_id": {"$in": allowed_str_ids}}

        # Case 2: Database session passed
        elif db is not None:
            if document_id is not None:
                accessible, doc = is_document_accessible(
                    db,
                    document_id=document_id,
                    user_id=user_id,
                    user=user,
                )

                if doc is None:
                    raise ValueError(
                        f"Document {document_id} not found."
                    )

                if not accessible:
                    raise PermissionError(
                        f"Access denied to document {document_id}"
                    )

                where_filter = {"document_id": str(document_id)}
            else:
                accessible_ids = get_accessible_document_ids(
                    db,
                    user_id=user_id,
                    user=user,
                )

                if not accessible_ids:
                    return []

                if len(accessible_ids) == 1:
                    where_filter = {"document_id": accessible_ids[0]}
                else:
                    where_filter = {"document_id": {"$in": accessible_ids}}

        # Case 3: Only document_id passed (direct filter without DB session)
        elif document_id is not None:
            where_filter = {"document_id": str(document_id)}

        query_embedding = self.embedder.embed_query(query)

        results = self.vector_store.similarity_search(
            query_embedding=query_embedding,
            k=top_k,
            where=where_filter,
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
            # Clamp similarity score cleanly for both cosine distance [0,2] and L2 distance
            dist_val = float(distance) if distance is not None else 1.0
            similarity = max(0.0, min(1.0, 1.0 - (dist_val / 2.0) if dist_val > 1.0 else 1.0 - dist_val))
            retrieved.append(
                {
                    "content": document,
                    "metadata": metadata,
                    "score": round(similarity, 4),
                }
            )

        return retrieved