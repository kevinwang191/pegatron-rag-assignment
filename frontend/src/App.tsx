import { useState } from "react";
import { ChatPanel } from "./components/ChatPanel";
import { DocumentUpload } from "./components/DocumentUpload";
import { MessageList } from "./components/MessageList";
import { SettingsPanel } from "./components/SettingsPanel";
import { SourceChunks } from "./components/SourceChunks";
import { useChat } from "./hooks/useChat";
import { useUpload } from "./hooks/useUpload";
import type { RagSettings } from "./types";

const DEFAULT_SETTINGS: RagSettings = {
  chunk_size: 1000,
  chunk_overlap: 150,
  top_k: 5,
};

export default function App() {
  const [settings, setSettings] = useState<RagSettings>(DEFAULT_SETTINGS);
  const { uploadStatus, loading: uploadLoading, error: uploadError, upload } =
    useUpload(settings);
  const documentId = uploadStatus?.document_id ?? null;
  const {
    answer,
    sources,
    meta,
    loading: chatLoading,
    error: chatError,
    sendQuestion,
  } = useChat(documentId, settings);

  const handleUpload = async (file: File) => {
    await upload(file);
  };

  return (
    <div className="app">
      <header className="header">
        <h1>Pegatron RAG Chat</h1>
        <p>Upload a PDF and ask questions grounded in document content.</p>
      </header>

      <main className="layout">
        <div className="column">
          <DocumentUpload
            onUpload={handleUpload}
            uploadStatus={uploadStatus}
            loading={uploadLoading}
            error={uploadError}
          />
          <SettingsPanel
            settings={settings}
            onChange={setSettings}
            disabled={uploadLoading}
          />
        </div>

        <div className="column main-column">
          <ChatPanel
            onSend={sendQuestion}
            loading={chatLoading}
            disabled={!documentId}
            error={chatError}
          />
          <MessageList answer={answer} meta={meta} loading={chatLoading} />
          <SourceChunks sources={sources} />
        </div>
      </main>
    </div>
  );
}
