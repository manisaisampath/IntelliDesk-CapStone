import { useState } from "react";
import { Citations } from "./Citations";
import { Empty } from "./Feedback";
import { ApiError, agentApi, ticketApi } from "../services/api";
import type { AgentRunResponse, RAGAnswer } from "../types/api";

function isRecord(value: unknown): value is Record<string, unknown> {
  return value !== null && !Array.isArray(value);
}

function isCitation(value: unknown): value is RAGAnswer["citations"][number] {
  if (typeof value !== "object" || value === null) return false;
  const citation = value as Record<string, unknown>;
  return (
    typeof citation.source_id === "string" &&
    typeof citation.source_title === "string" &&
    typeof citation.chunk_id === "string" &&
    (typeof citation.quote === "string" || citation.quote === null)
  );
}

export function AgentAssistant({ ticketId: initialTicketId }: { ticketId?: string }) {
  const [request, setRequest] = useState("");
  const [ticketId, setTicketId] = useState(initialTicketId ?? "");
  const [result, setResult] = useState<AgentRunResponse | null>(null);
  const [draft, setDraft] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const run = async () => {
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const ticketReference = ticketId.trim();
      const resolvedTicketId = /^\d+$/.test(ticketReference)
        ? (await ticketApi.byNumber(ticketReference)).id
        : ticketReference || undefined;
      const response = await agentApi.run(
        request,
        resolvedTicketId,
      );
      setResult(response);
      const data = isRecord(response.result) ? response.result : null;
      setDraft(typeof data?.draft === "string" ? data.draft : "");
    } catch (caught) {
      setError(
        caught instanceof ApiError ? caught.message : "The agent could not complete the request.",
      );
    } finally {
      setLoading(false);
    }
  };
  const resultData = result && isRecord(result.result) ? result.result : null;
  const citations = Array.isArray(resultData?.citations)
    ? resultData.citations.filter(isCitation)
    : [];
  return (
    <section className="panel ai-panel">
      <div className="eyebrow">CONTROLLED MCP ASSISTANT</div>
      <h2>Agent assistant</h2>
      <p className="muted small-copy">
        Requests route only to approved tools. Use “policy” or “knowledge” to search sources,
        “similar” for related tickets, or “draft” for a response.
      </p>
      {!initialTicketId && (
        <label className="agent-field" htmlFor="agent-ticket-id">
          Ticket number or ID (needed for ticket-specific tools)
          <input
            id="agent-ticket-id"
            value={ticketId}
            onChange={(event) => setTicketId(event.target.value)}
            placeholder="e.g. 10001 or ticket UUID"
          />
        </label>
      )}
      <label htmlFor="agent-request">Request</label>
      <textarea
        id="agent-request"
        rows={3}
        value={request}
        onChange={(event) => setRequest(event.target.value)}
        placeholder="Ask for ticket context, approved policy knowledge, similar tickets, or a draft"
      />
      <button
        className="button primary"
        disabled={loading || !request.trim()}
        onClick={() => void run()}
      >
        {loading ? "Running…" : "Run approved tools"}
      </button>
      {loading && <p role="status">Running the selected approved tool…</p>}
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      {result && (
        <div className="agent-output" aria-live="polite">
          <p>{result.response}</p>
          {result.tool_activity.length > 0 ? (
            <p role="status">Tool used: {result.tool_activity.join(", ")}</p>
          ) : (
            <Empty
              title="No tool was run"
              detail="The request did not match an available action. Try one of the examples above."
            />
          )}
          {typeof resultData?.answer === "string" && (
            <>
              <h3>Knowledge answer</h3>
              <p>{resultData.answer}</p>
            </>
          )}
          {typeof resultData?.draft === "string" && (
            <div className="ai-result">
              <label htmlFor="agent-response-draft">Editable response draft</label>
              <textarea
                id="agent-response-draft"
                rows={5}
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
              />
              <small>This draft is not sent automatically. Review and copy it into a reply.</small>
            </div>
          )}
          {Array.isArray(result.result) && result.result.length > 0 && (
            <div className="ai-result">
              <strong>Similar resolved tickets</strong>
              {result.result.map((item, index) => {
                const similarTicket = isRecord(item) ? item : null;
                return (
                  <p key={String(similarTicket?.ticket_id ?? index)}>
                    {typeof similarTicket?.summary === "string"
                      ? similarTicket.summary
                      : "Ticket result"}
                    {typeof similarTicket?.relevance === "number" &&
                      ` (${Math.round(similarTicket.relevance * 100)}% match)`}
                  </p>
                );
              })}
            </div>
          )}
          {citations.length > 0 && <Citations citations={citations} />}
          {result.result !== null && (
            <details className="agent-raw-result">
              <summary>View complete tool result</summary>
              <pre>{JSON.stringify(result.result, null, 2)}</pre>
            </details>
          )}
        </div>
      )}
    </section>
  );
}
