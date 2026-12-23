"""
app/ai/vector_store/chroma_store.py
-----------------------------------

Phase 52 — Production File & Vector Storage Infrastructure.
ChromaDB persistent vector store implementation of BaseVectorStore.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import UUID

import chromadb
from chromadb.api.models.Collection import Collection
from langchain_core.documents import Document

from app.ai.vector_store.base import BaseVectorStore
from app.core.config import settings

logger = logging.getLogger(__name__)


class ChromaVectorStore(BaseVectorStore):
    """
    Persistent ChromaDB vector store.
    Preserves existing development and test workflows without breaking changes.
    """

    def __init__(
        self,
        persist_directory: Optional[str | Path] = None,
        collection_name: Optional[str] = None,
    ) -> None:
        self.persist_directory = Path(
            persist_directory or settings.CHROMA_PERSIST_DIRECTORY or "data/chroma"
        )
        self.persist_directory.mkdir(parents=True, exist_ok=True)
        self.collection_name = (
            collection_name or settings.CHROMA_COLLECTION_NAME or "edu_vision"
        )

        self.client = chromadb.PersistentClient(path=str(self.persist_directory))
        self.collection: Collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "EDU VISION Knowledge Base", "hnsw:space": "cosine"},
        )

    @property
    def backend_name(self) -> str:
        return "chroma"

    def add_documents(
        self,
        documents: List[Document],
        embeddings: List[List[float]],
        document_id: UUID | str | None = None,
    ) -> List[str]:
        if not documents:
            return []

        if len(documents) != len(embeddings):
            raise ValueError("Number of documents and embeddings must match.")

        ids = self.generate_chunk_ids(documents, document_id=document_id)
        texts = [doc.page_content for doc in documents]
        metadatas = []

        for doc in documents:
            meta = dict(doc.metadata)
            if document_id is not None:
                meta["document_id"] = str(document_id)
            elif "document_id" in meta and meta["document_id"] is not None:
                meta["document_id"] = str(meta["document_id"])
            metadatas.append(meta)

        self.collection.add(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )
        return ids

    def similarity_search(
        self,
        query_embedding: List[float],
        k: int = 5,
        where: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, List[List[Any]]]:
        query_kwargs: Dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": k,
        }
        if where:
            query_kwargs["where"] = where

        results = self.collection.query(**query_kwargs)
        # Ensure returned structure is consistent
        return {
            "documents": results.get("documents", [[]]),
            "metadatas": results.get("metadatas", [[]]),
            "distances": results.get("distances", [[]]),
            "ids": results.get("ids", [[]]),
        }

    def delete_document(self, document_id: UUID | str) -> int:
        before = self.count()
        self.collection.delete(where={"document_id": str(document_id)})
        after = self.count()
        return max(0, before - after)

    def count(self) -> int:
        return self.collection.count()

    def delete_collection(self) -> None:
        try:
            self.client.delete_collection(self.collection_name)
        except Exception as exc:
            logger.warning("Error deleting collection '%s': %s", self.collection_name, exc)
        self.collection = self.client.get_or_create_collection(
            name=self.collection_name,
            metadata={"description": "EDU VISION Knowledge Base", "hnsw:space": "cosine"},
        )

    def health_check(self) -> bool:
        try:
            _ = self.client.heartbeat()
            return True
        except Exception:
            return False

    def upsert(
        self,
        ids: List[str],
        documents: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
    ) -> None:
        self.collection.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    def delete(self, ids: List[str]) -> bool:
        self.collection.delete(ids=ids)
        return True
