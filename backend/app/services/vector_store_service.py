"""ChromaDB vector store for document chunk embeddings."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import chromadb
from chromadb.api.models.Collection import Collection

from app.config import resolve_backend_path, settings

REQUIRED_CHUNK_KEYS = {"chunk_id", "text", "page_number", "chunk_index"}


class VectorStoreError(Exception):
    """Base error for vector store failures."""


class CollectionNotFoundError(VectorStoreError):
    """Raised when a document collection does not exist."""


class VectorStoreValidationError(VectorStoreError):
    """Raised when vector store input data is invalid."""


def _collection_name(document_id: str) -> str:
    safe = re.sub(r"[^a-zA-Z0-9._-]", "_", document_id.strip())
    if not safe:
        raise VectorStoreValidationError("document_id must not be empty")
    if not safe[0].isalnum():
        safe = f"doc_{safe}"
    return safe[:63]


def _resolve_persist_dir(persist_dir: str | Path | None) -> Path:
    if persist_dir is None:
        return resolve_backend_path(settings.chroma_persist_dir)
    return resolve_backend_path(persist_dir)


def _format_chunk(
    chunk_id: str,
    text: str,
    page_number: int,
    chunk_index: int,
    distance: float | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "chunk_id": chunk_id,
        "text": text,
        "page_number": page_number,
        "chunk_index": chunk_index,
    }
    if distance is not None:
        result["distance"] = distance
    return result


class VectorStoreService:
    """Persist and query chunk embeddings in local ChromaDB storage."""

    def __init__(
        self,
        persist_dir: str | Path | None = None,
        client: chromadb.ClientAPI | None = None,
    ) -> None:
        if client is not None:
            self._client = client
            self._persist_dir = None
        else:
            self._persist_dir = _resolve_persist_dir(persist_dir)
            self._persist_dir.mkdir(parents=True, exist_ok=True)
            self._client = chromadb.PersistentClient(path=str(self._persist_dir))

    def _get_collection(self, document_id: str) -> Collection:
        name = _collection_name(document_id)
        try:
            return self._client.get_collection(name=name)
        except (ValueError, chromadb.errors.NotFoundError) as exc:
            raise CollectionNotFoundError(
                f"Collection for document_id '{document_id}' does not exist"
            ) from exc

    def create_collection(self, document_id: str) -> str:
        """Create or load a Chroma collection for a document."""
        name = _collection_name(document_id)
        collection = self._client.get_or_create_collection(name=name)
        return collection.name

    def add_chunks(
        self,
        document_id: str,
        chunks: list[dict[str, Any]],
        embeddings: list[list[float]],
    ) -> int:
        """Add chunk embeddings and metadata to a document collection."""
        if not chunks:
            raise VectorStoreValidationError("chunks must not be empty")
        if len(chunks) != len(embeddings):
            raise VectorStoreValidationError(
                "chunks and embeddings must have the same length"
            )

        collection = self._get_collection(document_id)

        ids: list[str] = []
        documents: list[str] = []
        metadatas: list[dict[str, int]] = []

        for chunk in chunks:
            missing = REQUIRED_CHUNK_KEYS - chunk.keys()
            if missing:
                raise VectorStoreValidationError(
                    f"chunk missing required fields: {sorted(missing)}"
                )
            ids.append(str(chunk["chunk_id"]))
            documents.append(str(chunk["text"]))
            metadatas.append(
                {
                    "page_number": int(chunk["page_number"]),
                    "chunk_index": int(chunk["chunk_index"]),
                }
            )

        collection.add(
            ids=ids,
            embeddings=embeddings,
            documents=documents,
            metadatas=metadatas,
        )
        return len(ids)

    def search(
        self,
        document_id: str,
        query_embedding: list[float],
        top_k: int = 5,
    ) -> list[dict[str, Any]]:
        """Search a document collection for the nearest chunks."""
        if top_k <= 0:
            raise VectorStoreValidationError("top_k must be positive")

        collection = self._get_collection(document_id)
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=top_k,
            include=["documents", "metadatas", "distances"],
        )

        ids = results.get("ids", [[]])[0]
        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

        return [
            _format_chunk(
                chunk_id=chunk_id,
                text=document or "",
                page_number=int((metadata or {}).get("page_number", 0)),
                chunk_index=int((metadata or {}).get("chunk_index", 0)),
                distance=float(distance) if distance is not None else None,
            )
            for chunk_id, document, metadata, distance in zip(
                ids, documents, metadatas, distances, strict=True
            )
        ]

    def get_all_chunks(self, document_id: str) -> list[dict[str, Any]]:
        """Return all stored chunks for a document."""
        collection = self._get_collection(document_id)
        results = collection.get(include=["documents", "metadatas"])

        ids = results.get("ids", [])
        documents = results.get("documents", [])
        metadatas = results.get("metadatas", [])

        chunks = [
            _format_chunk(
                chunk_id=chunk_id,
                text=document or "",
                page_number=int((metadata or {}).get("page_number", 0)),
                chunk_index=int((metadata or {}).get("chunk_index", 0)),
            )
            for chunk_id, document, metadata in zip(ids, documents, metadatas, strict=True)
        ]
        return sorted(chunks, key=lambda item: item["chunk_index"])

    def delete_collection(self, document_id: str) -> None:
        """Delete a document collection from ChromaDB."""
        name = _collection_name(document_id)
        try:
            self._client.delete_collection(name=name)
        except (ValueError, chromadb.errors.NotFoundError) as exc:
            raise CollectionNotFoundError(
                f"Collection for document_id '{document_id}' does not exist"
            ) from exc


_default_service: VectorStoreService | None = None


def _get_default_service() -> VectorStoreService:
    global _default_service
    if _default_service is None:
        _default_service = VectorStoreService()
    return _default_service


def create_collection(document_id: str) -> str:
    return _get_default_service().create_collection(document_id)


def add_chunks(
    document_id: str,
    chunks: list[dict[str, Any]],
    embeddings: list[list[float]],
) -> int:
    return _get_default_service().add_chunks(document_id, chunks, embeddings)


def search(
    document_id: str,
    query_embedding: list[float],
    top_k: int = 5,
) -> list[dict[str, Any]]:
    return _get_default_service().search(document_id, query_embedding, top_k)


def get_all_chunks(document_id: str) -> list[dict[str, Any]]:
    return _get_default_service().get_all_chunks(document_id)


def delete_collection(document_id: str) -> None:
    _get_default_service().delete_collection(document_id)
