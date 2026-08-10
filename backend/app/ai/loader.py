"""
app/ai/loader.py
----------------

PDF loading utilities for EDU VISION.
"""

from pathlib import Path

import fitz
from langchain_core.documents import Document


def load_pdf(pdf_path: Path) -> list[Document]:
    """
    Load a single PDF and return one Document per page.
    """

    documents: list[Document] = []

    print(f"Loading: {pdf_path.name}")

    pdf = fitz.open(pdf_path)

    print(f"Pages: {len(pdf)}")

    for page_number, page in enumerate(pdf, start=1):

        page_text = page.get_text()

        documents.append(
            Document(
                page_content=page_text,
                metadata={
                    "source": pdf_path.name,
                    "page": page_number,
                },
            )
        )

    return documents


def load_pdfs(folder: Path) -> list[Document]:
    """
    Load all PDFs inside a folder.
    """

    documents: list[Document] = []

    pdf_files = list(folder.glob("*.pdf"))

    print(f"Found {len(pdf_files)} PDFs")

    for pdf in pdf_files:
        documents.extend(load_pdf(pdf))

    return documents