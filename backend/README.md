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
```

Copy environment variables from the project root:

```bash
cp ../.env.example ../.env
# Edit ../.env and set OPENAI_API_KEY
```

## Run

```bash
uvicorn app.main:app --reload --port 8000
```

API docs will be available at `http://localhost:8000/docs` once implemented.

## Intended API Endpoints

| Method | Path       | Description                          |
|--------|------------|--------------------------------------|
| GET    | `/health`  | Health check                         |
| POST   | `/upload`  | Upload PDF and index into ChromaDB   |
| POST   | `/chat`    | Ask a question or request a summary  |
| GET    | `/settings`| Get current RAG settings             |
| PUT    | `/settings`| Update chunk_size, overlap, top_k    |

## Project Structure

```
backend/
├── app/
│   ├── main.py              # FastAPI entry point
│   ├── api/routes/          # HTTP route handlers
│   ├── core/config.py       # Settings loader
│   ├── models/schemas.py    # Pydantic models
│   ├── services/            # Business logic modules
│   └── data/                # ChromaDB persistence (gitignored)
├── requirements.txt
└── README.md
```

## Services

| Module            | Responsibility                        |
|-------------------|---------------------------------------|
| `pdf_extractor`   | Page-by-page text extraction (PyMuPDF)|
| `text_cleaner`    | Normalize extracted text              |
| `chunker`         | Split text into overlapping chunks    |
| `embedder`        | OpenAI text-embedding-3-small         |
| `vector_store`    | ChromaDB read/write                   |
| `retriever`       | Top-k semantic search                 |
| `llm_client`      | gpt-4o-mini text generation           |
| `rag_pipeline`    | Normal Q&A orchestration              |
| `summarizer`      | Map-reduce summary flow               |
