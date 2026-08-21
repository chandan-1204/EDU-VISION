"""
scripts/test_phase24_real_api.py
---------------------------------

Real end-to-end API validation script for Phase 24 — VTU Mock Exam & Student Answer Evaluation Intelligence.

Tests real documents:
- BAI151A-module-5-textbook.pdf
- SCH_BCS501.pdf

Scenarios tested:
1. Generate 5-mark mock question.
2. Generate 10-mark Module 5 mock paper.
3. Generate multi-question mock paper.
4. Submit a strong student answer.
5. Submit a partially correct student answer.
6. Submit answer to a diagram-required question.
7. Submit answer to a numerical/equation question.
8. Test system textbook fallback without document_id.
"""

import sys
import time
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from app.ai.rag_pipeline import RAGPipeline

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def main():
    print("=" * 75)
    print("  EDU-VISION — PHASE 24 REAL API TEST (MOCK EXAM & ANSWER EVALUATION)")
    print("=" * 75)

    pipeline = RAGPipeline()

    # Scenario 1: Generate 5-mark mock question
    print("\n" + "-" * 75)
    print("SCENARIO 1: Generate 5-Mark Mock Question")
    print("-" * 75)
    t0 = time.time()
    mock1 = pipeline.generate_mock_exam(subject="Computer Vision", module="Module 5", num_questions=1, marks_per_question=5)
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Paper Title: {mock1.get('title')}")
    print(f"Total Marks: {mock1.get('total_marks')}")
    print(f"Questions Generated: {len(mock1.get('questions', []))}")
    if mock1.get("questions"):
        q = mock1["questions"][0]
        print(f"  Q1 ({q.get('marks')} Marks): {q.get('question')}")

    # Scenario 2: Generate 10-mark Module 5 paper
    print("\n" + "-" * 75)
    print("SCENARIO 2: Generate 10-Mark Module 5 Mock Paper")
    print("-" * 75)
    t0 = time.time()
    mock2 = pipeline.generate_mock_exam(subject="Computer Vision", module="Module 5", num_questions=1, marks_per_question=10)
    print(f"Elapsed: {time.time() - t0:.2f}s")
    if mock2.get("questions"):
        q = mock2["questions"][0]
        print(f"  Q1 ({q.get('marks')} Marks): {q.get('question')}")

    # Scenario 3: Generate Multi-Question Paper (5 questions, 50 marks)
    print("\n" + "-" * 75)
    print("SCENARIO 3: Generate 5-Question 50-Mark Mock Examination")
    print("-" * 75)
    t0 = time.time()
    mock3 = pipeline.generate_mock_exam(subject="Computer Vision", module="Module 5", num_questions=5, total_marks=50)
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Total Questions: {len(mock3.get('questions', []))}")
    for q in mock3.get("questions", []):
        print(f"  Q{q.get('question_number')} [{q.get('marks')}M]: {q.get('question')}")

    # Scenario 4: Submit Strong Student Answer
    print("\n" + "-" * 75)
    print("SCENARIO 4: Evaluate Strong Student Answer")
    print("-" * 75)
    q_str = "Explain morphological erosion and dilation with suitable diagrams."
    ans_strong = (
        "Erosion is a fundamental morphological operation that shrinks binary objects by removing pixels on object boundaries "
        "based on a structuring element. Dilation expands binary objects by adding pixels on object boundaries using a structuring element. "
        "Figure 1 illustrates the structuring element sliding over the binary image during erosion and dilation."
    )
    t0 = time.time()
    eval4 = pipeline.evaluate_mock_answer(question=q_str, maximum_marks=10, student_answer=ans_strong)
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Estimated Marks: {eval4.get('estimated_marks')} / {eval4.get('maximum_marks')}")
    print(f"Score Percentage: {eval4.get('score_percentage')}%")
    print(f"Covered Points: {eval4.get('evaluation', {}).get('covered_points')}")
    print(f"Strengths: {eval4.get('feedback', {}).get('strengths')}")

    # Scenario 5: Submit Partially Correct Answer (No Diagram)
    print("\n" + "-" * 75)
    print("SCENARIO 5: Evaluate Partially Correct Student Answer (Missing Diagram)")
    print("-" * 75)
    ans_part = "Erosion removes pixels on object boundaries. Dilation adds pixels on object boundaries."
    t0 = time.time()
    eval5 = pipeline.evaluate_mock_answer(question=q_str, maximum_marks=10, student_answer=ans_part)
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Estimated Marks: {eval5.get('estimated_marks')} / {eval5.get('maximum_marks')}")
    print(f"Diagram Required: {eval5.get('evaluation', {}).get('diagram_required')}")
    print(f"Diagram Present: {eval5.get('evaluation', {}).get('diagram_present')}")
    print(f"Improvements Needed: {eval5.get('feedback', {}).get('improvements')}")

    # Scenario 6: Submit Answer to Diagram-Required Question
    print("\n" + "-" * 75)
    print("SCENARIO 6: Evaluate Answer to Diagram-Required Question")
    print("-" * 75)
    q_diag = "Draw and explain the block diagram of Canny edge detector."
    ans_diag = "Canny edge detection includes 1. Gaussian smoothing, 2. Gradient magnitude calculation, 3. Non-maximum suppression, and 4. Hysteresis thresholding. Diagram figure shows block layout."
    t0 = time.time()
    eval6 = pipeline.evaluate_mock_answer(question=q_diag, maximum_marks=10, student_answer=ans_diag)
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Estimated Marks: {eval6.get('estimated_marks')} / {eval6.get('maximum_marks')}")
    print(f"Diagram Present: {eval6.get('evaluation', {}).get('diagram_present')}")

    # Scenario 7: Submit Answer to Numerical / Equation Question
    print("\n" + "-" * 75)
    print("SCENARIO 7: Evaluate Numerical / Formula Answer")
    print("-" * 75)
    q_num = "Calculate 3x3 median filtering result."
    ans_num = "Given data: 3x3 array = [10, 20, 30, 40, 50, 60, 70, 80, 90]. Formula: Median of sorted array. Substitution: sorted array index 4. Calculation: 50. Final answer = 50."
    t0 = time.time()
    eval7 = pipeline.evaluate_mock_answer(question=q_num, maximum_marks=8, student_answer=ans_num)
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Estimated Marks: {eval7.get('estimated_marks')} / {eval7.get('maximum_marks')}")
    print(f"Numerical Required: {eval7.get('evaluation', {}).get('numerical_required')}")

    # Scenario 8: Test System Textbook Fallback (No Document ID)
    print("\n" + "-" * 75)
    print("SCENARIO 8: System Textbook Fallback (document_id = None)")
    print("-" * 75)
    t0 = time.time()
    eval8 = pipeline.evaluate_mock_answer(question="Explain structuring element.", maximum_marks=7, student_answer="A structuring element is a small shape matrix used to interact with an image.", document_id=None)
    print(f"Elapsed: {time.time() - t0:.2f}s")
    print(f"Estimated Marks: {eval8.get('estimated_marks')} / {eval8.get('maximum_marks')}")

    print("\n" + "=" * 75)
    print("[OK] Phase 24 Real API test script executed successfully!")
    print("=" * 75)


if __name__ == "__main__":
    main()
