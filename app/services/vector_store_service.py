import os
import json
import logging
import numpy as np
import faiss
from typing import List, Dict, Any, Optional
from datetime import datetime, timezone
from app.core.config import Settings
from app.core.exceptions import IndexingError

logger = logging.getLogger(__name__)

METADATA_FILE = "faiss_metadata.json"


class VectorStoreService:
    """FAISS-backed vector store with metadata persistence."""

    def __init__(self, settings: Settings):
        self._index_path = settings.faiss_index_path
        self._dim: Optional[int] = None
        self._index: Optional[faiss.Index] = None
        # metadata[i] = {doc_id, title, content, created_at}
        self._metadata: List[Dict[str, Any]] = []
        # doc registry: doc_id -> {title, chunk_count, created_at}
        self._documents: Dict[str, Dict[str, Any]] = {}
        self._load()

    # ------------------------------------------------------------------ #
    # Public API
    # ------------------------------------------------------------------ #

    def add_chunks(
        self,
        doc_id: str,
        title: str,
        chunks: List[str],
        embeddings: List[List[float]],
    ) -> None:
        """Add embedded chunks for a document."""
        try:
            vectors = np.array(embeddings, dtype=np.float32)
            if self._index is None:
                self._dim = vectors.shape[1]
                self._index = faiss.IndexFlatIP(self._dim)  # inner-product (cosine after norm)
            faiss.normalize_L2(vectors)
            self._index.add(vectors)

            created_at = datetime.now(timezone.utc).isoformat()
            for chunk in chunks:
                self._metadata.append(
                    {"doc_id": doc_id, "title": title, "content": chunk, "created_at": created_at}
                )

            self._documents[doc_id] = {
                "title": title,
                "chunk_count": len(chunks),
                "created_at": created_at,
            }
            self._save()
        except Exception as e:
            logger.error(f"Failed to add chunks: {e}")
            raise IndexingError(str(e)) from e

    def search(self, query_vector: List[float], top_k: int) -> List[Dict[str, Any]]:
        """Return top-k most similar chunks with scores."""
        if self._index is None or self._index.ntotal == 0:
            return []
        vec = np.array([query_vector], dtype=np.float32)
        faiss.normalize_L2(vec)
        k = min(top_k, self._index.ntotal)
        scores, indices = self._index.search(vec, k)
        results = []
        for score, idx in zip(scores[0], indices[0]):
            if idx == -1:
                continue
            meta = self._metadata[idx].copy()
            meta["score"] = float(score)
            results.append(meta)
        return results

    def delete_document(self, doc_id: str) -> bool:
        """Remove all chunks belonging to doc_id and rebuild the index."""
        if doc_id not in self._documents:
            return False

        keep_indices = [i for i, m in enumerate(self._metadata) if m["doc_id"] != doc_id]
        if self._index is None or self._index.ntotal == 0:
            self._metadata = []
            del self._documents[doc_id]
            self._save()
            return True

        # Reconstruct index from kept vectors
        all_vectors = self._index.reconstruct_n(0, self._index.ntotal)
        kept_vectors = all_vectors[keep_indices] if keep_indices else np.empty((0, self._dim), dtype=np.float32)

        self._metadata = [self._metadata[i] for i in keep_indices]
        del self._documents[doc_id]

        self._index = faiss.IndexFlatIP(self._dim)
        if len(kept_vectors) > 0:
            self._index.add(kept_vectors)

        self._save()
        return True

    def list_documents(self) -> List[Dict[str, Any]]:
        return [
            {"doc_id": doc_id, **info}
            for doc_id, info in self._documents.items()
        ]

    def document_exists(self, doc_id: str) -> bool:
        return doc_id in self._documents

    # ------------------------------------------------------------------ #
    # Persistence
    # ------------------------------------------------------------------ #

    def _save(self) -> None:
        os.makedirs(self._index_path, exist_ok=True)
        if self._index is not None:
            faiss.write_index(self._index, os.path.join(self._index_path, "index.faiss"))
        with open(os.path.join(self._index_path, METADATA_FILE), "w") as f:
            json.dump({"metadata": self._metadata, "documents": self._documents}, f)

    def _load(self) -> None:
        index_file = os.path.join(self._index_path, "index.faiss")
        meta_file = os.path.join(self._index_path, METADATA_FILE)
        if os.path.exists(index_file) and os.path.exists(meta_file):
            try:
                self._index = faiss.read_index(index_file)
                self._dim = self._index.d
                with open(meta_file) as f:
                    data = json.load(f)
                self._metadata = data.get("metadata", [])
                self._documents = data.get("documents", {})
                logger.info(f"Loaded FAISS index with {self._index.ntotal} vectors")
            except Exception as e:
                logger.warning(f"Could not load existing index: {e}. Starting fresh.")
