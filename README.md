# Pegatron RAG Chat

## Project Overview

Pegatron RAG Chat is a local web application for PDF question answering. Users upload a PDF, the system indexes its content, and answers questions grounded in that document using RAG (Retrieval-Augmented Generation). Responses include source citations with page numbers.

## Features

- Upload and index PDF documents
- Retrieval-Augmented Generation (RAG) question answering
- Map-reduce document summarization
- Source citations with page references
- Configurable chunk size, chunk overlap, and top-k retrieval

## Tech Stack

- **Frontend:** React, Vite, TypeScript, Axios
- **Backend:** FastAPI
- **LLM & Embeddings:** OpenAI API (embeddings + chat)
- **Vector store:** ChromaDB
- **PDF parsing:** PyMuPDF

## Project Structure

```
pegatron-rag-assignment/
├── backend/
│   ├── app/
│   │   ├── routes/          # API endpoints (/upload, /ask, /summary)
│   │   ├── services/        # PDF, chunking, embedding, vector store, RAG, summary
│   │   └── main.py
│   ├── storage/             # Uploaded PDFs and ChromaDB data
│   └── requirements.txt
├── frontend/
│   └── src/                 # React UI components and API client
├── docs/
│   ├── project_context.md
│   ├── architecture.md
│   └── ai_work_log.md
└── README.md
```

## Setup

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
pip install -r requirements.txt
copy .env.example .env
```

Edit `backend/.env` and set your OpenAI API key:

```
OPENAI_API_KEY=your-key-here
```

### Frontend

```bash
cd frontend
npm install
```

Optional: copy `frontend/.env.example` to `frontend/.env` if the API is not at `http://localhost:8000`.

## Run

Start the backend:

```bash
cd backend
uvicorn app.main:app --reload --port 8000
```

Start the frontend (separate terminal):

```bash
cd frontend
npm run dev
```

Open http://localhost:5173 in your browser. API docs are available at http://localhost:8000/docs.

## Demo

1. Upload a PDF (e.g. the LightRAG paper).
2. Wait for indexing to complete (document ID, page count, and chunk count are shown).
3. Ask questions using the chat box or demo buttons.

Example questions:

- summary this document
- compare LightRAG with GraphRAG
- Performance of ablated versions of LightRAG

The first question uses map-reduce summarization (`POST /summary`). The others use semantic retrieval (`POST /ask`) and display answer sources with page numbers.

## Notes

- This project is intended as a local demonstration and is not production deployed.
- PDF text is extracted with PyMuPDF only; the LLM is used for text generation after indexing.
- OpenAI API keys are configured on the backend only and are not exposed to the frontend.
