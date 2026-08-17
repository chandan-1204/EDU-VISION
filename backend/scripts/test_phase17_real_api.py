"""
scripts/test_phase17_real_api.py
---------------------------------

Phase 17 real API testing on live Module 5 textbook:
BAI151A-module-5-textbook.pdf (6817563a-a02f-462f-8b06-f479e735403e).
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

TEST_QUESTIONS = [
    {
        "label": "1. 5-Mark Definition Question",
        "question": "What is morphological erosion?",
        "marks": 5,
    },
    {
        "label": "2. 10-Mark Diagram Question",
        "question": (
            "Explain the morphological operations of erosion and dilation in detail. "
            "Describe the role of the structuring element and explain how erosion and dilation "
            "are used in binary image processing with suitable diagrams."
        ),
        "marks": 10,
    },
    {
        "label": "3. Comparison Question",
        "question": "Differentiate between erosion and dilation.",
        "marks": 5,
    },
    {
        "label": "4. Working Question",
        "question": "Explain the working of morphological erosion with a suitable diagram.",
        "marks": 6,
    },
]

def main():
    db = SessionLocal()
    pipeline = RAGPipeline()

    print("========================================================")
    print("  PHASE 17 REAL ENDPOINT TESTING (BAI151A-module-5-textbook.pdf)")
    print("========================================================")

    for item in TEST_QUESTIONS:
        print(f"\n--- {item['label']} ---")
        print(f"Question: '{item['question']}'")

        start = time.perf_counter()
        res = pipeline.ask_vtu(
            question=item["question"],
            marks=item["marks"],
            document_id=DOC_ID,
            db=db,
        )
        elapsed = time.perf_counter() - start

        print(f"Elapsed Time: {elapsed:.2f}s")
        print(f"marks: {res.get('marks')}")
        print(f"module: {res.get('module')}")
        print(f"question_type: {res.get('question_type')}")
        print(f"diagrams count: {len(res.get('diagrams', []))}")

        if res.get("diagrams"):
            print("Retrieved Diagrams:")
            for d in res.get("diagrams", []):
                print(f"  - Page {d.get('page')}: URL={d.get('image_url')} | Caption='{d.get('caption')[:50]}...'")

        print("Grounded Keywords:", res.get("important_keywords", [])[:6])
        print("Answer Snippet:")
        print(res.get("answer", "")[:350] + "...\n")

    db.close()

if __name__ == "__main__":
    main()
