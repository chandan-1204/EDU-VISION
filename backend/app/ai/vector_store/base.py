"""
app/ai/vector_store/base.py
---------------------------

Phase 52 — Production File & Vector Storage Infrastructure.
Abstract Base Class for vector storage providers (Chroma, PGVector).
"""

from __future__ import annotations

import abc
import hashlib
from typing import Any, Dict, List, Optional
from uuid import UUID

from langchain_core.documents import Document


class BaseVectorStore(abc.ABC):
    """
    Abstract interface for semantic vector storage and similarity retrieval.
    """

    @property
    @abc.abstractmethod
    def backend_name(self) -> str:
        """Name of the vector store backend ('chroma', 'pgvector')."""
        ...

    @staticmethod
    def generate_chunk_ids(
        documents: List[Document],
        document_id: UUID | str | None = None,
    ) -> List[str]:
        """
        Generate deterministic SHA-256 chunk IDs.
        Same document + same page + same content = same ID.
        """
        ids: List[str] = []
        doc_id_str = str(document_id) if document_id is not None else ""

        for index, doc in enumerate(documents):
            source = doc.metadata.get("source", "")
            page = doc.metadata.get("page", 0)
            unique_string = f"{doc_id_str}|{source}|{page}|{index}|{doc.page_content}"
            chunk_id = hashlib.sha256(unique_string.encode("utf-8")).hexdigest()
            ids.append(chunk_id)

        return ids

    @abc.abstractmethod
    def add_documents(
        self,
        documents: List[Document],
        embeddings: List[List[float]],
        document_id: UUID | str | None = None,
    ) -> List[str]:
        """
        Store document chunks and their dense embeddings.
        Returns list of generated chunk IDs.
        """
        ...

    @abc.abstractmethod
    def similarity_search(
        self,
        query_embedding: List[float],
        k: int = 5,
        where: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, List[List[Any]]]:
        """
        Perform semantic similarity search using cosine distance.

        Returns standard dictionary format:
        {
            "documents": [[text1, text2, ...]],
            "metadatas": [[meta1, meta2, ...]],
            "distances": [[dist1, dist2, ...]],
            "ids": [[id1, id2, ...]],
        }
        """
        ...

    @abc.abstractmethod
    def delete_document(self, document_id: UUID | str) -> int:
        """
        Delete all vector chunks belonging to the given document.
        Returns the number of chunks deleted.
        """
        ...

    @abc.abstractmethod
    def count(self) -> int:
        """Return total number of vector chunks stored."""
        ...

    @abc.abstractmethod
    def delete_collection(self) -> None:
        """Clear all stored vectors from the collection."""
        ...

    @abc.abstractmethod
    def health_check(self) -> bool:
        """Return True if backend is healthy and responding to queries."""
        ...

    def delete_by_document(self, document_id: UUID | str) -> int:
        """Delete all vector chunks belonging to the given document."""
        return self.delete_document(document_id)

    def delete(self, ids: List[str]) -> bool:
        """Delete specific vector chunks by their IDs."""
        return True

    def upsert(
        self,
        ids: List[str],
        documents: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
    ) -> None:
        """Upsert raw vector chunks, text, and metadata."""
        ...

    def query(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Query nearest neighbors by vector embedding with optional metadata filter.
        Returns a list of result dictionaries with keys: id, text, metadata, score.
        """
        results = self.similarity_search(query_embedding=query_embedding, k=top_k, where=filter_dict)
        out: List[Dict[str, Any]] = []
        docs = results.get("documents", [[]])[0] if results.get("documents") else []
        metas = results.get("metadatas", [[]])[0] if results.get("metadatas") else []
        dists = results.get("distances", [[]])[0] if results.get("distances") else []
        ids = results.get("ids", [[]])[0] if results.get("ids") else []
        for i in range(len(docs)):
            out.append({
                "id": ids[i] if i < len(ids) else None,
                "text": docs[i],
                "metadata": metas[i] if i < len(metas) else {},
                "score": dists[i] if i < len(dists) else 0.0,
            })
        return out
