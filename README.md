# Document QA API

A production-ready RAG (Retrieval-Augmented Generation) API built with FastAPI, FAISS, and OpenAI. Upload documents, index them as vector embeddings, and ask natural language questions answered by an LLM grounded in your documents.

---

## Tech Stack

| Layer | Choice | Why |
|---|---|---|
| Framework | FastAPI | Async-native, auto OpenAPI docs, dependency injection |
| Embeddings | `sentence-transformers` (`all-MiniLM-L6-v2`) | Free, local, no API key needed |
| Vector Store | FAISS (IndexFlatIP) | Local, fast, no infra needed |
| LLM | Groq (`llama3-8b-8192`) | Free tier, extremely fast inference |
| Validation | Pydantic v2 | Schema enforcement, settings management |

---

## Setup

### 1. Clone and install

```bash
git clone <your-repo-url>
cd rag-qa-api
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate

pip install -r requirements.txt
```

### 2. Configure environment

```bash
cp .env.example .env
# Set your Groq API key (get one free at console.groq.com)
# GROQ_API_KEY=your-key-here
```

### 3. Run the server

```bash
uvicorn app.main:app --reload
```

API docs available at: http://localhost:8000/docs  
Frontend UI at: http://localhost:8000

---

## Switching LLM Models

Groq supports several free models. Edit `LLM_MODEL` in `.env`:

```
llama-3.3-70b-versatile   # default, well-rounded
llama-3.1-8b-instant      # faster, lighter
mixtral-8x7b-32768        # large context window
gemma2-9b-it              # Google Gemma 2
```

---

## Authentication

All endpoints require the `X-API-Key` header. Default value is `secret-api-key` (set `API_KEY` in `.env` to change).

```bash
-H "X-API-Key: secret-api-key"
```

---

## API Endpoints

### POST /documents — Ingest documents

```bash
curl -X POST http://localhost:8000/documents \
  -H "Content-Type: application/json" \
  -H "X-API-Key: secret-api-key" \
  -d '{
    "documents": [
      {"title": "My Doc", "content": "FastAPI is a modern Python web framework..."}
    ]
  }'
```

### POST /documents/upload — Upload a file (TXT, MD, PDF)

```bash
curl -X POST http://localhost:8000/documents/upload \
  -H "X-API-Key: secret-api-key" \
  -F "title=My PDF" \
  -F "file=@/path/to/document.pdf"
```

### GET /documents — List all indexed documents

```bash
curl http://localhost:8000/documents \
  -H "X-API-Key: secret-api-key"
```

### DELETE /documents/{doc_id} — Delete a document

```bash
curl -X DELETE http://localhost:8000/documents/<doc_id> \
  -H "X-API-Key: secret-api-key"
```

### POST /query — Ask a question

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -H "X-API-Key: secret-api-key" \
  -d '{"question": "What is machine learning?"}'
```

### POST /query/stream — Streaming answer (SSE)

```bash
curl -X POST http://localhost:8000/query/stream \
  -H "Content-Type: application/json" \
  -H "X-API-Key: secret-api-key" \
  -d '{"question": "Explain vector databases"}'
```

---

## Load Sample Data

```bash
curl -X POST http://localhost:8000/documents \
  -H "Content-Type: application/json" \
  -H "X-API-Key: secret-api-key" \
  -d @sample_docs/ai_overview.json
```

---

## Run Tests

```bash
pytest tests/ -v
```

---

## Design Patterns & Principles

- **SOLID**: Each service has a single responsibility. `DocumentService` orchestrates but delegates to `EmbeddingService`, `VectorStoreService`, and `LLMService`.
- **Dependency Injection**: FastAPI's `Depends()` wires services together. Swap any service without touching routes.
- **Loose Coupling**: Routes depend on `DocumentService` interface, not concrete implementations.
- **Exception Handling**: Custom exception classes with registered FastAPI handlers return clean JSON errors.
- **Repository Pattern**: `VectorStoreService` abstracts all FAISS operations behind a clean interface.
- **Configuration**: `pydantic-settings` loads from `.env` with type validation and a single `get_settings()` cached factory.

---

## Project Structure

```
app/
├── api/routes/       # FastAPI route handlers (thin layer)
├── core/             # Config, DI, custom exceptions
├── models/           # Pydantic request/response schemas
├── services/         # Business logic (chunker, embedder, vector store, LLM, document orchestrator)
└── main.py           # App factory, middleware, exception handlers
static/               # Frontend UI (vanilla JS, no build step)
tests/                # Unit tests
sample_docs/          # Sample data for evaluation
```
