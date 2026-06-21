"""Unit tests for map-reduce summary service and /summary route."""

import unittest
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.main import app
from app.services.summary_service import SummaryService, SummaryValidationError
from app.services.vector_store_service import CollectionNotFoundError


def _sample_chunks(count: int) -> list[dict]:
    return [
        {
            "chunk_id": f"chunk-{i}",
            "text": f"Section {i} discusses LightRAG concepts and evaluation.",
            "page_number": i + 1,
            "chunk_index": i,
        }
        for i in range(count)
    ]


class TestSummaryService(unittest.TestCase):
    def setUp(self) -> None:
        self.vector_store = MagicMock()
        self.openai_client = MagicMock()
        self.summary_service = SummaryService(
            vector_store=self.vector_store,
            api_key="test-key",
            chat_model="gpt-4o-mini",
            client=self.openai_client,
        )

    def _mock_llm_responses(self, responses: list[str]) -> None:
        completions = []
        for text in responses:
            completion = MagicMock()
            completion.choices = [MagicMock(message=MagicMock(content=text))]
            completions.append(completion)
        self.openai_client.chat.completions.create.side_effect = completions

    def test_summarize_map_reduce_single_group(self) -> None:
        chunks = _sample_chunks(2)
        self.vector_store.get_all_chunks.return_value = chunks
        self._mock_llm_responses(["Partial summary"])

        with patch(
            "app.services.summary_service._group_chunks",
            return_value=[chunks],
        ):
            result = self.summary_service.summarize("doc123")

        self.assertEqual(result.method, "map-reduce")
        self.assertEqual(result.chunks_used, 2)
        self.assertEqual(result.summary, "Partial summary")
        self.assertEqual(self.openai_client.chat.completions.create.call_count, 1)

    def test_summarize_multiple_groups(self) -> None:
        chunks = _sample_chunks(4)
        group_a = chunks[:2]
        group_b = chunks[2:]
        self.vector_store.get_all_chunks.return_value = chunks
        self._mock_llm_responses(
            ["Partial A", "Partial B", "Combined final summary"]
        )

        with patch(
            "app.services.summary_service._group_chunks",
            return_value=[group_a, group_b],
        ):
            result = self.summary_service.summarize("doc123")

        self.assertEqual(result.chunks_used, 4)
        self.assertEqual(result.summary, "Combined final summary")
        self.assertEqual(self.openai_client.chat.completions.create.call_count, 3)

    def test_summarize_document_not_found(self) -> None:
        self.vector_store.get_all_chunks.side_effect = CollectionNotFoundError(
            "missing"
        )
        with self.assertRaises(CollectionNotFoundError):
            self.summary_service.summarize("missing")

    def test_summarize_empty_document_id(self) -> None:
        with self.assertRaises(SummaryValidationError):
            self.summary_service.summarize("   ")

    def test_summarize_no_chunks(self) -> None:
        self.vector_store.get_all_chunks.return_value = []
        with self.assertRaises(SummaryValidationError):
            self.summary_service.summarize("doc123")


class TestSummaryRoute(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)

    @patch("app.routes.chat_routes.SummaryService")
    def test_summary_endpoint_success(self, mock_service_cls: MagicMock) -> None:
        mock_service_cls.return_value.summarize.return_value = MagicMock(
            summary="Document overview",
            method="map-reduce",
            chunks_used=42,
        )

        response = self.client.post(
            "/summary",
            json={"document_id": "abc123"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["summary"], "Document overview")
        self.assertEqual(body["method"], "map-reduce")
        self.assertEqual(body["chunks_used"], 42)

    @patch("app.routes.chat_routes.SummaryService")
    def test_summary_endpoint_not_found(self, mock_service_cls: MagicMock) -> None:
        mock_service_cls.return_value.summarize.side_effect = CollectionNotFoundError(
            "Collection for document_id 'missing' does not exist"
        )

        response = self.client.post(
            "/summary",
            json={"document_id": "missing"},
        )

        self.assertEqual(response.status_code, 404)


if __name__ == "__main__":
    unittest.main()
