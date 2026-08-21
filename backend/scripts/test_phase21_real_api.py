"""
scripts/test_phase21_real_api.py
---------------------------------

Real end-to-end API test script for Phase 21 — VTU Scheme of Evaluation Intelligence.

Processes the real uploaded SCH_BCS501.pdf document and tests RAG answer generation,
Scheme retrieval, evaluation points extraction, and Scheme coverage analysis.
"""

import time
import logging
from pathlib import Path
from uuid import uuid4

from app.ai.loader import load_pdf
from app.ai.splitter import DocumentSplitter
from app.ai.vector_store import VectorStore
from app.ai.embedder import Embedder
from app.ai.scheme_retriever import is_scheme_document, SchemeRetriever, analyze_scheme_chunks
from app.ai.rag_pipeline import RAGPipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    print("=" * 70)
    print("      EDU-VISION — PHASE 21 REAL API TEST (SCH_BCS501.pdf)")
    print("=" * 70)

    pdf_path = Path("uploads/pdfs/SCH_BCS501.pdf")
    if not pdf_path.exists():
        print(f"Error: Real test document not found at {pdf_path.absolute()}")
        return

    # 1. Scheme Document Detection Test
    detected = is_scheme_document(pdf_path.name)
    print(f"\n1. SCHEME DOCUMENT DETECTION:")
    print(f"   Filename: {pdf_path.name}")
    print(f"   Is Scheme Document: {detected}")

    # 2. Text / OCR Extraction Test
    start_time = time.time()
    docs = load_pdf(pdf_path)
    load_time = time.time() - start_time
    print(f"\n2. PDF / OCR EXTRACTION RESULT:")
    print(f"   Pages Loaded: {len(docs)}")
    methods = [d.metadata.get("extraction_method") for d in docs]
    print(f"   Extraction Methods: {methods}")
    print(f"   Load & Extraction Time: {load_time:.2f}s")
    if docs:
        print(f"   Page 1 Sample: {docs[0].page_content[:300].strip()}...")

    # 3. Vector Indexing of SCH_BCS501.pdf
    doc_id = uuid4()
    for d in docs:
        d.metadata["document_id"] = str(doc_id)
        d.metadata["source_filename"] = pdf_path.name

    splitter = DocumentSplitter(chunk_size=500, chunk_overlap=50)
    chunks = splitter.split_documents(docs)
    print(f"\n3. CHUNKING & INDEXING:")
    print(f"   Split into {len(chunks)} chunks for document_id={doc_id}")

    vstore = VectorStore()
    embedder = Embedder()

    embeddings = embedder.embed_documents([c.page_content for c in chunks])

    vstore.add_documents(
        documents=chunks,
        embeddings=embeddings,
        document_id=doc_id,
    )
    print("   Successfully indexed SCH_BCS501.pdf chunks into ChromaDB.")

    # 4. Scheme Retriever Direct Test
    s_retriever = SchemeRetriever()
    sch_chunks = s_retriever.retrieve(
        query="Explain erosion and dilation morphological operations",
        document_id=doc_id,
        top_k=5,
    )
    print(f"\n4. SCHEME RETRIEVAL TEST:")
    print(f"   Retrieved Scheme Chunks Count: {len(sch_chunks)}")
    
    analysis = analyze_scheme_chunks(sch_chunks, query="erosion dilation")
    print(f"   Scheme Available: {analysis.scheme_available}")
    print(f"   Expected Points Found: {analysis.expected_points}")
    print(f"   Explicit Mark Distribution: {analysis.mark_distribution}")

    # 5. Real RAG Pipeline Execution Test
    pipeline = RAGPipeline()
    test_question = (
        "Explain the morphological operations of erosion and dilation in detail. "
        "Describe the role of the structuring element and explain how erosion and dilation "
        "are used in binary image processing with suitable diagrams."
    )
    print(f"\n5. REAL END-TO-END RAG PIPELINE EXECUTION:")
    print(f"   Question: '{test_question[:80]}...'")

    rag_start = time.time()
    response = pipeline.ask_vtu(
        question=test_question,
        marks=10,
    )
    rag_time = time.time() - rag_start

    print(f"\n6. E2E RAG RESPONSE RESULTS:")
    print(f"   Total Response Time: {rag_time:.2f}s")
    print(f"   Resolved Marks: {response.get('marks')}")
    print(f"   Subject: {response.get('subject')}")
    print(f"   Module: {response.get('module')}")
    print(f"   Question Type: {response.get('question_type')}")
    print(f"   Important Keywords: {response.get('important_keywords')}")
    print(f"   Sources Count: {len(response.get('sources', []))}")
    print(f"   Diagrams Retrieved: {len(response.get('diagrams', []))}")

    study_intel = response.get("study_intelligence", {})
    print(f"\n7. STUDY INTELLIGENCE SCHEME METRICS:")
    print(f"   scheme_available: {study_intel.get('scheme_available')}")
    print(f"   scheme_coverage: {study_intel.get('scheme_coverage')}")
    print(f"   scheme_expected_points: {study_intel.get('scheme_expected_points')}")
    print(f"   scheme_mark_distribution: {study_intel.get('scheme_mark_distribution')}")

    print(f"\n8. GENERATED VTU ANSWER SAMPLE (First 600 chars):")
    print("-" * 70)
    print(response.get("answer", "")[:600])
    print("-" * 70)

    print("\n[OK] Phase 21 Real API test execution completed successfully!")


if __name__ == "__main__":
    main()
