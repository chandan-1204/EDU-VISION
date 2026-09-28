"""
app/ai/vector_store/reindexer.py
---------------------------------

Phase 52 — Production File & Vector Storage Infrastructure.
Administrative reindexing utility for document chunks and vector embeddings.
Supports document-level, institution-level, and system-wide reindexing.
Can be executed as a CLI script or invoked by administrative services.
"""

from __future__ import annotations

import argparse
import logging
import sys
import tempfile
from pathlib import Path
from typing import Any, Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.ai.embedder import Embedder
from app.ai.loader import load_pdf
from app.ai.splitter import DocumentSplitter
from app.ai.vector_store import get_vector_store
from app.ai.vector_store.base import BaseVectorStore
from app.core.storage import get_file_storage
from app.database.database import get_db_context
from app.database.models.document import Document

logger = logging.getLogger(__name__)


class ReindexService:
    """
    Administrative reindexing engine for refreshing vector embeddings
    from source documents in FileStorage.
    """

    def __init__(
        self,
        vector_store: Optional[BaseVectorStore] = None,
    ) -> None:
        self.vector_store = vector_store or get_vector_store()
        self.splitter = DocumentSplitter()
        self.embedder = Embedder()
        self.storage = get_file_storage()

    def reindex_document(
        self,
        db: Session,
        document_id: UUID,
    ) -> dict[str, Any]:
        """
        Reindex a single document:
        1. Fetch document from PostgreSQL
        2. Retrieve original PDF from FileStorage or local disk
        3. Parse and split into text chunks
        4. Generate fresh dense vector embeddings
        5. Atomically replace chunks in the active VectorStore
        6. Update document chunk count and processing status
        """
        doc = db.get(Document, document_id)
        if not doc:
            return {"status": "NOT_FOUND", "document_id": str(document_id)}

        # Resolve document file
        temp_path: Optional[Path] = None
        pdf_path: Optional[Path] = None

        if doc.storage_key and self.storage.exists(doc.storage_key):
            local_p = self.storage.get_local_path(doc.storage_key)
            if local_p and local_p.is_file():
                pdf_path = local_p
            else:
                data = self.storage.get(doc.storage_key)
                t = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False)
                t.write(data)
                t.close()
                temp_path = Path(t.name)
                pdf_path = temp_path
        elif doc.file_path and Path(doc.file_path).is_file():
            pdf_path = Path(doc.file_path)

        if not pdf_path or not pdf_path.is_file():
            return {
                "status": "FAILED",
                "document_id": str(document_id),
                "error": "Source document file not found in storage or disk.",
            }

        try:
            # 1. Load document pages
            pages = load_pdf(pdf_path)
            if not pages:
                return {
                    "status": "FAILED",
                    "document_id": str(document_id),
                    "error": "Failed to extract text pages from PDF.",
                }

            # 2. Split chunks
            chunks = self.splitter.split_documents(pages)
            if not chunks:
                return {
                    "status": "FAILED",
                    "document_id": str(document_id),
                    "error": "No chunks generated from document.",
                }

            # 3. Generate embeddings
            embeddings = self.embedder.embed_documents(chunks)

            # 4. Clear existing vectors for this document
            self.vector_store.delete_by_document(doc.id)

            # 5. Insert new vectors
            self.vector_store.add_documents(
                documents=chunks,
                embeddings=embeddings,
                document_id=doc.id,
            )

            # 6. Update document metadata
            doc.total_chunks = len(chunks)
            doc.total_pages = len(pages)
            doc.processing_status = "READY"
            db.commit()

            return {
                "status": "SUCCESS",
                "document_id": str(document_id),
                "total_pages": len(pages),
                "total_chunks": len(chunks),
                "backend": self.vector_store.backend_name,
            }
        except Exception as exc:
            logger.error("Error reindexing document %s: %s", document_id, exc)
            return {
                "status": "FAILED",
                "document_id": str(document_id),
                "error": str(exc),
            }
        finally:
            if temp_path and temp_path.exists():
                try:
                    temp_path.unlink()
                except OSError:
                    pass

    def reindex_institution(
        self,
        db: Session,
        college_id: UUID,
    ) -> dict[str, Any]:
        """Reindex all documents belonging to a specific institution."""
        stmt = select(Document.id).where(Document.college_id == college_id)
        doc_ids = db.execute(stmt).scalars().all()
        results = [self.reindex_document(db, doc_id) for doc_id in doc_ids]
        return {
            "college_id": str(college_id),
            "total": len(doc_ids),
            "succeeded": sum(1 for r in results if r["status"] == "SUCCESS"),
            "failed": sum(1 for r in results if r["status"] != "SUCCESS"),
            "results": results,
        }

    def reindex_all(self, db: Session) -> dict[str, Any]:
        """Reindex all documents in the entire system."""
        stmt = select(Document.id)
        doc_ids = db.execute(stmt).scalars().all()
        results = [self.reindex_document(db, doc_id) for doc_id in doc_ids]
        return {
            "total": len(doc_ids),
            "succeeded": sum(1 for r in results if r["status"] == "SUCCESS"),
            "failed": sum(1 for r in results if r["status"] != "SUCCESS"),
            "results": results,
        }


def main():
    """CLI reindexing tool."""
    parser = argparse.ArgumentParser(description="EDU-VISION Vector Reindexing CLI")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--document-id", type=str, help="UUID of document to reindex")
    group.add_argument("--college-id", type=str, help="UUID of institution to reindex")
    group.add_argument("--all", action="store_true", help="Reindex all documents")

    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)

    reindexer = ReindexService()

    with get_db_context() as db:
        if args.document_id:
            res = reindexer.reindex_document(db, UUID(args.document_id))
            print(f"Reindex result: {res}")
        elif args.college_id:
            res = reindexer.reindex_institution(db, UUID(args.college_id))
            print(f"Institution reindex result: {res['succeeded']}/{res['total']} succeeded.")
        elif args.all:
            res = reindexer.reindex_all(db)
            print(f"System reindex result: {res['succeeded']}/{res['total']} succeeded.")


if __name__ == "__main__":
    main()
