import { useState, type FormEvent } from "react";
import { Citations } from "../components/Citations";
import { Empty, ErrorMessage, Loading } from "../components/Feedback";
import { ApiError, aiApi } from "../services/api";
import type { RAGAnswer } from "../types/api";

export function KnowledgeAskPage() {
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState<RAGAnswer | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  async function ask(event: FormEvent) {
    event.preventDefault();
    if (!question.trim()) return;

    setLoading(true);
    setError("");
    setAnswer(null);
    try {
      setAnswer(await aiApi.askKnowledge(question.trim()));
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "The knowledge request failed.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">APPROVED KNOWLEDGE</div>
          <h1>Knowledge assistant</h1>
          <p>Answers are grounded in active, administrator-approved sources.</p>
        </div>
      </div>
      <section className="panel knowledge-ask-panel">
        <form className="create-form" onSubmit={ask}>
          <label htmlFor="knowledge-ask-question">
            Question
            <textarea
              id="knowledge-ask-question"
              rows={4}
              maxLength={2000}
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Ask about an approved policy or support procedure"
              required
            />
          </label>
          <div className="form-actions">
            <button className="button primary" disabled={loading || !question.trim()}>
              {loading ? "Searching…" : "Ask knowledge"}
            </button>
          </div>
        </form>
        {loading && <Loading label="Searching approved sources" />}
        {error && <ErrorMessage>{error}</ErrorMessage>}
        {!loading && !error && !answer && (
          <Empty
            title="Ask a question to get started"
            detail="The answer will include citations when approved sources support it."
          />
        )}
        {answer && (
          <div className="knowledge-results" aria-live="polite">
            <article className="knowledge-answer">
              <div className="answer-status">
                Evidence: <strong>{answer.evidence_status.replaceAll("_", " ")}</strong>
              </div>
              <h3>Answer</h3>
              <p>{answer.answer}</p>
            </article>
            {answer.citations.length > 0 && (
              <section className="knowledge-evidence">
                <h3>Evidence &amp; Source Citations</h3>
                <Citations citations={answer.citations} />
              </section>
            )}
          </div>
        )}
      </section>
    </>
  );
}
