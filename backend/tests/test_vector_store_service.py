"""Unit tests for ChromaDB vector store service."""

import unittest

import chromadb

from app.services.vector_store_service import (
    CollectionNotFoundError,
    VectorStoreService,
    VectorStoreValidationError,
)


class TestVectorStoreService(unittest.TestCase):
    def setUp(self) -> None:
        self.store = VectorStoreService(client=chromadb.EphemeralClient())
        self.document_id = "lightrag-demo"
        self.chunks = [
            {
                "chunk_id": "chunk-0",
                "text": "LightRAG uses graph structures",
                "page_number": 1,
                "chunk_index": 0,
            },
            {
                "chunk_id": "chunk-1",
                "text": "GraphRAG is another retrieval approach",
                "page_number": 2,
                "chunk_index": 1,
            },
            {
                "chunk_id": "chunk-2",
                "text": "Ablation study on LightRAG performance",
                "page_number": 3,
                "chunk_index": 2,
            },
        ]
        self.embeddings = [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.7, 0.7, 0.0],
        ]

    def test_create_add_search_and_get_all(self) -> None:
        self.store.create_collection(self.document_id)
        added = self.store.add_chunks(self.document_id, self.chunks, self.embeddings)

        self.assertEqual(added, 3)
        all_chunks = self.store.get_all_chunks(self.document_id)
        self.assertEqual(len(all_chunks), 3)
        self.assertEqual(all_chunks[0]["chunk_id"], "chunk-0")
        self.assertEqual(all_chunks[1]["page_number"], 2)

        results = self.store.search(self.document_id, [0.95, 0.05, 0.0], top_k=2)
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["chunk_id"], "chunk-0")
        self.assertIn("distance", results[0])
        self.assertIsInstance(results[0]["distance"], float)

    def test_search_returns_metadata(self) -> None:
        self.store.create_collection(self.document_id)
        self.store.add_chunks(self.document_id, self.chunks, self.embeddings)

        results = self.store.search(self.document_id, [0.0, 1.0, 0.0], top_k=1)
        self.assertEqual(results[0]["chunk_id"], "chunk-1")
        self.assertEqual(results[0]["page_number"], 2)
        self.assertEqual(results[0]["chunk_index"], 1)
        self.assertIn("GraphRAG", results[0]["text"])

    def test_collection_not_found_on_search(self) -> None:
        with self.assertRaises(CollectionNotFoundError):
            self.store.search("missing-doc", [1.0, 0.0, 0.0], top_k=1)

    def test_collection_not_found_on_add(self) -> None:
        with self.assertRaises(CollectionNotFoundError):
            self.store.add_chunks("missing-doc", self.chunks[:1], self.embeddings[:1])

    def test_delete_collection(self) -> None:
        self.store.create_collection(self.document_id)
        self.store.add_chunks(self.document_id, self.chunks[:1], self.embeddings[:1])
        self.store.delete_collection(self.document_id)

        with self.assertRaises(CollectionNotFoundError):
            self.store.get_all_chunks(self.document_id)

    def test_validation_errors(self) -> None:
        self.store.create_collection(self.document_id)
        with self.assertRaises(VectorStoreValidationError):
            self.store.add_chunks(self.document_id, [], self.embeddings)

        with self.assertRaises(VectorStoreValidationError):
            self.store.add_chunks(self.document_id, self.chunks[:2], self.embeddings[:1])

        with self.assertRaises(VectorStoreValidationError):
            self.store.add_chunks(
                self.document_id,
                [{"chunk_id": "x", "text": "y"}],
                self.embeddings[:1],
            )


if __name__ == "__main__":
    unittest.main()
