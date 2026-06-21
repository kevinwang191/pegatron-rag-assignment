interface MessageListProps {
  answer: string;
  meta: string | null;
  loading: boolean;
}

export function MessageList({ answer, meta, loading }: MessageListProps) {
  return (
    <section className="card">
      <h2>Answer</h2>
      {loading && <p className="loading">Generating response...</p>}
      {!loading && !answer && (
        <p className="hint">Upload a document and ask a question to see the answer.</p>
      )}
      {answer && <div className="answer-box">{answer}</div>}
      {meta && <p className="meta">{meta}</p>}
    </section>
  );
}
