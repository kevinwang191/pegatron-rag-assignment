import type { ChangeEvent } from "react";
import type { UploadStatus } from "../types";

interface DocumentUploadProps {
  onUpload: (file: File) => void;
  uploadStatus: UploadStatus | null;
  loading: boolean;
  error: string | null;
}

export function DocumentUpload({
  onUpload,
  uploadStatus,
  loading,
  error,
}: DocumentUploadProps) {
  const handleFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (file) {
      onUpload(file);
    }
    event.target.value = "";
  };

  return (
    <section className="card">
      <h2>Upload PDF</h2>
      <label className="upload-area">
        <input
          type="file"
          accept="application/pdf,.pdf"
          onChange={handleFileChange}
          disabled={loading}
        />
        <span>
          {loading ? "Uploading and indexing..." : "Choose a PDF file"}
        </span>
      </label>

      {error && <p className="error">{error}</p>}

      {uploadStatus && (
        <div className="upload-status">
          <p>
            <strong>Filename:</strong> {uploadStatus.filename}
          </p>
          <p>
            <strong>Document ID:</strong>{" "}
            <code>{uploadStatus.document_id}</code>
          </p>
          <p>
            <strong>Pages extracted:</strong> {uploadStatus.pages_extracted}
          </p>
          <p>
            <strong>Chunks created:</strong> {uploadStatus.chunks_created}
          </p>
          <p>
            <strong>Status:</strong> {uploadStatus.status}
          </p>
        </div>
      )}
    </section>
  );
}
