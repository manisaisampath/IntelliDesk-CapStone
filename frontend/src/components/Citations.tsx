import type { RAGAnswer } from "../types/api";

export function Citations({ citations }: { citations: RAGAnswer["citations"] }) {
  if (!citations.length) return null;

  return (
    <div className="citation-list">
      <strong>Sources</strong>
      {citations.map((citation) => (
        <blockquote key={citation.chunk_id}>
          <span>{citation.source_title}</span>
          {citation.quote && <p>{citation.quote}</p>}
        </blockquote>
      ))}
    </div>
  );
}
