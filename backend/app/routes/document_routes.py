"""Document upload and indexing routes."""

from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.config import resolve_backend_path, settings
from app.models.schemas import UploadResponse
from app.services.chunk_service import chunk_pages
from app.services.embedding_service import (
    EmbeddingService,
    EmbeddingServiceError,
)
from app.services.pdf_service import (
    PdfInvalidError,
    PdfNotFoundError,
    PdfServiceError,
    extract_pdf_pages,
)
from app.services.vector_store_service import (
    VectorStoreError,
    VectorStoreService,
)

router = APIRouter(tags=["documents"])

UPLOAD_DIR = resolve_backend_path("storage/uploads")
PDF_CONTENT_TYPES = {
    "application/pdf",
    "application/x-pdf",
    "application/acrobat",
    "applications/vnd.pdf",
    "text/pdf",
    "application/vnd.adobe.pdf",
}


def _ensure_upload_dir() -> Path:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    return UPLOAD_DIR


def _is_pdf(filename: str | None, content_type: str | None, content: bytes) -> bool:
    if content[:4] != b"%PDF":
        return False
    if filename and filename.lower().endswith(".pdf"):
        return True
    if content_type and content_type.lower() in PDF_CONTENT_TYPES:
        return True
    return filename is not None and filename.lower().endswith(".pdf")


def _save_upload(document_id: str, filename: str, content: bytes) -> Path:
    upload_dir = _ensure_upload_dir()
    safe_name = Path(filename).name
    save_path = upload_dir / f"{document_id}_{safe_name}"
    save_path.write_bytes(content)
    return save_path


def _has_extractable_text(pages: list) -> bool:
    return any(page.text.strip() for page in pages)


@router.post("/upload", response_model=UploadResponse)
async def upload_document(
    file: UploadFile | None = File(None),
    chunk_size: int | None = Form(None),
    chunk_overlap: int | None = Form(None),
) -> UploadResponse:
    """Upload a PDF, index its chunks, and return document metadata."""
    if file is None or not file.filename:
        raise HTTPException(status_code=400, detail="Missing PDF file")

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail="Uploaded file is empty")

    if not _is_pdf(file.filename, file.content_type, content):
        raise HTTPException(status_code=400, detail="File must be a PDF")

    document_id = uuid.uuid4().hex
    save_path = _save_upload(document_id, file.filename, content)

    effective_chunk_size = chunk_size if chunk_size is not None else settings.chunk_size
    effective_chunk_overlap = (
        chunk_overlap if chunk_overlap is not None else settings.chunk_overlap
    )

    try:
        pages = extract_pdf_pages(save_path)
    except PdfNotFoundError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except PdfInvalidError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except PdfServiceError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not _has_extractable_text(pages):
        raise HTTPException(
            status_code=400,
            detail="No extractable text found in PDF",
        )

    try:
        chunks = chunk_pages(
            pages,
            chunk_size=effective_chunk_size,
            chunk_overlap=effective_chunk_overlap,
            doc_id=document_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    if not chunks:
        raise HTTPException(
            status_code=400,
            detail="No chunks could be created from extracted PDF text",
        )

    embedding_service = EmbeddingService()
    try:
        embeddings = embedding_service.embed_texts([chunk.text for chunk in chunks])
    except EmbeddingServiceError as exc:
        raise HTTPException(
            status_code=502,
            detail=f"Embedding failed: {exc}",
        ) from exc

    chunk_payloads = [
        {
            "chunk_id": chunk.chunk_id,
            "text": chunk.text,
            "page_number": chunk.page_number,
            "chunk_index": chunk.chunk_index,
        }
        for chunk in chunks
    ]

    vector_store = VectorStoreService()
    try:
        vector_store.create_collection(document_id)
        vector_store.add_chunks(document_id, chunk_payloads, embeddings)
    except VectorStoreError as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Vector store failed: {exc}",
        ) from exc

    return UploadResponse(
        document_id=document_id,
        filename=Path(file.filename).name,
        pages_extracted=len(pages),
        chunks_created=len(chunks),
        status="indexed",
    )
