"""
app/ai/vector_store/pgvector_store.py
-------------------------------------

Phase 52 — Production File & Vector Storage Infrastructure.
PostgreSQL + pgvector relational vector store implementation.
"""

from __future__ import annotations

import json
import logging
import uuid
from typing import Any, Dict, List, Optional
from uuid import UUID

from langchain_core.documents import Document
from sqlalchemy import delete, false, func, select, text
from sqlalchemy.orm import Session

from app.ai.vector_store.base import BaseVectorStore
from app.database.database import SessionLocal
from app.database.models.document_chunk import DocumentChunk

logger = logging.getLogger(__name__)


class PGVectorStore(BaseVectorStore):
    """
    Production-grade relational vector store backed by PostgreSQL + pgvector extension.

    Offers:
    - Native multi-tenant isolation via college_id scoping.
    - Transactional ACID consistency with document metadata.
    - Automatic cascade cleanup when documents are deleted.
    - Multi-instance stateless concurrency.
    """

    def __init__(self, session_factory=None) -> None:
        self._session_factory = session_factory or SessionLocal

    @property
    def backend_name(self) -> str:
        return "pgvector"

    def _get_session(self) -> Session:
        return self._session_factory()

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
        doc_uuid = UUID(str(document_id)) if document_id is not None else None

        session = self._get_session()
        try:
            for index, (doc, emb, chunk_id) in enumerate(zip(documents, embeddings, ids)):
                meta = dict(doc.metadata)
                if document_id is not None:
                    meta["document_id"] = str(document_id)

                # Extract college_id if present
                raw_college_id = meta.get("college_id")
                college_uuid = None
                if raw_college_id:
                    try:
                        college_uuid = UUID(str(raw_college_id))
                    except (ValueError, TypeError):
                        college_uuid = None

                # Resolve effective document UUID
                current_doc_uuid = doc_uuid
                if current_doc_uuid is None and "document_id" in meta:
                    try:
                        current_doc_uuid = UUID(str(meta["document_id"]))
                    except (ValueError, TypeError):
                        current_doc_uuid = None

                if current_doc_uuid is None:
                    raise ValueError(f"Chunk '{chunk_id}' is missing a valid document_id.")

                meta_json = json.dumps(meta)

                # Upsert/merge chunk record
                chunk_record = DocumentChunk(
                    id=chunk_id,
                    document_id=current_doc_uuid,
                    college_id=college_uuid,
                    chunk_index=index,
                    content=doc.page_content,
                    embedding=emb,
                    metadata_json=meta_json,
                )
                session.merge(chunk_record)

            session.commit()
            return ids
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def similarity_search(
        self,
        query_embedding: List[float],
        k: int = 5,
        where: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, List[List[Any]]]:
        session = self._get_session()
        try:
            # pgvector cosine distance: embedding.cosine_distance(query_embedding)
            dist_expr = DocumentChunk.embedding.cosine_distance(query_embedding).label("distance")

            stmt = select(
                DocumentChunk.id,
                DocumentChunk.content,
                DocumentChunk.metadata_json,
                dist_expr,
            )

            # Apply where filters
            if where:
                stmt = self._apply_where_filters(stmt, where)

            stmt = stmt.order_by(dist_expr).limit(k)
            rows = session.execute(stmt).fetchall()

            texts: List[str] = []
            metadatas: List[Dict[str, Any]] = []
            distances: List[float] = []
            ids: List[str] = []

            for row in rows:
                chunk_id, content, raw_meta, dist = row
                texts.append(content)
                meta_dict = json.loads(raw_meta) if raw_meta else {}
                metadatas.append(meta_dict)
                distances.append(float(dist) if dist is not None else 0.0)
                ids.append(chunk_id)

            return {
                "documents": [texts],
                "metadatas": [metadatas],
                "distances": [distances],
                "ids": [ids],
            }
        finally:
            session.close()

    def _apply_where_filters(self, stmt, where: Dict[str, Any]):
        """Translate Chroma-style where dict to SQLAlchemy conditions.
        SECURITY: Never silently drop an invalid UUID security filter; return
        an unsatisfiable predicate (`false()`) instead so zero rows leak.
        """
        for field, condition in where.items():
            if field == "document_id":
                if isinstance(condition, dict) and "$in" in condition:
                    target_uuids = []
                    for val in condition["$in"]:
                        try:
                            target_uuids.append(UUID(str(val)))
                        except (ValueError, TypeError):
                            pass
                    if not target_uuids:
                        return stmt.where(false())
                    stmt = stmt.where(DocumentChunk.document_id.in_(target_uuids))
                else:
                    try:
                        stmt = stmt.where(DocumentChunk.document_id == UUID(str(condition)))
                    except (ValueError, TypeError):
                        return stmt.where(false())
            elif field == "college_id":
                if isinstance(condition, dict) and "$in" in condition:
                    target_uuids = []
                    for v in condition["$in"]:
                        try:
                            if v:
                                target_uuids.append(UUID(str(v)))
                        except (ValueError, TypeError):
                            pass
                    if not target_uuids:
                        return stmt.where(false())
                    stmt = stmt.where(DocumentChunk.college_id.in_(target_uuids))
                else:
                    try:
                        stmt = stmt.where(DocumentChunk.college_id == UUID(str(condition)))
                    except (ValueError, TypeError):
                        return stmt.where(false())
        return stmt

    def delete_document(self, document_id: UUID | str) -> int:
        doc_uuid = UUID(str(document_id))
        session = self._get_session()
        try:
            stmt = delete(DocumentChunk).where(DocumentChunk.document_id == doc_uuid)
            result = session.execute(stmt)
            session.commit()
            return result.rowcount or 0
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def count(self) -> int:
        session = self._get_session()
        try:
            stmt = select(func.count()).select_from(DocumentChunk)
            return session.execute(stmt).scalar() or 0
        finally:
            session.close()

    def delete_collection(self) -> None:
        session = self._get_session()
        try:
            session.execute(delete(DocumentChunk))
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def health_check(self) -> bool:
        session = self._get_session()
        try:
            session.execute(select(func.count()).select_from(DocumentChunk))
            return True
        except Exception:
            return False
        finally:
            session.close()

    def upsert(
        self,
        ids: List[str],
        documents: List[str],
        embeddings: List[List[float]],
        metadatas: List[Dict[str, Any]],
    ) -> None:
        session = self._get_session()
        try:
            for index, (chunk_id, content, emb, meta) in enumerate(zip(ids, documents, embeddings, metadatas)):
                meta_dict = dict(meta) if meta else {}
                doc_id_val = meta_dict.get("document_id")
                college_id_val = meta_dict.get("college_id")
                doc_uuid = None
                col_uuid = None
                if doc_id_val:
                    try:
                        doc_uuid = UUID(str(doc_id_val))
                    except (ValueError, TypeError):
                        doc_uuid = None
                if college_id_val:
                    try:
                        col_uuid = UUID(str(college_id_val))
                    except (ValueError, TypeError):
                        col_uuid = None

                if doc_uuid is None:
                    raise ValueError(f"Chunk '{chunk_id}' is missing a valid document_id.")

                chunk_rec = DocumentChunk(
                    id=chunk_id,
                    document_id=doc_uuid,
                    college_id=col_uuid,
                    chunk_index=index,
                    content=content,
                    embedding=emb,
                    metadata_json=json.dumps(meta_dict),
                )
                session.merge(chunk_rec)
            session.commit()
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()

    def delete(self, ids: List[str]) -> bool:
        if not ids:
            return True
        session = self._get_session()
        try:
            session.execute(delete(DocumentChunk).where(DocumentChunk.id.in_(ids)))
            session.commit()
            return True
        except Exception:
            session.rollback()
            raise
        finally:
            session.close()
