# Project Context: Pegatron LightRAG RAG Assignment

## Goal
Build a local website where users can upload a PDF and ask questions. The system answers based on retrieved document content.

## Assignment Requirements
- Build a website with chat interface.
- User can upload a document.
- LLM answers questions based on provided document content.
- Cannot use GPT/Gemini API to parse the document.
- LLM is used only for text-to-text generation.
- Assume LLM max context size is 10K tokens.
- Must explain how documents longer than context size are handled.
- Must explain how summary is handled.
- Demo document: LightRAG paper.
- Demo questions:
  1. summary this document.
  2. compare LightRAG with GraphRAG.
  3. Performance of ablated versions of LightRAG.

## Tech Stack
Frontend:
- React + Vite

Backend:
- FastAPI
- PyMuPDF for PDF text extraction
- OpenAI text-embedding-3-small for embeddings
- OpenAI gpt-4o-mini for answer generation
- ChromaDB as local vector store

## Architecture
1. User uploads PDF.
2. Backend extracts text page by page using PyMuPDF.
3. Text is cleaned.
4. Text is split into overlapping chunks.
5. Chunks are embedded.
6. Chunks, embeddings, and page metadata are stored in ChromaDB.
7. User asks a question.
8. Query is embedded.
9. Top-k relevant chunks are retrieved.
10. LLM receives only retrieved context and generates an answer.
11. Answer is returned with source chunks and page numbers.

## Normal Q&A Flow
Use semantic retrieval:
- embed user query
- retrieve top-k chunks
- build prompt from retrieved chunks
- ask LLM to answer only using provided context
- return answer and sources

## Summary Flow
Use map-reduce:
- summarize chunk groups
- combine partial summaries
- generate final overall summary
Reason: summary requires global coverage, while normal retrieval may miss important sections.

## Default Settings
chunk_size: 1000 tokens
chunk_overlap: 150 tokens
top_k: 5

## Optional Advanced Settings
User can modify:
- chunk_size
- chunk_overlap
- top_k

## Engineering Rules
- Keep code modular.
- Do not put everything in one file.
- Do not use LLM to parse PDF directly.
- Preserve page numbers for citations.
- Show retrieved source chunks in the UI.
- Prefer simple stable implementation over over-engineering.
- Local demo only; no deployment required.

## AI Collaboration Rule
Cursor can help with planning, scaffolding, implementation, review, testing, debugging, and documentation.

Human developer is responsible for:
- architecture decisions
- validating output
- checking assignment compliance
- testing demo questions
- reviewing AI-generated code