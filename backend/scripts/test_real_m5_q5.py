"""
scripts/test_real_m5_q5.py
--------------------------

Run real Module 5 10-mark evaluation question through RAGPipeline.
"""

import json
import sys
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
QUESTION = (
    "Explain the morphological operations of erosion and dilation in detail. "
    "Describe the role of the structuring element and explain how erosion and dilation "
    "are used in binary image processing with suitable diagrams."
)

def main():
    db = SessionLocal()
    try:
        pipeline = RAGPipeline()
        result = pipeline.ask_vtu(
            question=QUESTION,
            marks=10,
            document_id=DOC_ID,
            db=db,
        )

        print("=== REAL ENDPOINT RESULT ===")
        print(f"marks: {result.get('marks')}")
        print(f"subject: {result.get('subject')}")
        print(f"module: {result.get('module')}")
        print(f"question_type: {result.get('question_type')}")
        print(f"diagrams count: {len(result.get('diagrams', []))}")
        print("\n--- DIAGRAMS RETRIEVED ---")
        for i, d in enumerate(result.get("diagrams", []), 1):
            print(f"Diagram {i}: Page {d.get('page')} | Caption: {d.get('caption')}")

        print("\n--- KEYWORDS RETURNED ---")
        print(json.dumps(result.get("important_keywords", []), indent=2))

        print("\n--- GENERATED ANSWER ---")
        print(result.get("answer"))

    finally:
        db.close()

if __name__ == "__main__":
    main()
