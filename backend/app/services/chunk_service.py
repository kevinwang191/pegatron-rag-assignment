"""Overlapping text chunk splitting from extracted PDF pages."""

from __future__ import annotations

import sys
import uuid
from dataclasses import dataclass

from app.services.pdf_service import PdfPage

DEFAULT_CHUNK_SIZE = 1000
DEFAULT_CHUNK_OVERLAP = 150

try:
    import tiktoken

    _ENCODER = tiktoken.get_encoding("cl100k_base")
    _USE_TIKTOKEN = True
except ImportError:
    _ENCODER = None
    _USE_TIKTOKEN = False


@dataclass(frozen=True)
class TextChunk:
    chunk_id: str
    text: str
    page_number: int
    chunk_index: int


def _encode_units(text: str) -> list[int] | list[str]:
    if _USE_TIKTOKEN and _ENCODER is not None:
        return _ENCODER.encode(text)
    return text.split()


def _decode_units(units: list[int] | list[str]) -> str:
    if _USE_TIKTOKEN and _ENCODER is not None:
        return _ENCODER.decode(units)  # type: ignore[arg-type]
    return " ".join(units)  # type: ignore[arg-type]


def _split_page_text(
    text: str,
    chunk_size: int,
    chunk_overlap: int,
) -> list[str]:
    units = _encode_units(text)
    if not units:
        return []

    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    step = chunk_size - chunk_overlap
    chunks: list[str] = []
    start = 0

    while start < len(units):
        end = min(start + chunk_size, len(units))
        chunk_text = _decode_units(units[start:end]).strip()
        if chunk_text:
            chunks.append(chunk_text)
        if end >= len(units):
            break
        start += step

    return chunks


def chunk_pages(
    pages: list[PdfPage],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
    doc_id: str | None = None,
) -> list[TextChunk]:
    """Split extracted PDF pages into overlapping token-based chunks."""
    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")
    if chunk_overlap < 0:
        raise ValueError("chunk_overlap must be non-negative")
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be smaller than chunk_size")

    prefix = doc_id or uuid.uuid4().hex[:8]
    result: list[TextChunk] = []
    chunk_index = 0

    for page in pages:
        if not page.text.strip():
            continue

        for chunk_text in _split_page_text(page.text, chunk_size, chunk_overlap):
            result.append(
                TextChunk(
                    chunk_id=f"{prefix}-chunk-{chunk_index}",
                    text=chunk_text,
                    page_number=page.page_number,
                    chunk_index=chunk_index,
                )
            )
            chunk_index += 1

    return result


def _print_chunks(chunks: list[TextChunk]) -> None:
    print(f"Created {len(chunks)} chunk(s)")
    for chunk in chunks:
        preview = chunk.text[:120]
        if len(chunk.text) > 120:
            preview += "..."
        print(
            f"\n[{chunk.chunk_id}] page={chunk.page_number} "
            f"index={chunk.chunk_index}"
        )
        print(preview)


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python -m app.services.chunk_service <path-to-pdf>")
        sys.exit(1)

    from app.services.pdf_service import PdfServiceError, extract_pdf_pages

    pdf_path = sys.argv[1]
    try:
        pages = extract_pdf_pages(pdf_path)
        chunks = chunk_pages(pages)
    except (PdfServiceError, ValueError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    _print_chunks(chunks)


if __name__ == "__main__":
    main()
