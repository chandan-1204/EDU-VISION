"""
scripts/test_phase17_addition_real_api.py
------------------------------------------

Real API testing for Phase 17 Addition:
1. WITH document_id: document-scoped retrieval (Module 5 textbook)
2. WITHOUT document_id: system preloaded PDF fallback retrieval
"""

import json
import sys
import time
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# Load .env
_env_file = BACKEND_DIR / ".env"
if _env_file.exists():
    from dotenv import load_dotenv
    load_dotenv(_env_file)

from app.database.database import SessionLocal
from app.database.repositories.document_repository import get_document
from app.ai.rag_pipeline import RAGPipeline

DOC_ID = "6817563a-a02f-462f-8b06-f479e735403e"

def main():
    db = SessionLocal()
    pipeline = RAGPipeline()

    doc = get_document(db, DOC_ID)
    owner_id = doc.owner_id if doc else None

    print("==========================================================================")
    print("  PHASE 17 ADDITION REAL API TEST — SYSTEM PDF FALLBACK & DOC SCOPING")
    print("==========================================================================")

    # 1. WITH document_id
    print("\n--- 1. TEST WITH document_id (Document Scoped) ---")
    print(f"Document ID: {DOC_ID}")
    q1 = "Explain the morphological operations of erosion and dilation with suitable diagrams."
    start = time.perf_counter()
    res1 = pipeline.ask_vtu(
        question=q1,
        marks=10,
        document_id=DOC_ID,
        user_id=owner_id,
        db=db,
    )
    t1 = time.perf_counter() - start

    print(f"Response Time: {t1:.2f}s")
    print(f"marks: {res1.get('marks')}")
    print(f"module: {res1.get('module')}")
    print(f"diagrams count: {len(res1.get('diagrams', []))}")
    print(f"sources count: {len(res1.get('sources', []))}")
    if res1.get("sources"):
        doc_ids = set(s.get("metadata", {}).get("document_id") for s in res1.get("sources"))
        print(f"Retrieved Chunks Document IDs: {doc_ids}")
        assert all(str(d) == DOC_ID for d in doc_ids if d), "Error: Chunk from wrong document retrieved!"

    # 2. WITHOUT document_id
    print("\n--- 2. TEST WITHOUT document_id (System Preloaded Fallback) ---")
    print("Document ID: None (searching preloaded system textbooks)")
    q2 = "Explain morphological erosion and structuring elements."
    start = time.perf_counter()
    res2 = pipeline.ask_vtu(
        question=q2,
        marks=5,
        document_id=None,
        user_id=owner_id,
        db=db,
    )
    t2 = time.perf_counter() - start

    print(f"Response Time: {t2:.2f}s")
    print(f"marks: {res2.get('marks')}")
    print(f"module: {res2.get('module')}")
    print(f"diagrams count: {len(res2.get('diagrams', []))}")
    print(f"sources count: {len(res2.get('sources', []))}")
    print("Answer Snippet:")
    print(res2.get("answer", "")[:300] + "...\n")

    db.close()

if __name__ == "__main__":
    main()
