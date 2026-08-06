"""
app/ai/vector_store.py
----------------------

Persistent ChromaDB vector store for EDU VISION.
"""

from __future__ import annotations

import hashlib
from pathlib import Path
from typing import List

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

        self.collection: Collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={
                "description": "EDU VISION Knowledge Base"
            },
        )

    def _generate_chunk_ids(
        self,
        documents: List[Document],
    ) -> List[str]:
        """
        Generate deterministic SHA256 IDs.

        Same chunk -> Same ID
        """

        ids: List[str] = []

        for doc in documents:

            source = doc.metadata.get("source", "")
            page = doc.metadata.get("page", 0)

            unique_string = (
                f"{source}|{page}|{doc.page_content}"
            )

            chunk_id = hashlib.sha256(
                unique_string.encode("utf-8")
            ).hexdigest()

            ids.append(chunk_id)

        return ids

    def add_documents(
        self,
        documents: List[Document],
        embeddings: List[List[float]],
    ) -> None:
        """
        Store document chunks and embeddings.
        """

        ids = self._generate_chunk_ids(documents)

        texts = [
            doc.page_content
            for doc in documents
        ]

        metadatas = [
            doc.metadata
            for doc in documents
        ]

        self.collection.add(
            ids=ids,
            documents=texts,
            embeddings=embeddings,
            metadatas=metadatas,
        )

    def similarity_search(
        self,
        query_embedding: List[float],
        k: int = 5,
    ):
        """
        Perform semantic search.
        """

        return self.collection.query(
            query_embeddings=[query_embedding],
            n_results=k,
        )

    def count(self) -> int:
        """
        Return total stored chunks.
        """

        return self.collection.count()

    def delete_collection(self) -> None:
        """
        Delete the Chroma collection.
        """

        self.client.delete_collection(
            self.collection.name
        )