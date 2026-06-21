import { useCallback, useState } from "react";
import { askQuestion, getErrorMessage, summarizeDocument } from "../services/api";
import type { RagSettings, SourceChunk } from "../types";

const SUMMARY_TRIGGER = "summary this document";

export function useChat(documentId: string | null, settings: RagSettings) {
  const [answer, setAnswer] = useState("");
  const [sources, setSources] = useState<SourceChunk[]>([]);
  const [meta, setMeta] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const isSummaryQuestion = (question: string) =>
    question.trim().toLowerCase() === SUMMARY_TRIGGER;

  const sendQuestion = useCallback(
    async (question: string) => {
      const trimmed = question.trim();
      if (!trimmed) {
        setError("Please enter a question.");
        return;
      }
      if (!documentId) {
        setError("Upload a PDF document first.");
        return;
      }

      setLoading(true);
      setError(null);
      setAnswer("");
      setSources([]);
      setMeta(null);

      try {
        if (isSummaryQuestion(trimmed)) {
          const result = await summarizeDocument({ document_id: documentId });
          setAnswer(result.summary);
          setMeta(
            `Method: ${result.method} · Chunks used: ${result.chunks_used}`,
          );
        } else {
          const result = await askQuestion({
            document_id: documentId,
            question: trimmed,
            top_k: settings.top_k,
          });
          setAnswer(result.answer);
          setSources(result.sources);
        }
      } catch (err) {
        setError(getErrorMessage(err));
      } finally {
        setLoading(false);
      }
    },
    [documentId, settings.top_k],
  );

  return {
    answer,
    sources,
    meta,
    loading,
    error,
    sendQuestion,
    setError,
    isSummaryQuestion,
  };
}

export const DEMO_QUESTIONS = [
  "summary this document",
  "compare LightRAG with GraphRAG",
  "Performance of ablated versions of LightRAG",
] as const;
