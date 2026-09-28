"""
app/ai/vector_store/migration.py
---------------------------------

Phase 52 — Production File & Vector Storage Infrastructure.
Idempotent and resumable vector migration from ChromaDB to PGVector.
Reads chunks, embeddings, and metadata from Chroma and indexes into PostgreSQL pgvector.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Optional
from uuid import UUID

from app.ai.vector_store.chroma_store import ChromaVectorStore
from app.ai.vector_store.pgvector_store import PGVectorStore

logger = logging.getLogger(__name__)


class VectorMigrationService:
    """
    Migrates vectors, text chunks, and metadata from ChromaDB to PGVector.
    """

    def __init__(
        self,
        source_store: Optional[ChromaVectorStore] = None,
        target_store: Optional[PGVectorStore] = None,
    ) -> None:
        self.source = source_store or ChromaVectorStore()
        self.target = target_store or PGVectorStore()

    def migrate_all(
        self,
        batch_size: int = 100,
        verify: bool = True,
    ) -> dict[str, Any]:
        """
        Extract all vectors from ChromaDB and batch insert into PGVector.
        Idempotent via chunk_id primary key uniqueness.
        """
        start_time = time.time()
        source_count = self.source.count()

        if source_count == 0:
            return {
                "status": "SUCCESS",
                "message": "ChromaDB vector collection is empty. Nothing to migrate.",
                "source_count": 0,
                "target_count": self.target.count(),
                "duration_seconds": round(time.time() - start_time, 2),
            }

        logger.info("Starting vector migration of %d vectors from Chroma to PGVector...", source_count)

        # Retrieve all items from Chroma collection
        collection_data = self.source.collection.get(
            include=["embeddings", "documents", "metadatas"]
        )

        ids = collection_data.get("ids", [])
        documents = collection_data.get("documents", [])
        metadatas = collection_data.get("metadatas", [])
        embeddings = collection_data.get("embeddings", [])

        total = len(ids)
        migrated = 0

        # Batch upsert into target PGVector store
        for i in range(0, total, batch_size):
            batch_ids = ids[i : i + batch_size]
            batch_docs = documents[i : i + batch_size]
            batch_metas = metadatas[i : i + batch_size]
            batch_embeds = embeddings[i : i + batch_size]

            self.target.upsert(
                ids=batch_ids,
                documents=batch_docs,
                embeddings=batch_embeds,
                metadatas=batch_metas,
            )
            migrated += len(batch_ids)
            logger.info("Migrated %d / %d vectors to PGVector...", migrated, total)

        target_count = self.target.count()
        duration = round(time.time() - start_time, 2)

        verified = (target_count >= total) if verify else True

        return {
            "status": "SUCCESS" if verified else "PARTIAL",
            "source_count": source_count,
            "migrated_count": migrated,
            "target_count": target_count,
            "verified": verified,
            "duration_seconds": duration,
        }

    def migrate_document(
        self,
        document_id: UUID | str,
    ) -> dict[str, Any]:
        """
        Migrate vectors for a single specific document.
        """
        doc_str = str(document_id)
        collection_data = self.source.collection.get(
            where={"document_id": doc_str},
            include=["embeddings", "documents", "metadatas"],
        )

        ids = collection_data.get("ids", [])
        if not ids:
            return {
                "status": "NOT_FOUND",
                "document_id": doc_str,
                "migrated": 0,
            }

        documents = collection_data.get("documents", [])
        metadatas = collection_data.get("metadatas", [])
        embeddings = collection_data.get("embeddings", [])

        self.target.upsert(
            ids=ids,
            documents=documents,
            embeddings=embeddings,
            metadatas=metadatas,
        )

        return {
            "status": "SUCCESS",
            "document_id": doc_str,
            "migrated": len(ids),
        }
