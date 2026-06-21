import type { SourceChunk } from "../types";

interface SourceChunksProps {
  sources: SourceChunk[];
}

export function SourceChunks({ sources }: SourceChunksProps) {
  if (sources.length === 0) {
    return null;
  }

  return (
    <section className="card">
      <h2>Sources ({sources.length})</h2>
      <div className="sources-list">
        {sources.map((source) => (
          <article key={source.chunk_id} className="source-item">
            <div className="source-meta">
              <span>Page {source.page_number}</span>
              <span>Index {source.chunk_index}</span>
              <span>
                <code>{source.chunk_id}</code>
              </span>
              {source.distance != null && (
                <span>Distance: {source.distance.toFixed(4)}</span>
              )}
            </div>
            <p>{source.text_preview}</p>
          </article>
        ))}
      </div>
    </section>
  );
}
