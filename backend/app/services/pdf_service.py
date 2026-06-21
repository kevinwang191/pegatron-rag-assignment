"""PDF text extraction using PyMuPDF (page by page)."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from pathlib import Path

import fitz

from app.services.text_cleaner import clean_text


class PdfServiceError(Exception):
    """Base error for PDF extraction failures."""


class PdfNotFoundError(PdfServiceError):
    """Raised when the PDF file path does not exist."""


class PdfInvalidError(PdfServiceError):
    """Raised when the file exists but cannot be opened as a PDF."""


@dataclass(frozen=True)
class PdfPage:
    page_number: int
    text: str


def extract_pdf_pages(pdf_path: str | Path) -> list[PdfPage]:
    """Extract cleaned text from each page of a PDF."""
    path = Path(pdf_path)

    if not path.exists():
        raise PdfNotFoundError(f"PDF file not found: {path}")

    if not path.is_file():
        raise PdfInvalidError(f"Path is not a file: {path}")

    try:
        with fitz.open(path) as doc:
            pages: list[PdfPage] = []
            for index, page in enumerate(doc):
                raw_text = page.get_text()
                pages.append(
                    PdfPage(
                        page_number=index + 1,
                        text=clean_text(raw_text),
                    )
                )
            return pages
    except fitz.FileDataError as exc:
        raise PdfInvalidError(f"Failed to open PDF: {path}") from exc
    except Exception as exc:
        if isinstance(exc, PdfServiceError):
            raise
        raise PdfInvalidError(f"Failed to read PDF: {path}") from exc


def _print_preview(pages: list[PdfPage]) -> None:
    print(f"Extracted {len(pages)} page(s)")
    for page in pages:
        preview = page.text[:200]
        if len(page.text) > 200:
            preview += "..."
        print(f"\n--- Page {page.page_number} ---")
        print(preview if preview else "(no text)")


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python -m app.services.pdf_service <path-to-pdf>")
        sys.exit(1)

    pdf_path = sys.argv[1]
    try:
        pages = extract_pdf_pages(pdf_path)
    except PdfServiceError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        sys.exit(1)

    _print_preview(pages)


if __name__ == "__main__":
    main()
