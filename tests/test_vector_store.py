import pytest
import tempfile
import os
from unittest.mock import MagicMock
from app.services.vector_store_service import VectorStoreService
from app.core.config import Settings


def make_settings(tmp_path):
    s = MagicMock(spec=Settings)
    s.faiss_index_path = str(tmp_path)
    return s


def test_add_and_search(tmp_path):
    store = VectorStoreService(make_settings(tmp_path))
    embeddings = [[0.1, 0.2, 0.3], [0.9, 0.8, 0.7]]
    store.add_chunks("doc1", "Test Doc", ["chunk one", "chunk two"], embeddings)
    results = store.search([0.1, 0.2, 0.3], top_k=2)
    assert len(results) == 2
    assert results[0]["doc_id"] == "doc1"


def test_delete_document(tmp_path):
    store = VectorStoreService(make_settings(tmp_path))
    store.add_chunks("doc1", "Doc 1", ["hello world"], [[0.1, 0.2, 0.3]])
    store.add_chunks("doc2", "Doc 2", ["foo bar"], [[0.4, 0.5, 0.6]])
    assert store.delete_document("doc1") is True
    assert not store.document_exists("doc1")
    assert store.document_exists("doc2")


def test_delete_nonexistent(tmp_path):
    store = VectorStoreService(make_settings(tmp_path))
    assert store.delete_document("ghost") is False


def test_list_documents(tmp_path):
    store = VectorStoreService(make_settings(tmp_path))
    store.add_chunks("doc1", "Alpha", ["text"], [[0.1, 0.2, 0.3]])
    docs = store.list_documents()
    assert len(docs) == 1
    assert docs[0]["title"] == "Alpha"
