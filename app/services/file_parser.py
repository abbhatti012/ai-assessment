import io
import logging
from fastapi import UploadFile, HTTPException

logger = logging.getLogger(__name__)

SUPPORTED_TYPES = {
    "text/plain": "txt",
    "text/markdown": "md",
    "application/pdf": "pdf",
}


async def extract_text_from_upload(file: UploadFile) -> str:
    """Extract plain text from uploaded TXT, MD, or PDF files."""
    content_type = file.content_type or ""
    raw = await file.read()

    if content_type in ("text/plain", "text/markdown") or file.filename.endswith((".txt", ".md")):
        return raw.decode("utf-8", errors="replace")

    if content_type == "application/pdf" or file.filename.endswith(".pdf"):
        return _extract_pdf(raw)

    raise HTTPException(
        status_code=415,
        detail=f"Unsupported file type '{content_type}'. Supported: txt, md, pdf",
    )


def _extract_pdf(raw: bytes) -> str:
    try:
        import pypdf

        reader = pypdf.PdfReader(io.BytesIO(raw))
        pages = [page.extract_text() or "" for page in reader.pages]
        return "\n".join(pages)
    except ImportError:
        raise HTTPException(
            status_code=500,
            detail="pypdf is not installed. Run: pip install pypdf",
        )
    except Exception as e:
        logger.error(f"PDF extraction failed: {e}")
        raise HTTPException(status_code=400, detail=f"Could not parse PDF: {e}")
