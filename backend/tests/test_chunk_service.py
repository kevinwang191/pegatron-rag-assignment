"""Unit tests for text chunking."""

import unittest

from app.services.chunk_service import (
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    TextChunk,
    chunk_pages,
)
from app.services.pdf_service import PdfPage


def _make_page(page_number: int, text: str) -> PdfPage:
    return PdfPage(page_number=page_number, text=text)


class TestChunkService(unittest.TestCase):
    def test_chunk_creation(self) -> None:
        pages = [_make_page(1, "word " * 50)]
        chunks = chunk_pages(
            pages,
            chunk_size=20,
            chunk_overlap=5,
            doc_id="testdoc",
        )

        self.assertGreater(len(chunks), 0)
        self.assertIsInstance(chunks[0], TextChunk)
        self.assertTrue(chunks[0].chunk_id.startswith("testdoc-chunk-"))
        self.assertEqual(chunks[0].chunk_index, 0)
        self.assertTrue(chunks[0].text.strip())

    def test_overlap_behavior(self) -> None:
        text = " ".join(f"token{i}" for i in range(40))
        pages = [_make_page(1, text)]
        chunks = chunk_pages(pages, chunk_size=10, chunk_overlap=3, doc_id="doc")

        self.assertGreaterEqual(len(chunks), 2)
        first_tokens = chunks[0].text.split()
        second_tokens = chunks[1].text.split()
        overlap = set(first_tokens) & set(second_tokens)
        self.assertTrue(overlap)

    def test_page_number_preservation(self) -> None:
        pages = [
            _make_page(1, "alpha " * 30),
            _make_page(2, "beta " * 30),
            _make_page(3, ""),
        ]
        chunks = chunk_pages(pages, chunk_size=15, chunk_overlap=3, doc_id="doc")

        page_numbers = {chunk.page_number for chunk in chunks}
        self.assertIn(1, page_numbers)
        self.assertIn(2, page_numbers)
        self.assertNotIn(3, page_numbers)
        self.assertTrue(all(chunk.page_number in (1, 2) for chunk in chunks))

    def test_no_empty_chunks(self) -> None:
        pages = [_make_page(1, "content " * 10), _make_page(2, "   ")]
        chunks = chunk_pages(pages, chunk_size=5, chunk_overlap=1, doc_id="doc")

        self.assertGreater(len(chunks), 0)
        self.assertTrue(all(chunk.text.strip() for chunk in chunks))

    def test_default_settings(self) -> None:
        self.assertEqual(DEFAULT_CHUNK_SIZE, 1000)
        self.assertEqual(DEFAULT_CHUNK_OVERLAP, 150)

    def test_invalid_overlap_raises(self) -> None:
        pages = [_make_page(1, "some text")]
        with self.assertRaises(ValueError):
            chunk_pages(pages, chunk_size=10, chunk_overlap=10)


if __name__ == "__main__":
    unittest.main()
