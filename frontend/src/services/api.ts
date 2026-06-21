import axios, { AxiosError } from "axios";
import type {
  AskRequest,
  AskResponse,
  SummaryRequest,
  SummaryResponse,
  UploadResponse,
} from "../types";

const API_BASE =
  import.meta.env.VITE_API_BASE_URL?.trim() || "http://localhost:8000";

const client = axios.create({
  baseURL: API_BASE,
  timeout: 300000,
});

export function getErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const axiosError = error as AxiosError<{ detail?: string | { msg: string }[] }>;
    const detail = axiosError.response?.data?.detail;
    if (typeof detail === "string") {
      return detail;
    }
    if (Array.isArray(detail) && detail.length > 0) {
      return detail.map((item) => item.msg).join("; ");
    }
    return axiosError.message;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return "An unexpected error occurred";
}

export async function uploadDocument(
  file: File,
  chunkSize: number,
  chunkOverlap: number,
): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  formData.append("chunk_size", String(chunkSize));
  formData.append("chunk_overlap", String(chunkOverlap));

  const { data } = await client.post<UploadResponse>("/upload", formData);
  return data;
}

export async function askQuestion(payload: AskRequest): Promise<AskResponse> {
  const { data } = await client.post<AskResponse>("/ask", payload);
  return data;
}

export async function summarizeDocument(
  payload: SummaryRequest,
): Promise<SummaryResponse> {
  const { data } = await client.post<SummaryResponse>("/summary", payload);
  return data;
}
