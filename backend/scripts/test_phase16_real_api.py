"""
scripts/test_phase16_real_api.py
---------------------------------

Phase 16 real API endpoint & static image URL accessibility validator.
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
from app.ai.rag_pipeline import RAGPipeline

DOC_ID = "6817563a-a02f-462f-8b06-f479e735403e"

Q_WITH_DIAGRAM = (
    "Explain the morphological operations of erosion and dilation in detail. "
    "Describe the role of the structuring element and explain how erosion and dilation "
    "are used in binary image processing with suitable diagrams."
)

Q_WITHOUT_DIAGRAM = "What is morphological erosion?"

def test_diagram_question():
    db = SessionLocal()
    start_time = time.perf_counter()
    try:
        pipeline = RAGPipeline()
        res = pipeline.ask_vtu(
            question=Q_WITH_DIAGRAM,
            marks=10,
            document_id=DOC_ID,
            db=db,
        )
        elapsed = time.perf_counter() - start_time

        print("=== 1. REAL ENDPOINT TEST (WITH DIAGRAMS) ===")
        print(f"Elapsed Time: {elapsed:.2f}s")
        print(f"marks: {res.get('marks')}")
        print(f"subject: {res.get('subject')}")
        print(f"module: {res.get('module')}")
        print(f"question_type: {res.get('question_type')}")
        print(f"diagrams count: {len(res.get('diagrams', []))}")

        print("\n--- DIAGRAM ACCESSIBILITY CHECK ---")
        for i, d in enumerate(res.get("diagrams", []), 1):
            img_url = d.get("image_url", "")
            img_path = d.get("image_path", "")
            full_path = BACKEND_DIR / "uploads" / img_path if img_path else None
            exists = full_path.exists() if full_path else False
            print(f"Diagram {i}: URL='{img_url}' | Path Exists={exists} | Caption='{d.get('caption')[:50]}...'")

        print("\n--- GROUNDED KEYWORDS ---")
        print(json.dumps(res.get("important_keywords", []), indent=2))

        print("\n--- ANSWER SNIPPET ---")
        print(res.get("answer", "")[:400] + "...\n")

        return res, elapsed
    finally:
        db.close()

def test_no_diagram_question():
    db = SessionLocal()
    start_time = time.perf_counter()
    try:
        pipeline = RAGPipeline()
        res = pipeline.ask_vtu(
            question=Q_WITHOUT_DIAGRAM,
            marks=5,
            document_id=DOC_ID,
            db=db,
        )
        elapsed = time.perf_counter() - start_time

        print("=== 2. REAL ENDPOINT TEST (WITHOUT DIAGRAMS) ===")
        print(f"Elapsed Time: {elapsed:.2f}s")
        print(f"marks: {res.get('marks')}")
        print(f"diagrams count: {len(res.get('diagrams', []))}")
        print(f"diagrams list: {res.get('diagrams', [])}")
        return res, elapsed
    finally:
        db.close()

if __name__ == "__main__":
    test_diagram_question()
    test_no_diagram_question()
