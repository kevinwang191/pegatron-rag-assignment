import { useCallback, useState } from "react";
import { getErrorMessage, uploadDocument } from "../services/api";
import type { RagSettings, UploadStatus } from "../types";

export function useUpload(settings: RagSettings) {
  const [uploadStatus, setUploadStatus] = useState<UploadStatus | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const upload = useCallback(
    async (file: File) => {
      setLoading(true);
      setError(null);
      try {
        const result = await uploadDocument(
          file,
          settings.chunk_size,
          settings.chunk_overlap,
        );
        setUploadStatus({
          filename: result.filename,
          document_id: result.document_id,
          pages_extracted: result.pages_extracted,
          chunks_created: result.chunks_created,
          status: result.status,
        });
        return result.document_id;
      } catch (err) {
        const message = getErrorMessage(err);
        setError(message);
        return null;
      } finally {
        setLoading(false);
      }
    },
    [settings.chunk_size, settings.chunk_overlap],
  );

  return { uploadStatus, loading, error, upload, setError };
}
