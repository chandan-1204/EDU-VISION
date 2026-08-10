"""
app/ai/embedder.py
------------------
Embedding service for EDU VISION.

Converts text into dense vector embeddings using
SentenceTransformers.
"""

from __future__ import annotations

from typing import List

import torch
from sentence_transformers import SentenceTransformer
from langchain_core.documents import Document


class Embedder:
    """
    Embedding service using Sentence Transformers.

    Loads the model only once and provides methods
    for embedding documents and user queries.
    """

    MODEL_NAME = "BAAI/bge-small-en-v1.5"

    def __init__(
        self,
        model_name: str | None = None,
        device: str | None = None,
    ) -> None:

        self.model_name = model_name or self.MODEL_NAME

        self.device = (
            device
            if device
            else (
                "cuda"
                if torch.cuda.is_available()
                else "cpu"
            )
        )

        self.model = SentenceTransformer(
            self.model_name,
            device=self.device,
        )

    def embed_documents(
        self,
        texts: List[str] | List[Document],
    ) -> List[List[float]]:
        """
        Embed document chunks.

        Accepts either:
        - List[str]
        - List[Document]
        """

        if texts and isinstance(texts[0], Document):
            texts = [
                doc.page_content
                for doc in texts
            ]

        embeddings = self.model.encode(
            texts,
            batch_size=32,
            show_progress_bar=True,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        return embeddings.tolist()

    def embed_query(
        self,
        query: str,
    ) -> List[float]:
        """
        Embed a single search query.
        """

        embedding = self.model.encode(
            query,
            convert_to_numpy=True,
            normalize_embeddings=True,
        )

        return embedding.tolist()