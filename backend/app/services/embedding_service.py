"""OpenAI text embedding service."""

from __future__ import annotations

import sys
from typing import TYPE_CHECKING

from openai import OpenAI

from app.config import settings

if TYPE_CHECKING:
    from openai import OpenAI as OpenAIClient

DEFAULT_EMBEDDING_MODEL = "text-embedding-3-small"
_PLACEHOLDER_API_KEYS = {"", "sk-your-key-here"}


class EmbeddingServiceError(Exception):
    """Base error for embedding failures."""


class MissingApiKeyError(EmbeddingServiceError):
    """Raised when OPENAI_API_KEY is not configured."""


class EmptyTextError(EmbeddingServiceError):
    """Raised when embedding input text is empty."""


def _validate_text(text: str) -> str:
    if not text or not text.strip():
        raise EmptyTextError("Embedding input text must not be empty")
    return text


def _validate_texts(texts: list[str]) -> list[str]:
    if not texts:
        raise EmptyTextError("Embedding input list must not be empty")
    return [_validate_text(text) for text in texts]


class EmbeddingService:
    """Generate OpenAI embeddings for text inputs."""

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        client: OpenAIClient | None = None,
    ) -> None:
        self._api_key = api_key if api_key is not None else settings.openai_api_key
        self._model = model or settings.embedding_model or DEFAULT_EMBEDDING_MODEL
        self._client = client

    def _get_client(self) -> OpenAIClient:
        if not self._api_key or self._api_key in _PLACEHOLDER_API_KEYS:
            raise MissingApiKeyError(
                "OPENAI_API_KEY is missing. Set it in backend/.env before calling embeddings."
            )
        if self._client is None:
            self._client = OpenAI(api_key=self._api_key)
        return self._client

    def embed_text(self, text: str) -> list[float]:
        """Embed a single text string."""
        validated = _validate_text(text)
        response = self._get_client().embeddings.create(
            input=validated,
            model=self._model,
        )
        return response.data[0].embedding

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """Embed multiple text strings in one API call."""
        validated = _validate_texts(texts)
        response = self._get_client().embeddings.create(
            input=validated,
            model=self._model,
        )
        return [item.embedding for item in response.data]


_default_service: EmbeddingService | None = None


def _get_default_service() -> EmbeddingService:
    global _default_service
    if _default_service is None:
        _default_service = EmbeddingService()
    return _default_service


def embed_text(text: str) -> list[float]:
    """Embed a single text string using the default service."""
    return _get_default_service().embed_text(text)


def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed multiple text strings using the default service."""
    return _get_default_service().embed_texts(texts)


def main() -> None:
    if len(sys.argv) < 2:
        print('Usage: python -m app.services.embedding_service "text to embed"')
        sys.exit(1)

    text = " ".join(sys.argv[1:])
    try:
        vector = embed_text(text)
    except EmbeddingServiceError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    print(f"Model: {settings.embedding_model}")
    print(f"Dimensions: {len(vector)}")
    print(f"Preview: {vector[:5]}")


if __name__ == "__main__":
    main()
