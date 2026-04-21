from fastapi import Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader
from app.core.config import Settings, get_settings
from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService
from app.services.llm_service import LLMService
from app.services.document_service import DocumentService
from typing import Optional

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)

# Module-level singletons — instantiated once on first request
_embedding_service: Optional[EmbeddingService] = None
_vector_store_service: Optional[VectorStoreService] = None
_llm_service: Optional[LLMService] = None


def verify_api_key(
    api_key: str = Security(api_key_header),
    settings: Settings = Depends(get_settings),
) -> str:
    if api_key != settings.api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
        )
    return api_key


def get_embedding_service(settings: Settings = Depends(get_settings)) -> EmbeddingService:
    global _embedding_service
    if _embedding_service is None:
        _embedding_service = EmbeddingService(settings)
    return _embedding_service


def get_vector_store_service(settings: Settings = Depends(get_settings)) -> VectorStoreService:
    global _vector_store_service
    if _vector_store_service is None:
        _vector_store_service = VectorStoreService(settings)
    return _vector_store_service


def get_llm_service(settings: Settings = Depends(get_settings)) -> LLMService:
    global _llm_service
    if _llm_service is None:
        _llm_service = LLMService(settings)
    return _llm_service


def get_document_service(
    embedding_service: EmbeddingService = Depends(get_embedding_service),
    vector_store_service: VectorStoreService = Depends(get_vector_store_service),
    llm_service: LLMService = Depends(get_llm_service),
    settings: Settings = Depends(get_settings),
) -> DocumentService:
    return DocumentService(embedding_service, vector_store_service, llm_service, settings)
