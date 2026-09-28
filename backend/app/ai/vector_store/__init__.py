"""
app/ai/vector_store/__init__.py
-------------------------------

Phase 52 — Production File & Vector Storage Infrastructure.
Package entrypoint, factory, and backward-compatible facade for vector storage providers.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import UUID

from langchain_core.documents import Document

from app.ai.vector_store.base import BaseVectorStore
from app.ai.vector_store.chroma_store import ChromaVectorStore
from app.ai.vector_store.pgvector_store import PGVectorStore
from app.core.config import settings

__all__ = [
    "BaseVectorStore",
    "ChromaVectorStore",
    "PGVectorStore",
    "VectorStore",
    "get_vector_store",
    "reset_vector_store",
]

_VECTOR_STORE_INSTANCE: Optional[BaseVectorStore] = None


def get_vector_store() -> BaseVectorStore:
    """
    Return the singleton BaseVectorStore instance configured via application settings.
    """
    global _VECTOR_STORE_INSTANCE
    if _VECTOR_STORE_INSTANCE is None:
        backend = (settings.VECTOR_STORE_BACKEND or "chroma").lower().strip()
        if backend == "pgvector":
            _VECTOR_STORE_INSTANCE = PGVectorStore()
        else:
            _VECTOR_STORE_INSTANCE = ChromaVectorStore()
    return _VECTOR_STORE_INSTANCE


def reset_vector_store(store: Optional[BaseVectorStore] = None) -> None:
    """
    Reset or override the active vector storage provider singleton (used in test fixtures).
    """
    global _VECTOR_STORE_INSTANCE
    _VECTOR_STORE_INSTANCE = store


class VectorStore:
    """
    Backwards-compatible facade around active VectorStore provider.
    Delegates to configured backend (ChromaVectorStore or PGVectorStore).
    """

    def __init__(
        self,
        persist_directory: Optional[str | Path] = None,
        collection_name: Optional[str] = None,
        backend: Optional[str] = None,
    ) -> None:
        if backend or persist_directory or collection_name:
            chosen_backend = (backend or settings.VECTOR_STORE_BACKEND or "chroma").lower().strip()
            if chosen_backend == "pgvector":
                self._store: BaseVectorStore = PGVectorStore()
            else:
                self._store = ChromaVectorStore(
                    persist_directory=persist_directory,
                    collection_name=collection_name,
                )
        else:
            self._store = get_vector_store()

    @property
    def backend_name(self) -> str:
        return self._store.backend_name

    @property
    def store(self) -> BaseVectorStore:
        return self._store

    @property
    def collection(self) -> Any:
        """Expose underlying collection for legacy tests if backed by Chroma."""
        if hasattr(self._store, "collection"):
            return getattr(self._store, "collection")
        return None

    def add_documents(
        self,
        documents: List[Document],
        embeddings: List[List[float]],
        document_id: UUID | str | None = None,
    ) -> List[str]:
        return self._store.add_documents(
            documents=documents,
            embeddings=embeddings,
            document_id=document_id,
        )

    def similarity_search(
        self,
        query_embedding: List[float],
        k: int = 5,
        where: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, List[List[Any]]]:
        return self._store.similarity_search(
            query_embedding=query_embedding,
            k=k,
            where=where,
        )

    def delete_document(
        self,
        document_id: UUID | str,
    ) -> int:
        return self._store.delete_document(document_id)

    def delete_by_document(
        self,
        document_id: UUID | str,
    ) -> int:
        return self._store.delete_by_document(document_id)

    def delete(
        self,
        ids: List[str],
    ) -> bool:
        return self._store.delete(ids)

    def upsert(
        self,
        ids: List[str],
        documents: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
    ) -> None:
        self._store.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    def query(
        self,
        query_embedding: List[float],
        top_k: int = 5,
        filter_dict: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        return self._store.query(
            query_embedding=query_embedding,
            top_k=top_k,
            filter_dict=filter_dict,
        )

    def count(self) -> int:
        return self._store.count()

    def delete_collection(self) -> None:
        self._store.delete_collection()

    def health_check(self) -> bool:
        return self._store.health_check()
