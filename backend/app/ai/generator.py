"""
app/ai/generator.py
-------------------

LLM Generator for EDU VISION.

Responsible for generating answers
using retrieved context.
"""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate
from langchain_ollama import ChatOllama


class Generator:
    """
    Answer generator using Ollama.
    """

    def __init__(
        self,
        model: str = "llama3.2:3b",
    ) -> None:

        self.llm = ChatOllama(
            model=model,
            temperature=0.2,
        )

        self.prompt = ChatPromptTemplate.from_template(
            """
You are EDU VISION, an AI educational assistant.

Answer ONLY using the provided context.

If the answer is not present in the context,
reply with:

"I couldn't find the answer in the uploaded study material."

Context:
{context}

Question:
{question}

Answer:
"""
        )

    def generate(
        self,
        question: str,
        context: str,
    ) -> str:
        """
        Generate an answer.
        """

        chain = self.prompt | self.llm

        response = chain.invoke(
            {
                "question": question,
                "context": context,
            }
        )

        return response.content.strip()