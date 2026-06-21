"""Unit tests for OpenAI embedding service."""

import unittest
from unittest.mock import MagicMock, patch

from app.services.embedding_service import (
    EmbeddingService,
    EmptyTextError,
    MissingApiKeyError,
    embed_text,
    embed_texts,
)


def _mock_embedding_response(vectors: list[list[float]]) -> MagicMock:
    response = MagicMock()
    response.data = [MagicMock(embedding=vector) for vector in vectors]
    return response


class TestEmbeddingService(unittest.TestCase):
    def setUp(self) -> None:
        self.mock_client = MagicMock()
        self.service = EmbeddingService(
            api_key="test-key",
            model="text-embedding-3-small",
            client=self.mock_client,
        )

    def test_embed_text_returns_vector(self) -> None:
        self.mock_client.embeddings.create.return_value = _mock_embedding_response(
            [[0.1, 0.2, 0.3]]
        )

        vector = self.service.embed_text("hello world")

        self.assertEqual(vector, [0.1, 0.2, 0.3])
        self.mock_client.embeddings.create.assert_called_once_with(
            input="hello world",
            model="text-embedding-3-small",
        )

    def test_embed_texts_returns_vectors(self) -> None:
        self.mock_client.embeddings.create.return_value = _mock_embedding_response(
            [[0.1, 0.2], [0.3, 0.4]]
        )

        vectors = self.service.embed_texts(["first text", "second text"])

        self.assertEqual(vectors, [[0.1, 0.2], [0.3, 0.4]])
        self.mock_client.embeddings.create.assert_called_once_with(
            input=["first text", "second text"],
            model="text-embedding-3-small",
        )

    def test_empty_text_raises(self) -> None:
        with self.assertRaises(EmptyTextError):
            self.service.embed_text("   ")

    def test_empty_texts_list_raises(self) -> None:
        with self.assertRaises(EmptyTextError):
            self.service.embed_texts([])

        with self.assertRaises(EmptyTextError):
            self.service.embed_texts(["valid", "  "])

    def test_missing_api_key_raises(self) -> None:
        service = EmbeddingService(api_key="", client=self.mock_client)
        with self.assertRaises(MissingApiKeyError):
            service.embed_text("hello")

    def test_placeholder_api_key_raises(self) -> None:
        service = EmbeddingService(api_key="sk-your-key-here", client=self.mock_client)
        with self.assertRaises(MissingApiKeyError):
            service.embed_text("hello")

    @patch("app.services.embedding_service._default_service", None)
    @patch("app.services.embedding_service.EmbeddingService")
    def test_module_level_embed_text(self, mock_service_cls: MagicMock) -> None:
        instance = mock_service_cls.return_value
        instance.embed_text.return_value = [0.5]

        result = embed_text("query")

        self.assertEqual(result, [0.5])
        instance.embed_text.assert_called_once_with("query")

    @patch("app.services.embedding_service._default_service", None)
    @patch("app.services.embedding_service.EmbeddingService")
    def test_module_level_embed_texts(self, mock_service_cls: MagicMock) -> None:
        instance = mock_service_cls.return_value
        instance.embed_texts.return_value = [[0.5], [0.6]]

        result = embed_texts(["a", "b"])

        self.assertEqual(result, [[0.5], [0.6]])
        instance.embed_texts.assert_called_once_with(["a", "b"])


if __name__ == "__main__":
    unittest.main()
