"""Map-reduce document summarization service."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, TYPE_CHECKING

from openai import OpenAI

from app.config import settings
from app.services.embedding_service import _PLACEHOLDER_API_KEYS
from app.services.vector_store_service import (
    CollectionNotFoundError,
    VectorStoreError,
    VectorStoreService,
)

if TYPE_CHECKING:
    from openai import OpenAI as OpenAIClient

try:
    import tiktoken

    _ENCODER = tiktoken.get_encoding("cl100k_base")
    _USE_TIKTOKEN = True
except ImportError:
    _ENCODER = None
    _USE_TIKTOKEN = False

PROMPT_RESERVE_TOKENS = 2500
MAP_SYSTEM_PROMPT = """You are summarizing excerpts from a document.
Produce a concise partial summary that preserves the most important facts, concepts, and findings.
Use only the provided excerpts. Do not invent information."""

REDUCE_SYSTEM_PROMPT = """You are combining partial summaries of a document into one final summary.
Produce a coherent, well-structured overall summary that covers the full document.
Remove redundancy while keeping important details. Do not invent information."""


class SummaryServiceError(Exception):
    """Base error for summary failures."""


class SummaryValidationError(SummaryServiceError):
    """Raised when request input is invalid."""


class SummaryGenerationError(SummaryServiceError):
    """Raised when summary generation fails."""


@dataclass(frozen=True)
class SummaryResult:
    summary: str
    method: str
    chunks_used: int

    def to_dict(self) -> dict[str, Any]:
        return {
            "summary": self.summary,
            "method": self.method,
            "chunks_used": self.chunks_used,
        }


def _count_tokens(text: str) -> int:
    if _USE_TIKTOKEN and _ENCODER is not None:
        return len(_ENCODER.encode(text))
    return len(text.split())


def _content_token_budget() -> int:
    return max(settings.llm_max_context_tokens - PROMPT_RESERVE_TOKENS, 1000)


def _chunk_block(chunk: dict[str, Any]) -> str:
    return (
        f"[page={chunk['page_number']}, index={chunk['chunk_index']}]\n"
        f"{chunk['text']}"
    )


def _group_chunks(chunks: list[dict[str, Any]], token_budget: int) -> list[list[dict[str, Any]]]:
    groups: list[list[dict[str, Any]]] = []
    current_group: list[dict[str, Any]] = []
    current_tokens = 0

    for chunk in chunks:
        block = _chunk_block(chunk)
        block_tokens = _count_tokens(block)

        if current_group and current_tokens + block_tokens > token_budget:
            groups.append(current_group)
            current_group = [chunk]
            current_tokens = block_tokens
        else:
            current_group.append(chunk)
            current_tokens += block_tokens

    if current_group:
        groups.append(current_group)

    return groups


def _group_texts(texts: list[str], token_budget: int) -> list[list[str]]:
    groups: list[list[str]] = []
    current_group: list[str] = []
    current_tokens = 0

    for text in texts:
        text_tokens = _count_tokens(text)
        if current_group and current_tokens + text_tokens > token_budget:
            groups.append(current_group)
            current_group = [text]
            current_tokens = text_tokens
        else:
            current_group.append(text)
            current_tokens += text_tokens

    if current_group:
        groups.append(current_group)

    return groups


class SummaryService:
    """Generate document summaries using map-reduce over stored chunks."""

    def __init__(
        self,
        vector_store: VectorStoreService | None = None,
        api_key: str | None = None,
        chat_model: str | None = None,
        client: OpenAIClient | None = None,
    ) -> None:
        self._vector_store = vector_store or VectorStoreService()
        self._api_key = api_key if api_key is not None else settings.openai_api_key
        self._chat_model = chat_model or settings.openai_chat_model
        self._client = client

    def _get_client(self) -> OpenAIClient:
        if not self._api_key or self._api_key in _PLACEHOLDER_API_KEYS:
            raise SummaryGenerationError(
                "OPENAI_API_KEY is missing. Set it in backend/.env before summarizing."
            )
        if self._client is None:
            self._client = OpenAI(api_key=self._api_key)
        return self._client

    def _call_llm(self, system_prompt: str, user_content: str) -> str:
        try:
            response = self._get_client().chat.completions.create(
                model=self._chat_model,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_content},
                ],
                temperature=0.2,
            )
            content = response.choices[0].message.content or ""
            return content.strip()
        except Exception as exc:
            raise SummaryGenerationError(f"Summary generation failed: {exc}") from exc

    def _map_group(self, group: list[dict[str, Any]]) -> str:
        content = "\n\n".join(_chunk_block(chunk) for chunk in group)
        user_prompt = f"""Summarize the following document excerpts:

{content}"""
        summary = self._call_llm(MAP_SYSTEM_PROMPT, user_prompt)
        if not summary:
            raise SummaryGenerationError("Received empty partial summary from model")
        return summary

    def _reduce_summaries(self, partial_summaries: list[str]) -> str:
        if not partial_summaries:
            raise SummaryGenerationError("No partial summaries to combine")

        if len(partial_summaries) == 1:
            return partial_summaries[0]

        combined = "\n\n".join(partial_summaries)
        token_budget = _content_token_budget()

        if _count_tokens(combined) <= token_budget:
            user_prompt = f"""Combine these partial summaries into one final document summary:

{combined}"""
            final = self._call_llm(REDUCE_SYSTEM_PROMPT, user_prompt)
            if not final:
                raise SummaryGenerationError("Received empty final summary from model")
            return final

        groups = _group_texts(partial_summaries, token_budget)
        next_partials = [self._reduce_summaries(group) for group in groups]
        return self._reduce_summaries(next_partials)

    def summarize(self, document_id: str) -> SummaryResult:
        document_id = document_id.strip()
        if not document_id:
            raise SummaryValidationError("document_id must not be empty")

        try:
            chunks = self._vector_store.get_all_chunks(document_id)
        except CollectionNotFoundError:
            raise
        except VectorStoreError as exc:
            raise SummaryGenerationError(f"Failed to load chunks: {exc}") from exc

        if not chunks:
            raise SummaryValidationError(
                f"No chunks found for document_id '{document_id}'"
            )

        token_budget = _content_token_budget()
        groups = _group_chunks(chunks, token_budget)

        partial_summaries = [self._map_group(group) for group in groups]
        final_summary = self._reduce_summaries(partial_summaries)

        return SummaryResult(
            summary=final_summary,
            method="map-reduce",
            chunks_used=len(chunks),
        )


_default_service: SummaryService | None = None


def _get_default_service() -> SummaryService:
    global _default_service
    if _default_service is None:
        _default_service = SummaryService()
    return _default_service


def summarize(document_id: str) -> SummaryResult:
    return _get_default_service().summarize(document_id)
