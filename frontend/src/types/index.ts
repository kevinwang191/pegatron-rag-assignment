export interface UploadResponse {
  document_id: string;
  filename: string;
  pages_extracted: number;
  chunks_created: number;
  status: string;
}

export interface AskRequest {
  document_id: string;
  question: string;
  top_k: number;
}

export interface SourceChunk {
  chunk_id: string;
  page_number: number;
  chunk_index: number;
  text_preview: string;
  distance: number | null;
}

export interface AskResponse {
  answer: string;
  sources: SourceChunk[];
}

export interface SummaryRequest {
  document_id: string;
}

export interface SummaryResponse {
  summary: string;
  method: string;
  chunks_used: number;
}

export interface RagSettings {
  chunk_size: number;
  chunk_overlap: number;
  top_k: number;
}

export interface UploadStatus {
  filename: string;
  document_id: string;
  pages_extracted: number;
  chunks_created: number;
  status: string;
}
