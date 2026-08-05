"""
app/ai/splitter.py
------------------
Utility for splitting loaded documents into smaller semantic chunks.

Uses LangChain's RecursiveCharacterTextSplitter for
high-quality Retrieval-Augmented Generation (RAG).
"""

from __future__ import annotations

from typing import List

from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter


class DocumentSplitter:
    """
    Splits LangChain Documents into smaller overlapping chunks.

    Chunking improves retrieval quality by ensuring embeddings
    represent focused pieces of information rather than entire PDFs.
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
    ) -> None:
        self._splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            separators=[
                "\n\n",
                "\n",
                ". ",
                " ",
                "",
            ],
        )

    def split_documents(
        self,
        documents: List[Document],
    ) -> List[Document]:
        """
        Split loaded documents into overlapping chunks.

        Args:
            documents:
                Documents returned from the PDF loader.

        Returns:
            List of chunked Documents.
        """
        return self._splitter.split_documents(documents)