from fastapi import APIRouter, Depends, UploadFile, File, Form
from app.models.schemas import (
    DocumentIngestRequest,
    DocumentListResponse,
    DocumentResponse,
    DeleteResponse,
)
from app.services.document_service import DocumentService
from app.services.file_parser import extract_text_from_upload
from app.core.dependencies import get_document_service, verify_api_key
from app.models.schemas import DocumentInput

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("", response_model=list[DocumentResponse], status_code=201)
async def ingest_documents(
    request: DocumentIngestRequest,
    _: str = Depends(verify_api_key),
    service: DocumentService = Depends(get_document_service),
):
    """Ingest and index a list of documents."""
    return await service.ingest_documents(request.documents)


@router.post("/upload", response_model=DocumentResponse, status_code=201)
async def upload_file(
    file: UploadFile = File(...),
    title: str = Form(...),
    _: str = Depends(verify_api_key),
    service: DocumentService = Depends(get_document_service),
):
    """Upload a TXT, Markdown, or PDF file for indexing."""
    text = await extract_text_from_upload(file)
    results = await service.ingest_documents([DocumentInput(title=title, content=text)])
    return results[0]


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    _: str = Depends(verify_api_key),
    service: DocumentService = Depends(get_document_service),
):
    """List all indexed documents."""
    docs = service.list_documents()
    return DocumentListResponse(documents=docs, total=len(docs))


@router.delete("/{doc_id}", response_model=DeleteResponse)
async def delete_document(
    doc_id: str,
    _: str = Depends(verify_api_key),
    service: DocumentService = Depends(get_document_service),
):
    """Delete a document and all its vectors."""
    service.delete_document(doc_id)
    return DeleteResponse(doc_id=doc_id, message="Document deleted successfully")
