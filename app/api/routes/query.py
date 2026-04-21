import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from app.models.schemas import QueryRequest, QueryResponse
from app.services.document_service import DocumentService
from app.services.embedding_service import EmbeddingService
from app.services.llm_service import LLMService
from app.core.dependencies import (
    get_document_service,
    get_embedding_service,
    get_llm_service,
    get_vector_store_service,
    verify_api_key,
)
from app.core.config import Settings, get_settings
from app.services.vector_store_service import VectorStoreService

router = APIRouter(prefix="/query", tags=["Query"])


@router.post("", response_model=QueryResponse)
async def query_documents(
    request: QueryRequest,
    _: str = Depends(verify_api_key),
    service: DocumentService = Depends(get_document_service),
):
    """Answer a question using indexed documents."""
    return await service.query(request.question, request.top_k)


@router.post("/stream")
async def query_stream(
    request: QueryRequest,
    _: str = Depends(verify_api_key),
    embedder: EmbeddingService = Depends(get_embedding_service),
    store: VectorStoreService = Depends(get_vector_store_service),
    llm: LLMService = Depends(get_llm_service),
    settings: Settings = Depends(get_settings),
):
    """Stream the LLM answer token by token (SSE)."""
    top_k = request.top_k or settings.top_k_results
    query_vec = await embedder.embed_query(request.question)
    hits = store.search(query_vec, top_k)
    context_chunks = [h["content"] for h in hits]

    async def event_generator():
        try:
            # First emit sources as a metadata event
            sources = [
                {"doc_id": h["doc_id"], "title": h["title"], "score": h["score"]} for h in hits
            ]
            yield f"data: {json.dumps({'type': 'sources', 'sources': sources})}\n\n"

            async for token in llm.generate_answer_stream(request.question, context_chunks):
                yield f"data: {json.dumps({'type': 'token', 'content': token})}\n\n"

            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'detail': str(e)})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream")
