from fastapi import Request
from fastapi.responses import JSONResponse
import logging

logger = logging.getLogger(__name__)


class DocumentNotFoundError(Exception):
    def __init__(self, doc_id: str):
        self.doc_id = doc_id
        super().__init__(f"Document '{doc_id}' not found")


class IndexingError(Exception):
    pass


class EmbeddingError(Exception):
    pass


class LLMError(Exception):
    pass


async def document_not_found_handler(request: Request, exc: DocumentNotFoundError):
    return JSONResponse(status_code=404, content={"detail": str(exc)})


async def indexing_error_handler(request: Request, exc: IndexingError):
    logger.error(f"Indexing error: {exc}")
    return JSONResponse(status_code=500, content={"detail": f"Indexing failed: {str(exc)}"})


async def embedding_error_handler(request: Request, exc: EmbeddingError):
    logger.error(f"Embedding error: {exc}")
    return JSONResponse(status_code=500, content={"detail": f"Embedding failed: {str(exc)}"})


async def llm_error_handler(request: Request, exc: LLMError):
    logger.error(f"LLM error: {exc}")
    return JSONResponse(status_code=500, content={"detail": f"LLM call failed: {str(exc)}"})
