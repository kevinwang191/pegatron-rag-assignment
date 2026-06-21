"""Unit tests for PDF text extraction."""

import tempfile
import unittest
from pathlib import Path

import fitz

from app.services.pdf_service import (
    PdfInvalidError,
    PdfNotFoundError,
    extract_pdf_pages,
)
from app.services.text_cleaner import clean_text


def _create_pdf(path: Path, pages: list[str]) -> None:
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    doc.save(path)
    doc.close()


class TestTextCleaner(unittest.TestCase):
    def test_clean_text_collapses_whitespace(self) -> None:
        raw = "Hello    world\n\n\n\nPage 2"
        self.assertEqual(clean_text(raw), "Hello world\n\nPage 2")

    def test_clean_text_empty_input(self) -> None:
        self.assertEqual(clean_text(""), "")
        self.assertEqual(clean_text("   \n\n  "), "")


class TestPdfService(unittest.TestCase):
    def test_extract_multipage_pdf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            pdf_path = Path(tmp_dir) / "sample.pdf"
            _create_pdf(pdf_path, ["Page one text", "Page two text"])

            pages = extract_pdf_pages(pdf_path)

            self.assertEqual(len(pages), 2)
            self.assertEqual(pages[0].page_number, 1)
            self.assertEqual(pages[1].page_number, 2)
            self.assertIn("Page one text", pages[0].text)
            self.assertIn("Page two text", pages[1].text)

    def test_extract_empty_page_text(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            pdf_path = Path(tmp_dir) / "blank.pdf"
            _create_pdf(pdf_path, [""])

            pages = extract_pdf_pages(pdf_path)

            self.assertEqual(len(pages), 1)
            self.assertEqual(pages[0].page_number, 1)
            self.assertEqual(pages[0].text, "")

    def test_file_not_found(self) -> None:
        with self.assertRaises(PdfNotFoundError):
            extract_pdf_pages("/nonexistent/path/missing.pdf")

    def test_invalid_pdf(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            pdf_path = Path(tmp_dir) / "invalid.pdf"
            pdf_path.write_bytes(b"this is not a pdf file")

            with self.assertRaises(PdfInvalidError):
                extract_pdf_pages(pdf_path)


if __name__ == "__main__":
    unittest.main()
