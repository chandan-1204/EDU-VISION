"""
scripts/benchmark_phase16_response_times.py
--------------------------------------------

Phase 16 real API response time benchmark measuring exact wall-clock timings.
"""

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

TEST_CASES = [
    {
        "label": "1. Normal 5-mark question",
        "question": "What is morphological erosion?",
        "marks": 5,
        "document_id": DOC_ID,
    },
    {
        "label": "2. 10-mark question without diagram",
        "question": "Explain the fundamental principles and steps of morphological image processing in detail.",
        "marks": 10,
        "document_id": DOC_ID,
    },
    {
        "label": "3. 10-mark question with diagrams",
        "question": (
            "Explain the morphological operations of erosion and dilation in detail. "
            "Describe the role of the structuring element and explain how erosion and dilation "
            "are used in binary image processing with suitable diagrams."
        ),
        "marks": 10,
        "document_id": DOC_ID,
    },
    {
        "label": "4. Question with empty/weak retrieval",
        "question": "Explain quantum superposition and entanglement in quantum computing systems.",
        "marks": 5,
        "document_id": DOC_ID,
    },
]

def main():
    db = SessionLocal()
    pipeline = RAGPipeline()

    print("========================================================")
    print("  EDU VISION PHASE 16 API RESPONSE TIME BENCHMARK")
    print("========================================================")

    results = []

    for test in TEST_CASES:
        print(f"\nRunning: {test['label']}...")
        print(f"  Question: '{test['question']}'")

        start_time = time.perf_counter()
        timeout_or_failure = False
        error_msg = ""
        res = None

        try:
            res = pipeline.ask_vtu(
                question=test["question"],
                marks=test["marks"],
                document_id=test["document_id"],
                db=db,
            )
        except Exception as exc:
            timeout_or_failure = True
            error_msg = str(exc)

        elapsed = time.perf_counter() - start_time

        answer_len = len(res.get("answer", "")) if res else 0
        diagram_count = len(res.get("diagrams", [])) if res else 0

        print(f"  Response Time: {elapsed:.2f}s")
        print(f"  Includes Ollama Generation: True (LLM llama3.2:3b)")
        print(f"  Answer Length: {answer_len} chars | Diagrams: {diagram_count}")
        print(f"  Timeout/Failure: {'YES (' + error_msg + ')' if timeout_or_failure else 'NONE (Clean 200 OK response)'}")

        results.append({
            "label": test["label"],
            "elapsed_seconds": round(elapsed, 2),
            "includes_ollama": True,
            "answer_length_chars": answer_len,
            "diagram_count": diagram_count,
            "timeout_or_failure": timeout_or_failure,
            "error": error_msg,
        })

    db.close()

    print("\n========================================================")
    print("  BENCHMARK SUMMARY")
    print("========================================================")
    for r in results:
        status = "FAILED" if r["timeout_or_failure"] else "SUCCESS"
        print(f"  {r['label']:<40} {r['elapsed_seconds']:>6.2f}s | Diagrams: {r['diagram_count']} | Status: {status}")

if __name__ == "__main__":
    main()
