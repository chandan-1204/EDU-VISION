"""
app/ai/splitter.py
------------------
Utility for splitting loaded documents into smaller semantic chunks.

Uses LangChain's RecursiveCharacterTextSplitter for
high-quality Retrieval-Augmented Generation (RAG).
Preserves document_id, page numbers, and source metadata on every chunk.

Phase 12 improvements:
- Minimum chunk length raised to ensure chunks contain meaningful content.
- Noise-ratio guard: chunks whose token-to-character ratio indicates
  mostly short fragments are discarded.
- Metadata is explicitly preserved on every output chunk.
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
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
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
            List of chunked Documents with metadata preserved.
            Noise chunks (watermark residuals, near-empty fragments) are
            filtered out before returning.
        """
        if not documents:
            return []

        raw_chunks = self._splitter.split_documents(documents)
        valid_chunks: List[Document] = []

        for chunk in raw_chunks:
            content = chunk.page_content.strip()

            # Skip empty or whitespace-only chunks
            if not content:
                continue

            # Count alphanumeric characters and total words
            alphanumeric_count = sum(1 for ch in content if ch.isalnum())
            words = content.split()
            word_count = len(words)

            # Discard very short, near-empty chunks
            if len(content) < 20 and alphanumeric_count < 8:
                continue

            # Discard chunks that consist almost entirely of single-character
            # tokens — a strong indicator of watermark/noise residuals.
            # (e.g. "L\nL\nL" or similar)
            if word_count > 0:
                single_char_words = sum(1 for w in words if len(w) == 1)
                if single_char_words / word_count > 0.6 and word_count < 20:
                    continue

            valid_chunks.append(chunk)

        return valid_chunks