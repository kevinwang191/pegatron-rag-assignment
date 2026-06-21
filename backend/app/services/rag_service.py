"""RAG question answering service."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, TYPE_CHECKING

from openai import OpenAI

from app.config import settings
from app.services.embedding_service import (
    EmbeddingService,
    EmbeddingServiceError,
    _PLACEHOLDER_API_KEYS,
)
from app.services.vector_store_service import (
    CollectionNotFoundError,
    VectorStoreError,
    VectorStoreService,
)

if TYPE_CHECKING:
    from openai import OpenAI as OpenAIClient

TEXT_PREVIEW_LENGTH = 200

SYSTEM_PROMPT = """You are a helpful assistant that answers questions using only the provided document context.

Rules:
- Answer ONLY using the information in the context below.
- If the context does not contain enough evidence to answer the question, respond with: "I cannot find enough evidence in the document to answer this question."
- Do not use outside knowledge.
- When you use information from the context, be concise and accurate.
- Cite page numbers when helpful, using the format (page N)."""


class RagServiceError(Exception):
    """Base error for RAG failures."""


class RagValidationError(RagServiceError):
    """Raised when request input is invalid."""


class RagGenerationError(RagServiceError):
    """Raised when answer generation fails."""


@dataclass(frozen=True)
class SourceChunk:
    chunk_id: str
    page_number: int
    chunk_index: int
    text_preview: str
    distance: float | None = None

    def to_dict(self) -> dict[str, Any]:
        result: dict[str, Any] = {
            "chunk_id": self.chunk_id,
            "page_number": self.page_number,
            "chunk_index": self.chunk_index,
            "text_preview": self.text_preview,
        }
        if self.distance is not None:
            result["distance"] = self.distance
        return result


@dataclass(frozen=True)
class AskResult:
    answer: str
    sources: list[SourceChunk]

    def to_dict(self) -> dict[str, Any]:
        return {
            "answer": self.answer,
            "sources": [source.to_dict() for source in self.sources],
        }


def _text_preview(text: str, max_length: int = TEXT_PREVIEW_LENGTH) -> str:
    cleaned = text.strip()
    if len(cleaned) <= max_length:
        return cleaned
    return cleaned[:max_length] + "..."


def _build_context(chunks: list[dict[str, Any]]) -> str:
    if not chunks:
        return ""
    parts: list[str] = []
    for chunk in chunks:
        parts.append(
            f"[chunk_id={chunk['chunk_id']}, page={chunk['page_number']}, "
            f"index={chunk['chunk_index']}]\n{chunk['text']}"
        )
    return "\n\n".join(parts)


def _format_sources(chunks: list[dict[str, Any]]) -> list[SourceChunk]:
    return [
        SourceChunk(
            chunk_id=chunk["chunk_id"],
            page_number=int(chunk["page_number"]),
            chunk_index=int(chunk["chunk_index"]),
            text_preview=_text_preview(chunk.get("text", "")),
            distance=chunk.get("distance"),
        )
        for chunk in chunks
    ]


class RagService:
    """Retrieve relevant chunks and generate grounded answers."""

    def __init__(
        self,
        embedding_service: EmbeddingService | None = None,
        vector_store: VectorStoreService | None = None,
        api_key: str | None = None,
        chat_model: str | None = None,
        client: OpenAIClient | None = None,
    ) -> None:
        self._embedding_service = embedding_service or EmbeddingService()
        self._vector_store = vector_store or VectorStoreService()
        self._api_key = api_key if api_key is not None else settings.openai_api_key
        self._chat_model = chat_model or settings.openai_chat_model
        self._client = client

    def _get_client(self) -> OpenAIClient:
        if not self._api_key or self._api_key in _PLACEHOLDER_API_KEYS:
            raise RagGenerationError(
                "OPENAI_API_KEY is missing. Set it in backend/.env before asking questions."
            )
        if self._client is None:
            self._client = OpenAI(api_key=self._api_key)
        return self._client

    def ask(
        self,
        document_id: str,
        question: str,
        top_k: int = 5,
    ) -> AskResult:
        document_id = document_id.strip()
        question = question.strip()

        if not document_id:
            raise RagValidationError("document_id must not be empty")
        if not question:
            raise RagValidationError("question must not be empty")
        if top_k <= 0:
            raise RagValidationError("top_k must be positive")

        try:
            query_embedding = self._embedding_service.embed_text(question)
            retrieved = self._vector_store.search(document_id, query_embedding, top_k=top_k)
        except CollectionNotFoundError as exc:
            raise exc
        except EmbeddingServiceError as exc:
            raise RagGenerationError(f"Embedding failed: {exc}") from exc
        except VectorStoreError as exc:
            raise RagGenerationError(f"Retrieval failed: {exc}") from exc

        sources = _format_sources(retrieved)
        if not retrieved:
            return AskResult(
                answer="I cannot find enough evidence in the document to answer this question.",
                sources=[],
            )

        context = _build_context(retrieved)
        user_prompt = f"""Context:
{context}

Question:
{question}

Answer the question using only the context above."""

        try:
            response = self._get_client().chat.completions.create(
                model=self._chat_model,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user", "content": user_prompt},
                ],
                temperature=0.2,
            )
            answer = response.choices[0].message.content or ""
            answer = answer.strip()
        except Exception as exc:
            raise RagGenerationError(f"Answer generation failed: {exc}") from exc

        if not answer:
            answer = (
                "I cannot find enough evidence in the document to answer this question."
            )

        return AskResult(answer=answer, sources=sources)


_default_service: RagService | None = None


def _get_default_service() -> RagService:
    global _default_service
    if _default_service is None:
        _default_service = RagService()
    return _default_service


def ask(document_id: str, question: str, top_k: int = 5) -> AskResult:
    return _get_default_service().ask(document_id, question, top_k=top_k)
