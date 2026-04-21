import logging
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import documents, query
from app.core.exceptions import (
    DocumentNotFoundError,
    IndexingError,
    EmbeddingError,
    LLMError,
    document_not_found_handler,
    indexing_error_handler,
    embedding_error_handler,
    llm_error_handler,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(
    title="Document QA API",
    description="RAG-based document question answering using FAISS + OpenAI",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Exception handlers
app.add_exception_handler(DocumentNotFoundError, document_not_found_handler)
app.add_exception_handler(IndexingError, indexing_error_handler)
app.add_exception_handler(EmbeddingError, embedding_error_handler)
app.add_exception_handler(LLMError, llm_error_handler)

# Routers
app.include_router(documents.router)
app.include_router(query.router)

# Serve static frontend
app.mount("/", StaticFiles(directory="static", html=True), name="static")
