"""
app/ai/vector_store.py
----------------------

Persistent ChromaDB vector store for EDU VISION.

Stores document chunks, embeddings, and metadata
for semantic retrieval.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import List
from uuid import UUID

import chromadb
from chromadb.api.models.Collection import Collection
from langchain_core.documents import Document


class VectorStore:
    """
    Wrapper around ChromaDB.

    Responsible for:
    - Creating persistent vector database
    - Storing embeddings
    - Performing similarity search
    - Deleting chunks belonging to a document
    """

    def __init__(
        self,
        persist_directory: str = "data/chroma",
        collection_name: str = "edu_vision",
    ) -> None:

        self.persist_directory = Path(persist_directory)

        self.persist_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory)
        )

        self.collection: Collection = (
            self.client.get_or_create_collection(
                name=collection_name,
                metadata={
                    "description": "EDU VISION Knowledge Base"
                },
            )
        )

    # -----------------------------------------------------------------
    # Generate deterministic chunk IDs
    # -----------------------------------------------------------------

    def _generate_chunk_ids(
        self,
        documents: List[Document],
        document_id: UUID | str | None = None,
    ) -> List[str]:
        """
        Generate deterministic SHA256 IDs.

        Same document + same chunk = same ID.
        """

        ids: List[str] = []

        document_id_string = (
            str(document_id)
            if document_id is not None
            else ""
        )

        for index, doc in enumerate(documents):

            source = doc.metadata.get(
                "source",
                "",
            )

            page = doc.metadata.get(
                "page",
                0,
            )

            unique_string = (
                f"{document_id_string}|"
                f"{source}|"
                f"{page}|"
                f"{index}|"
                f"{doc.page_content}"
            )

            chunk_id = hashlib.sha256(
                unique_string.encode("utf-8")
            ).hexdigest()

            ids.append(chunk_id)

        return ids

    # -----------------------------------------------------------------
    # Add documents
    # -----------------------------------------------------------------

    def add_documents(
        self,
        documents: List[Document],
        embeddings: List[List[float]],
        document_id: UUID | str | None = None,
    ) -> None:
        """
        Store document chunks and embeddings.

        Each chunk receives document_id metadata so
        all chunks can later be deleted together.
        """

        if not documents:
            return

        if len(documents) != len(embeddings):
            raise ValueError(
                "Number of documents and embeddings "
                "must be the same."
            )

        ids = self._generate_chunk_ids(
            documents,
            document_id=document_id,
        )

        texts = [
            doc.page_content
            for doc in documents
        ]

        metadatas = []

        for doc in documents:

            metadata = dict(doc.metadata)

            if document_id is not None:
                metadata["document_id"] = str(document_id)
            elif "document_id" in metadata and metadata["document_id"] is not None:
                metadata["document_id"] = str(metadata["document_id"])

            metadatas.append(metadata)


        self.collection.add(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    # -----------------------------------------------------------------
    # Similarity Search
    # -----------------------------------------------------------------

    def similarity_search(
        self,
        query_embedding: List[float],
        k: int = 5,
        where: dict | None = None,
    ):
        """
        Perform semantic search.
        """

        query_kwargs = {
            "query_embeddings": [query_embedding],
            "n_results": k,
        }

        if where:
            query_kwargs["where"] = where

        return self.collection.query(**query_kwargs)

    # -----------------------------------------------------------------
    # Delete document chunks
    # -----------------------------------------------------------------

    def delete_document(
        self,
        document_id: UUID | str,
    ) -> None:
        """
        Delete all ChromaDB chunks belonging to a document.
        """

        self.collection.delete(
            where={
                "document_id": str(document_id)
            }
        )

    # -----------------------------------------------------------------
    # Count
    # -----------------------------------------------------------------

    def count(self) -> int:
        """
        Return total stored chunks.
        """

        return self.collection.count()

    # -----------------------------------------------------------------
    # Delete collection
    # -----------------------------------------------------------------

    def delete_collection(self) -> None:
        """
        Delete the entire ChromaDB collection.
        """

        self.client.delete_collection(
            self.collection.name
        )