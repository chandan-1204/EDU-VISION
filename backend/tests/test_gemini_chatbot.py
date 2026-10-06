"""
backend/tests/test_gemini_chatbot.py
------------------------------------
Tests for Google Gemini LLM Integration and Smart Conversational Chatbot Fallback (Phase 53).
"""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch
import uuid

from app.ai.generator import ChatGemini, Generator
from app.ai.rag_pipeline import RAGPipeline
from app.api.rag.service import RAGService
from app.core.config import settings


class TestGeminiChatbotIntegration(unittest.TestCase):
    """
    Test suite verifying Gemini configuration, Generator provider handling,
    and Smart Academic Fallback in the conversational chatbot.
    """

    def setUp(self) -> None:
        self.mock_user = MagicMock()
        self.mock_user.id = uuid.uuid4()
        self.mock_user.is_active = True
        self.mock_db = MagicMock()

    def test_generator_provider_ollama(self) -> None:
        """Generator initializes Ollama when provider='ollama'."""
        gen = Generator(provider="ollama")
        self.assertEqual(gen.provider, "ollama")
        self.assertIsNotNone(gen.llm)

    @patch("google.generativeai.GenerativeModel")
    @patch("google.generativeai.configure")
    def test_generator_gemini_provider_activation(self, mock_cfg: MagicMock, mock_model_cls: MagicMock) -> None:
        """Generator activates Gemini when provider='gemini' and an API key is provided."""
        mock_instance = MagicMock()
        mock_model_cls.return_value = mock_instance

        gen = Generator(provider="gemini", api_key="test-gemini-key")
        self.assertEqual(gen.provider, "gemini")
        self.assertIsInstance(gen.llm, ChatGemini)
        mock_cfg.assert_called_with(api_key="test-gemini-key")

    @patch("google.generativeai.GenerativeModel")
    @patch("google.generativeai.configure")
    def test_chat_gemini_invoke(self, mock_cfg: MagicMock, mock_model_cls: MagicMock) -> None:
        """ChatGemini properly calls generate_content and wraps response text."""
        mock_instance = MagicMock()
        mock_response = MagicMock()
        mock_response.text = "VTU CIE requires minimum 85% attendance and 40% CIE marks."
        mock_instance.generate_content.return_value = mock_response
        mock_model_cls.return_value = mock_instance

        adapter = ChatGemini(api_key="fake-key", model_name="gemini-1.5-flash")
        res = adapter.invoke("What are CIE eligibility criteria?")

        self.assertEqual(res.content, "VTU CIE requires minimum 85% attendance and 40% CIE marks.")
        mock_instance.generate_content.assert_called_once()

    def test_generator_conversational_method(self) -> None:
        """Generator has generate_conversational prompt and executes invoke."""
        gen = Generator()
        mock_resp = MagicMock()
        mock_resp.content = "Academic guidelines for VTU students."
        with patch.object(gen.llm, "invoke", return_value=mock_resp):
            ans = gen.generate_conversational("Explain CIE requirements")
            self.assertIn("Academic guidelines", ans)

    def test_rag_pipeline_chat_with_retrieved_documents(self) -> None:
        """When uploaded documents are found, chat returns grounded answer with sources."""
        mock_retriever = MagicMock()
        mock_retriever.retrieve.return_value = [
            {
                "content": "VTU CIE criteria states 85% attendance mandatory.",
                "metadata": {"source": "VTU_Regulations_2026.pdf", "page": 12},
                "score": 0.95,
            }
        ]
        mock_generator = MagicMock()
        mock_generator.generate_super_intelligence.return_value = "As per VTU regulations, 85% attendance is required."

        pipeline = RAGPipeline(retriever=mock_retriever, generator=mock_generator)
        res = pipeline.chat(question="CIE attendance criteria?")

        self.assertEqual(res["answer"], "As per VTU regulations, 85% attendance is required.")
        self.assertEqual(len(res["sources"]), 1)
        self.assertEqual(res["sources"][0]["source"], "VTU_Regulations_2026.pdf")
        self.assertEqual(res["sources"][0]["page"], 12)

    def test_rag_pipeline_chat_smart_fallback_when_no_documents(self) -> None:
        """When NO uploaded documents match, chat triggers super intelligence fallback."""
        mock_retriever = MagicMock()
        mock_retriever.retrieve.return_value = []

        mock_generator = MagicMock()
        mock_generator.generate_super_intelligence.return_value = (
            "**VTU CIE Eligibility Criteria:**\n"
            "1. Attendance: Minimum 85% in each subject.\n"
            "2. CIE Marks: Minimum 40% (20/50 marks)."
        )

        pipeline = RAGPipeline(retriever=mock_retriever, generator=mock_generator)
        res = pipeline.chat(question="What are the VTU mandatory criteria for student CIE eligibility?")

        self.assertIn("VTU CIE Eligibility Criteria", res["answer"])
        self.assertIn("85%", res["answer"])
        self.assertEqual(res["sources"], [])

    def test_rag_pipeline_chat_greeting_intent(self) -> None:
        """Greetings are immediately answered with greeting intent without vector search."""
        mock_retriever = MagicMock()
        mock_generator = MagicMock()
        mock_generator.generate_super_intelligence.return_value = "Good morning, Dr. Rao! How can I assist you today?"

        pipeline = RAGPipeline(retriever=mock_retriever, generator=mock_generator)
        res = pipeline.chat(
            question="Good morning!",
            user_context={"name": "Dr. Rao", "role": "admin"},
        )

        self.assertEqual(res["intent"], "greeting")
        self.assertIn("Good morning", res["answer"])
        mock_retriever.retrieve.assert_not_called()

    def test_rag_pipeline_chat_performance_report_intent(self) -> None:
        """Performance report requests are answered with report intent."""
        mock_retriever = MagicMock()
        mock_generator = MagicMock()
        mock_generator.generate_super_intelligence.return_value = "# Student Performance Report\nPass rate: 95%"

        pipeline = RAGPipeline(retriever=mock_retriever, generator=mock_generator)
        res = pipeline.chat(
            question="Generate a report on student performance",
            performance_data={"total_students": 120},
        )

        self.assertEqual(res["intent"], "report")
        self.assertIn("Student Performance Report", res["answer"])

    def test_rag_service_chat_delegates_to_pipeline_chat(self) -> None:
        """RAGService.chat delegates to pipeline.chat and formats ChatResponse."""
        service = RAGService()
        mock_pipeline = MagicMock()
        mock_pipeline.chat.return_value = {
            "answer": "VTU CIE guidelines explanation.",
            "sources": [{"source": "Guidelines.pdf", "page": 3}],
            "intent": "academic",
        }
        service.pipeline = mock_pipeline

        resp = service.chat(
            question="Tell me about CIE",
            current_user=self.mock_user,
            db=self.mock_db,
        )

        self.assertEqual(resp.answer, "VTU CIE guidelines explanation.")
        self.assertEqual(len(resp.sources), 1)
        self.assertEqual(resp.sources[0].source, "Guidelines.pdf")
        self.assertEqual(resp.sources[0].page, 3)
        self.assertEqual(resp.intent, "academic")
