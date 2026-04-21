from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class DocumentInput(BaseModel):
    title: str = Field(..., min_length=1, description="Document title")
    content: str = Field(..., min_length=1, description="Document content")


class DocumentIngestRequest(BaseModel):
    documents: List[DocumentInput] = Field(..., min_length=1)


class DocumentResponse(BaseModel):
    doc_id: str
    title: str
    chunk_count: int
    created_at: datetime


class DocumentListItem(BaseModel):
    doc_id: str
    title: str
    chunk_count: int
    created_at: datetime


class DocumentListResponse(BaseModel):
    documents: List[DocumentListItem]
    total: int


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=1, description="Question to answer")
    top_k: Optional[int] = Field(None, ge=1, le=20, description="Number of chunks to retrieve")


class SourceChunk(BaseModel):
    doc_id: str
    title: str
    content: str
    score: float


class QueryResponse(BaseModel):
    answer: str
    sources: List[SourceChunk]
    question: str


class DeleteResponse(BaseModel):
    doc_id: str
    message: str
