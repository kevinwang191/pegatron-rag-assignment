# Architecture Overview

High-level design for the Pegatron LightRAG RAG assignment. See [project_context.md](project_context.md) for full requirements.

## System Context

```mermaid
flowchart LR
  User[User] --> FE[React Frontend]
  FE -->|HTTP| BE[FastAPI Backend]
  BE --> PyMuPDF[PyMuPDF]
  BE --> OpenAI_Embed[OpenAI Embeddings]
  BE --> ChromaDB[ChromaDB]
  BE --> OpenAI_LLM[gpt-4o-mini]
```

The frontend handles chat UI and document upload. The backend owns all AI operations — API keys never reach the browser.

## Upload and Indexing Flow

```mermaid
sequenceDiagram
  participant User
  participant Frontend
  participant API
  participant PDF as pdf_extractor
  participant Chunker
  participant Embedder
  participant Store as vector_store

  User->>Frontend: Upload PDF
  Frontend->>API: POST /upload
  API->>PDF: Extract text page by page
  PDF->>Chunker: Cleaned page text
  Chunker->>Embedder: Overlapping chunks with page metadata
  Embedder->>Store: Chunks + embeddings + page numbers
  Store-->>API: Index complete
  API-->>Frontend: Success + document ID
```

### Steps

1. User uploads a PDF via the frontend.
2. Backend extracts text **page by page** using PyMuPDF (no LLM parsing).
3. Text is cleaned and normalized.
4. Text is split into overlapping chunks (default: 1000 tokens, 150 overlap).
5. Each chunk is embedded with `text-embedding-3-small`.
6. Chunks, embeddings, and page metadata are stored in ChromaDB.

### Per-Chunk Metadata

| Field       | Description                    |
|-------------|--------------------------------|
| `chunk_id`  | Unique identifier              |
| `doc_id`    | Parent document identifier     |
| `text`      | Chunk text content             |
| `page`      | Source page number (citation)  |
| `embedding` | Vector representation          |

## Normal Q&A Flow

Used for targeted questions (e.g., "Compare LightRAG with GraphRAG").

```mermaid
sequenceDiagram
  participant User
  participant Frontend
  participant API
  participant Retriever
  participant LLM

  User->>Frontend: Ask question
  Frontend->>API: POST /chat
  API->>Retriever: Embed query, retrieve top-k
  Retriever-->>API: Relevant chunks + page numbers
  API->>LLM: Prompt with retrieved context only
  LLM-->>API: Generated answer
  API-->>Frontend: Answer + source chunks
```

### Steps

1. User query is embedded with the same embedding model.
2. Top-k most similar chunks are retrieved from ChromaDB (default k=5).
3. A prompt is built from retrieved chunks only.
4. LLM is instructed to answer strictly from provided context.
5. Response includes the answer and source chunks with page numbers.

## Summary Flow (Map-Reduce)

Used when the user asks for a document summary. Semantic retrieval alone may miss important sections spread across the document.

```mermaid
flowchart TB
  Chunks[All document chunks] --> Groups[Split into groups]
  Groups --> Map["Map: summarize each group (LLM)"]
  Map --> Partials[Partial summaries]
  Partials --> Reduce["Reduce: combine into final summary (LLM)"]
  Reduce --> Final[Overall document summary]
```

### Why Map-Reduce?

- A summary requires **global coverage** of the document.
- Top-k retrieval only returns a small subset and can miss key sections.
- Map-reduce ensures every chunk group is represented in the final summary.

## Handling Documents Longer Than LLM Context (10K tokens)

The LLM has a maximum context of ~10K tokens. Long documents are handled at two levels:

### Indexing (always)

- The full document is split into small overlapping chunks (~1000 tokens each).
- Only individual chunks or small groups of chunks are sent to the LLM at any time.
- The entire document never needs to fit in a single LLM call.

### Q&A (retrieval)

- Only the top-k retrieved chunks (default 5 × ~1000 tokens ≈ 5K tokens) are included in the prompt.
- This stays well within the 10K token limit while providing focused context.

### Summary (map-reduce)

- **Map phase:** chunks are grouped; each group is summarized independently (each call fits in context).
- **Reduce phase:** partial summaries are combined into a final summary (may require multiple reduce rounds if partials are large).

## Backend Module Map

```
app/
├── api/routes/
│   ├── health.py       # GET /health
│   ├── upload.py       # POST /upload
│   ├── chat.py         # POST /chat
│   └── settings.py     # GET/PUT /settings
├── services/
│   ├── pdf_extractor   # PyMuPDF page extraction
│   ├── text_cleaner    # Text normalization
│   ├── chunker         # Overlapping split
│   ├── embedder        # OpenAI embeddings
│   ├── vector_store    # ChromaDB CRUD
│   ├── retriever       # Semantic search
│   ├── llm_client      # gpt-4o-mini calls
│   ├── rag_pipeline    # Q&A orchestration
│   └── summarizer      # Map-reduce summary
├── models/schemas      # Request/response models
└── core/config         # Environment settings
```

## API Contract (Planned)

### POST /upload

- **Request:** multipart PDF file
- **Response:** `{ "doc_id": "...", "pages": 12, "chunks": 45 }`

### POST /chat

- **Request:** `{ "doc_id": "...", "question": "...", "mode": "qa" | "summary" }`
- **Response:** `{ "answer": "...", "sources": [{ "text": "...", "page": 3 }] }`

### GET /settings

- **Response:** `{ "chunk_size": 1000, "chunk_overlap": 150, "top_k": 5 }`

### PUT /settings

- **Request:** `{ "chunk_size": 800, "chunk_overlap": 100, "top_k": 7 }`
- **Response:** updated settings object

## Frontend Component Map

| Component        | Backend Interaction              |
|------------------|----------------------------------|
| `DocumentUpload` | POST /upload                     |
| `ChatPanel`      | POST /chat                       |
| `MessageList`    | Displays chat history            |
| `SourceChunks`   | Renders `sources` from /chat     |
| `SettingsPanel`  | GET/PUT /settings                |

## Default Settings

| Setting        | Default | Description                        |
|----------------|---------|------------------------------------|
| `chunk_size`   | 1000    | Tokens per chunk                   |
| `chunk_overlap`| 150     | Overlap between adjacent chunks    |
| `top_k`        | 5       | Number of chunks retrieved per query|

## Key Constraints

- PDF parsing uses **PyMuPDF only** — no GPT/Gemini for document parsing.
- LLM is used **only for text-to-text generation** after extraction.
- Page numbers are preserved for every chunk to enable citations.
- Retrieved source chunks are returned with every answer and shown in the UI.
- OpenAI API keys are stored server-side only.
