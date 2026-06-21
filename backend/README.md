# Backend — FastAPI RAG API

Python backend for PDF ingestion, chunking, embedding, retrieval, and answer generation.

## Prerequisites

- Python 3.11+
- OpenAI API key

## Setup

```bash
cd backend
python -m venv venv

# Windows
venv\Scripts\activate

# macOS / Linux
source venv/bin/activate

pip install -r requirements.txt
copy .env.example .env
```

Edit `backend/.env` and set `OPENAI_API_KEY`.

## Run

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

## API Endpoints

| Method | Path        | Description                              |
|--------|-------------|------------------------------------------|
| GET    | `/health`   | Health check                             |
| POST   | `/upload`   | Upload PDF and index into ChromaDB       |
| POST   | `/ask`      | RAG question answering with sources      |
| POST   | `/summary`  | Map-reduce document summary              |

### POST /upload

- **Request:** multipart form with `file` (PDF), optional `chunk_size`, `chunk_overlap`
- **Response:** `{ "document_id", "filename", "pages_extracted", "chunks_created", "status" }`

### POST /ask

- **Request:** `{ "document_id", "question", "top_k" }`
- **Response:** `{ "answer", "sources": [{ "chunk_id", "page_number", "chunk_index", "text_preview", "distance" }] }`

### POST /summary

- **Request:** `{ "document_id" }`
- **Response:** `{ "summary", "method", "chunks_used" }`

## Project Structure

```
backend/
├── app/
│   ├── main.py
│   ├── config.py
│   ├── routes/
│   │   ├── document_routes.py   # POST /upload
│   │   └── chat_routes.py       # POST /ask, POST /summary
│   ├── api/routes/
│   │   └── health.py            # GET /health
│   ├── models/schemas.py
│   └── services/
│       ├── pdf_service.py
│       ├── text_cleaner.py
│       ├── chunk_service.py
│       ├── embedding_service.py
│       ├── vector_store_service.py
│       ├── rag_service.py
│       └── summary_service.py
├── storage/
│   ├── uploads/                 # Uploaded PDFs (gitignored)
│   └── chroma/                  # ChromaDB data (gitignored)
├── requirements.txt
└── README.md
```

## Services

| Module                  | Responsibility                          |
|-------------------------|-----------------------------------------|
| `pdf_service`           | Page-by-page PDF extraction (PyMuPDF)   |
| `text_cleaner`          | Text normalization                      |
| `chunk_service`         | Overlapping chunk splitting             |
| `embedding_service`     | OpenAI `text-embedding-3-small`         |
| `vector_store_service`  | ChromaDB persistence and search         |
| `rag_service`           | Retrieval + grounded Q&A                |
| `summary_service`       | Map-reduce document summarization       |
