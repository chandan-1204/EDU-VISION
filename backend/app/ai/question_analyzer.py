"""
app/ai/question_analyzer.py
----------------------------

VTU Question Analyzer for EDU VISION — Phase 14.

Analyzes a student question to identify:
  - Subject area (from context/keywords)
  - Module / Topic
  - Question type (definition, explanation, compare, etc.)
  - Marks (explicit or estimated)
  - Whether a diagram is likely required
  - Important concepts/keywords

This is intentionally heuristic/keyword-based (no LLM call).
It is fast, deterministic, and free — suitable for every query.

Supported marks: 5, 6, 7, 8, 10
Unsupported marks (e.g. 2, 15) are rejected at the API layer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Optional

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

SUPPORTED_MARKS = {5, 6, 7, 8, 10}

# Helper for module detection
def extract_module_from_text(text: Optional[str]) -> Optional[str]:
    """Extract module identifier (e.g. 'Module 5') from string text or filename."""
    if not text:
        return None
    match = re.search(r"\b(?:module|mod)[\s\-_]*([1-5]|\d+)\b", text, re.IGNORECASE)
    if match:
        return f"Module {match.group(1)}"
    return None


# Question type keyword patterns — ordered from most-specific to least-specific
_QUESTION_TYPE_PATTERNS: list[tuple[str, list[str]]] = [
    ("definition", [
        "what is", "what are", "define", "definition", "definition of",
        "meaning of", "term", "concept of",
    ]),
    ("comparison", [
        "differentiate", "difference between", "differences between",
        "compare and contrast", "distinguish", "compare", "comparison",
        "similarities", "vs ", "versus",
    ]),
    ("advantages_disadvantages", [
        "advantages and disadvantages", "merits and demerits",
        "pros and cons", "advantages", "disadvantages",
        "merits", "demerits",
    ]),
    ("architecture", [
        "architecture", "block diagram", "structural diagram",
        "components of", "layers of", "organization of",
        "design of", "framework of",
    ]),
    ("explanation", [
        "explain", "explanation", "describe", "description",
        "elaborate", "discuss", "illustrate", "detail",
        "brief note", "short note", "write about", "write a note",
    ]),
    ("working_principle", [
        "how does", "how do", "working of", "working principle",
        "principle of", "mechanism of", "operation of",
        "how it works", "how does it work", "explain the working",
    ]),
    ("algorithm", [
        "algorithm", "pseudocode", "pseudo code", "flowchart",
        "flow chart", "procedure for",
    ]),
    ("process", [
        "process of", "processing", "pipeline", "workflow",
        "sequence of", "phases of", "stages of",
    ]),
    ("steps", [
        "steps", "step by step", "step-by-step",
        "procedure", "methodology",
    ]),
    ("numerical", [
        "calculate", "compute the", "solve the", "numerical",
        "given that", "prove that", "derivation", "formula for",
        "given values", "find the value",
    ]),
    ("applications", [
        "applications of", "application of", "uses of",
        "real-world", "real world", "examples of", "used in",
    ]),
]

# Keywords that strongly suggest a diagram is relevant
_DIAGRAM_KEYWORDS: list[str] = [
    "architecture", "block diagram", "diagram", "figure", "illustration",
    "draw", "sketch", "flowchart", "flow chart", "circuit",
    "layout", "structure", "organization", "layers",
    "working", "principle", "design", "components",
    "pipeline", "network", "model", "framework",
    "system", "process", "stages",
]

# Common VTU subject indicators
_SUBJECT_INDICATORS: dict[str, list[str]] = {
    "Computer Vision": [
        "computer vision", "vision", "image", "pixel", "segmentation", "edge detection", "canny",
        "hough transform", "sift", "surf", "orb", "feature extraction",
        "optical flow", "morphology", "histogram", "convolution",
        "convolutional", "cnn", "deep learning", "neural network",
        "object detection", "face recognition", "thresholding",
        "filtering", "fourier", "haar", "viola jones",
    ],
    "Machine Learning": [
        "machine learning", "regression", "classification", "clustering", "decision tree",
        "random forest", "svm", "support vector", "naive bayes",
        "k-means", "k nearest", "gradient descent", "backpropagation",
        "overfitting", "underfitting", "bias", "variance", "cross validation",
        "precision", "recall", "f1 score", "roc curve",
    ],
    "Data Structures": [
        "data structure", "data structures", "array", "linked list", "stack", "queue", "tree", "binary tree",
        "graph", "heap", "hash table", "sorting", "searching",
        "traversal", "bfs", "dfs", "dijkstra", "dynamic programming",
    ],
    "Operating Systems": [
        "operating system", "operating systems", "process", "thread", "scheduling", "deadlock", "semaphore",
        "mutex", "memory management", "paging", "segmentation",
        "file system", "ipc", "synchronization", "critical section",
    ],
    "Computer Networks": [
        "computer network", "computer networks", "tcp", "udp", "ip", "http", "dns", "dhcp", "routing",
        "switching", "osi model", "protocol", "bandwidth",
        "latency", "network topology", "ethernet", "wifi",
    ],
    "Database Management": [
        "database", "dbms", "sql", "nosql", "normalization", "er diagram", "transaction",
        "acid", "indexing", "query", "join", "relational",
        "stored procedure", "trigger", "view", "schema",
    ],
    "Software Engineering": [
        "software engineering", "sdlc", "agile", "scrum", "waterfall", "spiral",
        "requirements", "testing", "design pattern", "uml",
        "architecture", "microservices", "deployment",
    ],
}

# Marks estimation heuristics
# Longer, more complex questions → higher marks
_MARKS_ESTIMATION_KEYWORDS: dict[int, list[str]] = {
    10: [
        "explain in detail", "explain with diagram", "explain with example",
        "describe in detail", "elaborate", "detailed explanation",
        "with neat diagram", "with suitable diagram", "with examples",
        "with neat sketch", "10 marks",
    ],
    8: [
        "briefly explain", "write a note on", "describe", "discuss",
        "explain the", "8 marks",
    ],
    6: [
        "short note", "briefly", "outline", "summarize", "6 marks",
    ],
    5: [
        "define", "what is", "what are", "list", "mention", "5 marks",
    ],
}


# ---------------------------------------------------------------------------
# Result dataclass
# ---------------------------------------------------------------------------

@dataclass
class QuestionAnalysis:
    """
    Result of analyzing a VTU exam question.

    All fields have safe defaults so partial analysis never crashes.
    """

    question: str = ""
    subject: str = "Unknown"
    module: Optional[str] = None
    topic: str = ""
    question_type: str = "explanation"
    marks: int = 5
    marks_was_estimated: bool = True
    diagram_likely: bool = False
    important_concepts: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "question": self.question,
            "subject": self.subject,
            "module": self.module,
            "topic": self.topic,
            "question_type": self.question_type,
            "marks": self.marks,
            "marks_was_estimated": self.marks_was_estimated,
            "diagram_likely": self.diagram_likely,
            "important_concepts": self.important_concepts,
        }


# ---------------------------------------------------------------------------
# Analyzer
# ---------------------------------------------------------------------------

class QuestionAnalyzer:
    """
    Heuristic VTU question analyzer.

    Requires no external service or LLM call.
    Designed for speed and determinism.
    """

    def analyze(
        self,
        question: str,
        marks: Optional[int] = None,
    ) -> QuestionAnalysis:
        """
        Analyze a VTU student question.

        Args:
            question: The student's exam question text.
            marks: Explicit marks value if provided by the user.
                   If None, marks are estimated from the question.

        Returns:
            QuestionAnalysis dataclass with all identified properties.

        Raises:
            ValueError: If marks is provided but not in SUPPORTED_MARKS.
        """

        if not question or not question.strip():
            return QuestionAnalysis(
                question=question,
                subject="Unknown",
                question_type="explanation",
                marks=5,
                marks_was_estimated=True,
            )

        # Validate explicit marks
        if marks is not None:
            if marks not in SUPPORTED_MARKS:
                raise ValueError(
                    f"Unsupported marks value: {marks}. "
                    f"Supported values are: {sorted(SUPPORTED_MARKS)}"
                )

        q_lower = question.lower().strip()

        question_type = self._identify_question_type(q_lower)
        subject = self._identify_subject(q_lower)
        topic = self._extract_topic(question, q_lower, question_type)
        diagram_likely = self._needs_diagram(q_lower, question_type)
        concepts = self._extract_concepts(question, q_lower)

        if marks is not None:
            estimated_marks = marks
            was_estimated = False
        else:
            estimated_marks = self._estimate_marks(q_lower, question_type)
            was_estimated = True

        module = extract_module_from_text(question)

        return QuestionAnalysis(
            question=question,
            subject=subject,
            module=module,
            topic=topic,
            question_type=question_type,
            marks=estimated_marks,
            marks_was_estimated=was_estimated,
            diagram_likely=diagram_likely,
            important_concepts=concepts,
        )

    def _identify_question_type(self, q_lower: str) -> str:
        """
        Identify the primary/dominant question type for mixed complex questions.
        Priority: comparison > working_principle > architecture > numerical > algorithm > definition > explanation.
        """
        # Highest priority: Comparison dominates mixed queries
        for kw in ["differentiate", "difference between", "differences between", "compare and contrast", "distinguish", "compare", "comparison", "similarities", "vs ", "versus"]:
            if re.search(r"\b" + re.escape(kw.strip()) + r"\b", q_lower):
                return "comparison"

        # Working principle dominates definition/explanation
        for kw in ["working of", "working principle", "mechanism of", "how does", "how do", "how it works", "explain the working"]:
            if re.search(r"\b" + re.escape(kw.strip()) + r"\b", q_lower):
                return "working_principle"

        # Architecture dominates general explanation
        for kw in ["architecture", "block diagram", "components of", "organization of"]:
            if re.search(r"\b" + re.escape(kw.strip()) + r"\b", q_lower):
                return "architecture"

        # Numerical dominates general explanation
        for kw in ["calculate", "compute the", "solve the", "numerical"]:
            if re.search(r"\b" + re.escape(kw.strip()) + r"\b", q_lower):
                return "numerical"

        # Advantages/Disadvantages check (dominates 'what are' definition check)
        for kw in ["advantages", "disadvantages", "pros and cons", "merits", "demerits", "limitations", "drawbacks"]:
            if re.search(r"\b" + re.escape(kw.strip()) + r"\b", q_lower):
                return "advantages_disadvantages"

        # Definition check
        for kw in ["what is", "what are", "define", "definition"]:
            if re.search(r"\b" + re.escape(kw.strip()) + r"\b", q_lower):
                return "definition"

        # Applications check
        for kw in ["applications of", "application of", "uses of", "used in"]:
            if re.search(r"\b" + re.escape(kw.strip()) + r"\b", q_lower) and not any(w in q_lower for w in ["explain", "describe", "compare"]):
                return "applications"

        return "explanation"

    def _identify_subject(self, q_lower: str) -> str:
        """Identify the most likely subject area."""
        best_subject = "Unknown"
        best_count = 0

        for subject, keywords in _SUBJECT_INDICATORS.items():
            count = 0
            for kw in keywords:
                pattern = r"\b" + re.escape(kw.strip()) + r"\b"
                if re.search(pattern, q_lower):
                    # Direct subject name matches carry higher weight
                    count += 3 if kw.lower() == subject.lower() else 1
            if count > best_count:
                best_count = count
                best_subject = subject

        return best_subject

    def _extract_topic(
        self,
        question: str,
        q_lower: str,
        question_type: str,
    ) -> str:
        """
        Extract the main topic from the question.

        Uses a simple heuristic: strip the question verb/preamble
        and return the remaining noun phrase.
        """
        # Remove common question prefixes
        prefixes = [
            r"^(explain|define|describe|discuss|compare|differentiate|"
            r"list|mention|state|derive|calculate|find|compute|solve|"
            r"illustrate|elaborate|outline|summarize|write a note on|"
            r"write short note on|briefly explain|explain with diagram|"
            r"explain with example|explain in detail)\s+(the\s+|a\s+|an\s+)?",
            r"^what (is|are)\s+(the\s+|a\s+|an\s+)?",
            r"^how (does|do|is|are)\s+",
        ]

        topic = question.strip()
        for pattern in prefixes:
            topic = re.sub(pattern, "", topic, flags=re.IGNORECASE).strip()

        # Remove trailing question marks and punctuation
        topic = topic.rstrip("?.,;:").strip()

        # Capitalize first letter
        if topic:
            topic = topic[0].upper() + topic[1:]

        # Fallback: use first 60 chars of question
        if not topic or len(topic) < 3:
            topic = question.strip()[:60].rstrip("?.,;:")

        return topic

    def _needs_diagram(self, q_lower: str, question_type: str) -> bool:
        """
        Determine if a diagram is likely required for this question.

        True if:
        - The question explicitly asks for a diagram/sketch/drawing/figure/illustration.
        - The question type intrinsically requires visual structure (architecture, working_principle, algorithm).

        For simple definition, explanation, applications, or comparisons, default to False
        unless an explicit diagram request word is present.
        """
        # Explicit diagram request words/phrases
        diagram_request_words = [
            "diagram", "diagrams", "draw", "sketch", "figure", "illustration",
            "neat diagram", "suitable diagram", "suitable diagrams",
            "with diagram", "with diagrams", "with suitable diagram",
            "with suitable diagrams", "with neat diagram", "with neat sketch",
            "block diagram", "flowchart", "flow chart",
        ]
        for w in diagram_request_words:
            pattern = r"\b" + re.escape(w) + r"\b"
            if re.search(pattern, q_lower):
                return True

        # Question types that intrinsically require a diagram
        if question_type in {"architecture", "working_principle", "algorithm"}:
            return True

        # Definition, explanation, applications, compare, numerical, etc. default to False
        return False

    def _extract_concepts(
        self,
        question: str,
        q_lower: str,
    ) -> list[str]:
        """
        Extract important technical concepts directly present in the question.

        Returns up to 8 meaningful technical terms.
        """
        concepts: list[str] = []

        # Extract noun phrases / capitalized technical terms from question
        words = re.findall(r"\b[A-Z][a-zA-Z]+\b", question)
        for word in words:
            if (
                len(word) > 3
                and word.lower() not in {
                    "explain", "describe", "define", "what",
                    "with", "from", "that", "this", "these",
                    "those", "their", "there", "where", "when",
                    "which", "while", "write", "note", "find",
                    "given", "using", "example", "shows", "about",
                }
            ):
                if word not in concepts:
                    concepts.append(word)

        # Also check multi-word terms present in question lower text
        for subject_kws in _SUBJECT_INDICATORS.values():
            for kw in subject_kws:
                pattern = r"\b" + re.escape(kw.strip()) + r"\b"
                if re.search(pattern, q_lower) and kw.title() not in concepts:
                    if len(kw) > 3:
                        concepts.append(kw.title())

        # Deduplicate while preserving order, limit to 8
        seen: set[str] = set()
        unique: list[str] = []
        for c in concepts:
            if c.lower() not in seen:
                seen.add(c.lower())
                unique.append(c)
            if len(unique) >= 8:
                break

        return unique

    def _estimate_marks(self, q_lower: str, question_type: str) -> int:
        """
        Estimate appropriate marks from question complexity.

        Uses keyword heuristics. Defaults to 5 if uncertain.
        """
        # Check explicit marks-hinting phrases from high to low
        for marks_val in [10, 8, 6, 5]:
            hints = _MARKS_ESTIMATION_KEYWORDS.get(marks_val, [])
            if any(hint in q_lower for hint in hints):
                return marks_val

        # Fall back on question type
        type_marks: dict[str, int] = {
            "architecture": 10,
            "working_principle": 8,
            "algorithm": 8,
            "process": 8,
            "differentiate": 6,
            "compare": 6,
            "advantages_disadvantages": 6,
            "describe": 6,
            "steps": 6,
            "explanation": 5,
            "definition": 5,
            "applications": 5,
            "numerical": 8,
        }
        return type_marks.get(question_type, 5)


# ---------------------------------------------------------------------------
# Module-level convenience function
# ---------------------------------------------------------------------------

_analyzer = QuestionAnalyzer()


def analyze_question(
    question: str,
    marks: Optional[int] = None,
) -> QuestionAnalysis:
    """
    Module-level convenience wrapper around QuestionAnalyzer.

    Args:
        question: Student exam question.
        marks: Optional explicit mark value (must be in {5, 6, 7, 8, 10}).

    Returns:
        QuestionAnalysis with all detected properties.

    Raises:
        ValueError: If marks is invalid.
    """
    return _analyzer.analyze(question, marks=marks)
