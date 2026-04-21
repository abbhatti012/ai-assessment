import logging
import asyncio
from typing import List
from functools import lru_cache
from app.core.config import Settings
from app.core.exceptions import EmbeddingError

logger = logging.getLogger(__name__)


@lru_cache(maxsize=1)
def _load_model(model_name: str):
    """Load sentence-transformers model once and cache it."""
    try:
        from sentence_transformers import SentenceTransformer
        logger.info(f"Loading embedding model '{model_name}' (first run downloads ~90MB)...")
        return SentenceTransformer(model_name)
    except ImportError:
        raise EmbeddingError("sentence-transformers is not installed. Run: pip install sentence-transformers")


class EmbeddingService:
    """Local embeddings via sentence-transformers — no API key required."""

    def __init__(self, settings: Settings):
        self._model_name = settings.embedding_model

    def _model(self):
        return _load_model(self._model_name)

    async def embed_texts(self, texts: List[str]) -> List[List[float]]:
        try:
            cleaned = [t.replace("\n", " ").strip() for t in texts]
            # Run CPU-bound encoding in a thread pool to avoid blocking the event loop
            loop = asyncio.get_event_loop()
            vectors = await loop.run_in_executor(
                None, lambda: self._model().encode(cleaned, normalize_embeddings=True).tolist()
            )
            return vectors
        except EmbeddingError:
            raise
        except Exception as e:
            logger.error(f"Embedding failed: {e}")
            raise EmbeddingError(str(e)) from e

    async def embed_query(self, text: str) -> List[float]:
        vectors = await self.embed_texts([text])
        return vectors[0]
