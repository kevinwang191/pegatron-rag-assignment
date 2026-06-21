"""Unit tests for RAG service and /ask route."""

import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.services.rag_service import RagService, RagValidationError
from app.services.vector_store_service import CollectionNotFoundError


class TestRagService(unittest.TestCase):
    def setUp(self) -> None:
        self.embedding_service = MagicMock()
        self.vector_store = MagicMock()
        self.openai_client = MagicMock()
        self.rag_service = RagService(
            embedding_service=self.embedding_service,
            vector_store=self.vector_store,
            api_key="test-key",
            chat_model="gpt-4o-mini",
            client=self.openai_client,
        )

    def test_ask_returns_answer_and_sources(self) -> None:
        self.embedding_service.embed_text.return_value = [0.1, 0.2]
        self.vector_store.search.return_value = [
            {
                "chunk_id": "doc-chunk-0",
                "text": "LightRAG compares with GraphRAG on retrieval quality.",
                "page_number": 3,
                "chunk_index": 0,
                "distance": 0.12,
            }
        ]
        completion = MagicMock()
        completion.choices = [
            MagicMock(message=MagicMock(content="LightRAG differs from GraphRAG."))
        ]
        self.openai_client.chat.completions.create.return_value = completion

        result = self.rag_service.ask("doc123", "Compare LightRAG with GraphRAG", top_k=3)

        self.assertIn("LightRAG", result.answer)
        self.assertEqual(len(result.sources), 1)
        self.assertEqual(result.sources[0].page_number, 3)
        self.assertEqual(result.sources[0].chunk_id, "doc-chunk-0")
        self.assertEqual(result.sources[0].distance, 0.12)
        self.assertIn("GraphRAG", result.sources[0].text_preview)

    def test_ask_empty_question_raises(self) -> None:
        with self.assertRaises(RagValidationError):
            self.rag_service.ask("doc123", "   ", top_k=5)

    def test_ask_no_retrieved_chunks_returns_insufficient_evidence(self) -> None:
        self.embedding_service.embed_text.return_value = [0.1, 0.2]
        self.vector_store.search.return_value = []

        result = self.rag_service.ask("doc123", "What is LightRAG?", top_k=5)

        self.assertIn("cannot find enough evidence", result.answer.lower())
        self.assertEqual(result.sources, [])
        self.openai_client.chat.completions.create.assert_not_called()

    def test_ask_collection_not_found_propagates(self) -> None:
        self.embedding_service.embed_text.return_value = [0.1, 0.2]
        self.vector_store.search.side_effect = CollectionNotFoundError("missing")

        with self.assertRaises(CollectionNotFoundError):
            self.rag_service.ask("missing", "question", top_k=5)


class TestAskRoute(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    @patch("app.routes.chat_routes.RagService")
    def test_ask_endpoint_success(self, mock_rag_cls: MagicMock) -> None:
        source = MagicMock()
        source.chunk_id = "chunk-0"
        source.page_number = 2
        source.chunk_index = 0
        source.text_preview = "preview text"
        source.distance = 0.2
        mock_rag_cls.return_value.ask.return_value = MagicMock(
            answer="Answer text",
            sources=[source],
        )

        response = self.client.post(
            "/ask",
            json={
                "document_id": "abc123",
                "question": "What is LightRAG?",
                "top_k": 5,
            },
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["answer"], "Answer text")
        self.assertEqual(len(body["sources"]), 1)
        self.assertEqual(body["sources"][0]["page_number"], 2)

    @patch("app.routes.chat_routes.RagService")
    def test_ask_endpoint_document_not_found(self, mock_rag_cls: MagicMock) -> None:
        mock_rag_cls.return_value.ask.side_effect = CollectionNotFoundError(
            "Collection for document_id 'missing' does not exist"
        )

        response = self.client.post(
            "/ask",
            json={"document_id": "missing", "question": "test"},
        )

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
