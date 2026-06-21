"""Unit tests for document upload route."""

import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

import fitz
from fastapi.testclient import TestClient

from app.main import app


def _create_pdf_bytes(pages: list[str]) -> bytes:
    buffer = io.BytesIO()
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        if text:
            page.insert_text((72, 72), text)
    doc.save(buffer)
    doc.close()
    buffer.seek(0)
    return buffer.read()


class TestUploadRoute(unittest.TestCase):
    def setUp(self) -> None:
        self.client = TestClient(app)
        self._tmp = tempfile.TemporaryDirectory()
        self.upload_dir = Path(self._tmp.name) / "uploads"
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.upload_dir_patch = patch(
            "app.routes.document_routes.UPLOAD_DIR",
            self.upload_dir,
        )
        self.upload_dir_patch.start()

    def tearDown(self) -> None:
        self.upload_dir_patch.stop()
        self._tmp.cleanup()

    def test_missing_file_returns_400(self) -> None:
        response = self.client.post("/upload")
        self.assertEqual(response.status_code, 400)
        self.assertIn("Missing PDF file", response.json()["detail"])

    def test_invalid_file_type_returns_400(self) -> None:
        response = self.client.post(
            "/upload",
            files={"file": ("notes.txt", b"plain text", "text/plain")},
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("PDF", response.json()["detail"])

    @patch("app.routes.document_routes.VectorStoreService")
    @patch("app.routes.document_routes.EmbeddingService")
    def test_upload_success(
        self,
        mock_embedding_cls: MagicMock,
        mock_vector_cls: MagicMock,
    ) -> None:
        pdf_bytes = _create_pdf_bytes(["LightRAG graph retrieval"])
        mock_embedding_cls.return_value.embed_texts.return_value = [[0.1, 0.2, 0.3]]
        mock_vector = mock_vector_cls.return_value
        mock_vector.create_collection.return_value = "doc"
        mock_vector.add_chunks.return_value = 1

        response = self.client.post(
            "/upload",
            files={"file": ("lightrag.pdf", pdf_bytes, "application/pdf")},
            data={"chunk_size": "50", "chunk_overlap": "10"},
        )

        self.assertEqual(response.status_code, 200)
        body = response.json()
        self.assertEqual(body["filename"], "lightrag.pdf")
        self.assertEqual(body["pages_extracted"], 1)
        self.assertGreaterEqual(body["chunks_created"], 1)
        self.assertEqual(body["status"], "indexed")
        self.assertTrue(body["document_id"])


if __name__ == "__main__":
    unittest.main()
