# Pegatron LightRAG RAG Assignment

A local web application where users upload a PDF and ask questions. Answers are generated from retrieved document content using a RAG (Retrieval-Augmented Generation) pipeline.

## Features

- Chat interface for document Q&A
- PDF document upload and indexing
- Semantic retrieval with source citations (page numbers)
- Map-reduce summarization for global document coverage
- Configurable chunk size, overlap, and top-k settings

## Tech Stack

| Layer    | Tools                                              |
|----------|----------------------------------------------------|
| Frontend | React, Vite, TypeScript                            |
| Backend  | FastAPI, PyMuPDF, OpenAI, ChromaDB                 |

## Repository Layout

```
pegatron-rag-assignment/
├── backend/          # FastAPI RAG API
├── frontend/         # React chat UI
├── docs/
│   ├── project_context.md   # Assignment requirements
│   ├── architecture.md      # System design overview
│   └── ai_work_log.md       # AI collaboration log
└── README.md
```

## Quick Start

### Backend

See [backend/README.md](backend/README.md) for setup instructions.

### Frontend

See [frontend/README.md](frontend/README.md) for setup instructions.

## Demo

- **Document:** LightRAG paper (PDF)
- **Sample questions:**
  1. Summarize this document.
  2. Compare LightRAG with GraphRAG.
  3. What is the performance of ablated versions of LightRAG?

## Documentation

- [Project Context](docs/project_context.md) — assignment requirements and constraints
- [Architecture](docs/architecture.md) — system design, data flows, and context-window strategy
