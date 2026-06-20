# Frontend — React Chat UI

React + Vite + TypeScript frontend for the PDF RAG chat application.

## Prerequisites

- Node.js 18+
- Backend running at `http://localhost:8000`

## Setup

```bash
cd frontend
npm install
```

Create a local env file (optional):

```bash
cp .env.example .env
```

## Run

```bash
npm run dev
```

App will be available at `http://localhost:5173` once implemented.

## Environment Variables

| Variable            | Default                  | Description          |
|---------------------|--------------------------|----------------------|
| `VITE_API_BASE_URL` | `http://localhost:8000`  | Backend API base URL |

## Project Structure

```
frontend/
├── src/
│   ├── components/
│   │   ├── ChatPanel.tsx       # Main chat input and layout
│   │   ├── DocumentUpload.tsx  # PDF upload control
│   │   ├── MessageList.tsx     # Chat message history
│   │   ├── SourceChunks.tsx    # Retrieved source display
│   │   └── SettingsPanel.tsx   # chunk_size, overlap, top_k
│   ├── hooks/
│   │   ├── useChat.ts          # Chat state and API calls
│   │   └── useUpload.ts        # Upload state and API calls
│   ├── services/
│   │   └── api.ts              # Backend HTTP client
│   ├── types/
│   │   └── index.ts            # Shared TypeScript types
│   └── styles/
│       └── app.css
├── package.json
└── README.md
```

## Component Map

| Component        | Purpose                                      |
|------------------|----------------------------------------------|
| `DocumentUpload` | Upload PDF, show indexing status             |
| `ChatPanel`      | Question input and send button               |
| `MessageList`    | Display user/assistant messages              |
| `SourceChunks`   | Show retrieved chunks with page numbers      |
| `SettingsPanel`  | Adjust chunk_size, chunk_overlap, top_k      |
