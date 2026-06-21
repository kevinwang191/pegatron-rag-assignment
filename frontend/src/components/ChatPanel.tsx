import { useState, type FormEvent } from "react";
import { DEMO_QUESTIONS } from "../hooks/useChat";

interface ChatPanelProps {
  onSend: (question: string) => void;
  loading: boolean;
  disabled: boolean;
  error: string | null;
}

export function ChatPanel({ onSend, loading, disabled, error }: ChatPanelProps) {
  const [question, setQuestion] = useState("");

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    onSend(question);
  };

  const handleDemoClick = (demoQuestion: string) => {
    setQuestion(demoQuestion);
    onSend(demoQuestion);
  };

  return (
    <section className="card">
      <h2>Chat</h2>
      <div className="demo-buttons">
        {DEMO_QUESTIONS.map((demo) => (
          <button
            key={demo}
            type="button"
            className="secondary"
            disabled={disabled || loading}
            onClick={() => handleDemoClick(demo)}
          >
            {demo}
          </button>
        ))}
      </div>

      <form className="chat-form" onSubmit={handleSubmit}>
        <textarea
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          placeholder="Ask a question about the uploaded document..."
          rows={3}
          disabled={disabled || loading}
        />
        <button type="submit" disabled={disabled || loading || !question.trim()}>
          {loading ? "Sending..." : "Send"}
        </button>
      </form>

      {error && <p className="error">{error}</p>}
    </section>
  );
}
