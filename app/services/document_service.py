import uuid
import logging
from typing import List
from datetime import datetime, timezone

from app.core.config import Settings
from app.core.exceptions import DocumentNotFoundError
from app.models.schemas import (
    DocumentInput,
    DocumentResponse,
    DocumentListItem,
    QueryResponse,
    SourceChunk,
)
from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService
from app.services.llm_service import LLMService
from app.services.chunker import TextChunker

logger = logging.getLogger(__name__)


class DocumentService:
    """Orchestrates ingestion, retrieval, and QA."""

    def __init__(
        self,
        embedding_service: EmbeddingService,
        vector_store_service: VectorStoreService,
        llm_service: LLMService,
        settings: Settings,
    ):
        self._embedder = embedding_service
        self._store = vector_store_service
        self._llm = llm_service
        self._chunker = TextChunker(settings.chunk_size, settings.chunk_overlap)
        self._top_k = settings.top_k_results

    async def ingest_documents(self, documents: List[DocumentInput]) -> List[DocumentResponse]:
        results = []
        for doc in documents:
            doc_id = str(uuid.uuid4())
            chunks = self._chunker.split(doc.content)
            if not chunks:
                logger.warning(f"Document '{doc.title}' produced no chunks, skipping.")
                continue
            embeddings = await self._embedder.embed_texts(chunks)
            self._store.add_chunks(doc_id, doc.title, chunks, embeddings)
            results.append(
                DocumentResponse(
                    doc_id=doc_id,
                    title=doc.title,
                    chunk_count=len(chunks),
                    created_at=datetime.now(timezone.utc),
                )
            )
            logger.info(f"Indexed doc '{doc.title}' ({len(chunks)} chunks) as {doc_id}")
        return results

    async def query(self, question: str, top_k: int | None = None) -> QueryResponse:
        k = top_k or self._top_k
        query_vec = await self._embedder.embed_query(question)
        hits = self._store.search(query_vec, k)

        context_chunks = [h["content"] for h in hits]
        answer = await self._llm.generate_answer(question, context_chunks)

        sources = [
            SourceChunk(
                doc_id=h["doc_id"],
                title=h["title"],
                content=h["content"],
                score=h["score"],
            )
            for h in hits
        ]
        return QueryResponse(answer=answer, sources=sources, question=question)

    def list_documents(self) -> List[DocumentListItem]:
        docs = self._store.list_documents()
        return [
            DocumentListItem(
                doc_id=d["doc_id"],
                title=d["title"],
                chunk_count=d["chunk_count"],
                created_at=datetime.fromisoformat(d["created_at"]),
            )
            for d in docs
        ]

    def delete_document(self, doc_id: str) -> None:
        if not self._store.delete_document(doc_id):
            raise DocumentNotFoundError(doc_id)
        logger.info(f"Deleted document {doc_id}")
