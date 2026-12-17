import { useEffect, useState, type ChangeEvent, type FormEvent, type ReactNode } from "react";
import type {
  AuditEvent,
  Ticket,
  TicketPriority,
  TicketStatus,
  Visibility,
  AIPrediction,
  TicketSummary,
  ResponseDraft,
  RAGAnswer,
  PredictionReview,
} from "../types/api";
import { ApiError, aiApi, ticketApi } from "../services/api";
import { Empty, ErrorMessage, Loading } from "../components/Feedback";
import { Citations } from "../components/Citations";
import { formatDate, pretty } from "../utils/format";
import { AgentAssistant } from "../components/AgentAssistant";
const transitions: Record<TicketStatus, TicketStatus[]> = {
  open: ["in_progress"],
  in_progress: ["open", "waiting_for_customer", "resolved"],
  waiting_for_customer: ["in_progress", "resolved"],
  resolved: ["closed", "open"],
  closed: ["open"],
};
export function TicketDetailPage({
  id,
  role,
  userId,
  back,
}: {
  id: string;
  role: string;
  userId: string;
  back(): void;
}) {
  const [ticket, setTicket] = useState<Ticket | null>(null);
  const [events, setEvents] = useState<AuditEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [body, setBody] = useState("");
  const [visibility, setVisibility] = useState<Visibility>("customer_visible");
  const [busy, setBusy] = useState(false);
  const [assignee, setAssignee] = useState("");
  const [message, setMessage] = useState("");
  const [aiBusy, setAiBusy] = useState(false);
  const [prediction, setPrediction] = useState<AIPrediction | null>(null);
  const [priorityPrediction, setPriorityPrediction] = useState<AIPrediction | null>(null);
  const [sentimentPrediction, setSentimentPrediction] = useState<AIPrediction | null>(null);
  const [similar, setSimilar] = useState<Array<{
    ticket_id: string;
    relevance: number;
    summary: string;
  }> | null>(null);
  const [summary, setSummary] = useState<TicketSummary | null>(null);
  const [draft, setDraft] = useState<ResponseDraft | null>(null);
  const [knowledge, setKnowledge] = useState<RAGAnswer | null>(null);
  const [question, setQuestion] = useState("");
  const [aiError, setAiError] = useState("");
  const customer = role === "customer",
    manager = role === "support_manager",
    staff = role === "support_agent" || manager || role === "administrator";
  async function load() {
    setLoading(true);
    setError("");
    try {
      const value = await ticketApi.detail(id);
      const messages = await ticketApi.messages(id);
      setTicket({ ...value, messages });
      if (staff || role === "administrator") {
        try {
          setEvents(await ticketApi.audit(id));
        } catch {
          setEvents([]);
        }
      }
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "Could not load this ticket.");
    } finally {
      setLoading(false);
    }
  }
  useEffect(() => {
    void load();
  }, [id]);
  async function send(event: FormEvent) {
    event.preventDefault();
    if (!body.trim()) return;
    setBusy(true);
    setMessage("");
    try {
      await ticketApi.message(id, body, customer ? "customer_visible" : visibility);
      setBody("");
      await load();
    } catch (cause) {
      setMessage(cause instanceof ApiError ? cause.message : "Message could not be sent.");
    } finally {
      setBusy(false);
    }
  }
  async function changeStatus(event: ChangeEvent<HTMLSelectElement>) {
    const next = event.target.value as TicketStatus;
    if (!next) return;
    if (
      ["resolved", "closed"].includes(next) &&
      !window.confirm(`Move this ticket to ${pretty(next)}?`)
    )
      return;
    setBusy(true);
    try {
      await ticketApi.status(id, next);
      await load();
    } catch (cause) {
      setMessage(cause instanceof ApiError ? cause.message : "Status could not be changed.");
    } finally {
      setBusy(false);
    }
  }
  async function changePriority(value: string) {
    setBusy(true);
    try {
      await ticketApi.update(id, { priority: value as TicketPriority });
      await load();
    } catch (cause) {
      setMessage(cause instanceof ApiError ? cause.message : "Priority could not be updated.");
    } finally {
      setBusy(false);
    }
  }
  async function changeAssignment(unassign = false) {
    const target = unassign ? null : assignee.trim();
    if (!unassign && !target) return;
    if (!window.confirm(unassign ? "Unassign this ticket?" : `Assign this ticket to ${target}?`))
      return;
    setBusy(true);
    try {
      await ticketApi.assign(id, target);
      setAssignee("");
      await load();
    } catch (cause) {
      setMessage(cause instanceof ApiError ? cause.message : "Assignment could not be changed.");
    } finally {
      setBusy(false);
    }
  }
  async function runAI<T>(operation: () => Promise<T>, onResult: (value: T) => void) {
    setAiBusy(true);
    setAiError("");
    try {
      onResult(await operation());
    } catch (cause) {
      setAiError(cause instanceof ApiError ? cause.message : "AI assistance is unavailable.");
    } finally {
      setAiBusy(false);
    }
  }
  async function reviewPrediction(
    prediction: AIPrediction,
    status: PredictionReview["review_status"],
    value: string | undefined,
    onResult: (next: AIPrediction) => void,
  ) {
    const predictionId = prediction.prediction_id;
    if (!predictionId) return;
    await runAI(
      () => aiApi.reviewPrediction(id, predictionId, status, value),
      (reviewed) =>
        onResult({
          ...prediction,
          label: reviewed.value,
          review_status: reviewed.review_status,
        }),
    );
  }
  if (loading) return <Loading label="Loading ticket" />;
  if (error)
    return (
      <>
        <button className="text-button back-button" onClick={back}>
          ← Back to tickets
        </button>
        <ErrorMessage>{error}</ErrorMessage>
      </>
    );
  if (!ticket) return null;
  const messages = (ticket.messages || []).filter(
    (item) => !customer || item.visibility === "customer_visible",
  );
  const customerStatusOptions = [
    ticket.status,
    ...(["resolved", "closed"].includes(ticket.status) ? ["open"] : []),
  ];
  const staffStatusOptions = [ticket.status, ...transitions[ticket.status]];
  return (
    <>
      <button className="text-button back-button" onClick={back}>
        ← Back to tickets
      </button>
      <div className="detail-title">
        <div>
          <div className="eyebrow">TICKET #{ticket.ticket_number}</div>
          <h1>{ticket.subject}</h1>
          <p>Created {formatDate(ticket.created_at)}</p>
        </div>
        <div className="detail-badges">
          <span className={`badge status-${ticket.status}`}>{pretty(ticket.status)}</span>
          <span className={`priority priority-${ticket.priority}`}>
            <i />
            {pretty(ticket.priority)}
          </span>
        </div>
      </div>
      {message && <ErrorMessage>{message}</ErrorMessage>}
      <div className="detail-grid">
        <div className="detail-main">
          <section className="panel description-panel">
            <div className="panel-heading">
              <div>
                <h2>Request details</h2>
                <p>Original description from the requester</p>
              </div>
            </div>
            <p className="description-text">{ticket.description}</p>
          </section>
          {staff && (
            <section className="panel ai-panel" aria-label="AI assistance">
              <div className="panel-heading">
                <div>
                  <h2>AI assistance</h2>
                  <p>Suggestions are advisory and require human review.</p>
                </div>
              </div>
              <div className="reply-tools">
                <button
                  className="button secondary"
                  disabled={aiBusy}
                  onClick={() => void runAI(() => aiApi.classify(id), setPrediction)}
                >
                  Analyze ticket
                </button>
                <button
                  className="button secondary"
                  disabled={aiBusy}
                  onClick={() => void runAI(() => aiApi.priority(id), setPriorityPrediction)}
                >
                  Predict priority
                </button>
                <button
                  className="button secondary"
                  disabled={aiBusy}
                  onClick={() => void runAI(() => aiApi.sentiment(id), setSentimentPrediction)}
                >
                  Analyze sentiment
                </button>
                <button
                  className="button secondary"
                  disabled={aiBusy}
                  onClick={() => void runAI(() => aiApi.summary(id), setSummary)}
                >
                  Generate summary
                </button>
                <button
                  className="button secondary"
                  disabled={aiBusy}
                  onClick={() => void runAI(() => aiApi.draft(id), setDraft)}
                >
                  Draft response
                </button>
                <button
                  className="button secondary"
                  disabled={aiBusy}
                  onClick={() => void runAI(() => aiApi.similar(id), setSimilar)}
                >
                  Find similar tickets
                </button>
              </div>
              {aiBusy && <p role="status">Working on AI assistance…</p>}
              {aiError && <ErrorMessage>{aiError}</ErrorMessage>}
              {prediction && (
                <PredictionResult
                  title="Category"
                  prediction={prediction}
                  disabled={aiBusy}
                  onReview={(status, value) =>
                    void reviewPrediction(prediction, status, value, setPrediction)
                  }
                />
              )}
              {priorityPrediction && (
                <PredictionResult
                  title="Predicted priority"
                  prediction={priorityPrediction}
                  disabled={aiBusy}
                  onReview={(status, value) =>
                    void reviewPrediction(priorityPrediction, status, value, setPriorityPrediction)
                  }
                />
              )}
              {sentimentPrediction && (
                <PredictionResult
                  title="Sentiment"
                  prediction={sentimentPrediction}
                  disabled={aiBusy}
                  onReview={(status, value) =>
                    void reviewPrediction(
                      sentimentPrediction,
                      status,
                      value,
                      setSentimentPrediction,
                    )
                  }
                />
              )}
              {similar && similar.length > 0 && (
                <div className="ai-result">
                  <strong>Similar resolved tickets</strong>
                  {similar.map((item) => (
                    <p key={item.ticket_id}>
                      {item.summary} ({Math.round(item.relevance * 100)}% match)
                    </p>
                  ))}
                </div>
              )}
              {similar?.length === 0 && (
                <Empty
                  title="No similar resolved tickets found"
                  detail="The backend returned no matching resolved tickets."
                />
              )}
              {summary && (
                <div className="ai-result">
                  <strong>Summary</strong>
                  <p>{summary.problem}</p>
                  <p>Impact: {summary.impact}</p>
                  <p>Timeline: {summary.timeline}</p>
                  <p>Current status: {summary.current_status}</p>
                  <p>
                    Attempted actions: {summary.attempted_actions.join(", ") || "None returned"}
                  </p>
                  <p>Open questions: {summary.open_questions.join(", ") || "None returned"}</p>
                  <p>Next step: {summary.next_step}</p>
                  <small>Model: {summary.model_version}</small>
                </div>
              )}
              {draft && (
                <div className="ai-result">
                  <label htmlFor="ai-draft">Editable AI draft</label>
                  <textarea
                    id="ai-draft"
                    rows={4}
                    value={draft.draft}
                    onChange={(e) => setDraft({ ...draft, draft: e.target.value })}
                  />
                  <small>
                    Review and copy into the customer-visible reply before sending. This draft is
                    never sent automatically.
                  </small>
                  <Citations citations={draft.citations} />
                </div>
              )}
              <div className="ai-result">
                <label htmlFor="knowledge-question">Ask approved knowledge</label>
                <div className="reply-tools">
                  <input
                    id="knowledge-question"
                    value={question}
                    onChange={(e) => setQuestion(e.target.value)}
                    placeholder="Ask a question"
                  />
                  <button
                    className="button secondary"
                    disabled={aiBusy || !question.trim()}
                    onClick={() => void runAI(() => aiApi.knowledge(id, question), setKnowledge)}
                  >
                    Ask
                  </button>
                </div>
              </div>
              {knowledge && (
                <div className="ai-result">
                  <p>
                    Evidence: <strong>{pretty(knowledge.evidence_status)}</strong>
                  </p>
                  <p>{knowledge.answer}</p>
                  <Citations citations={knowledge.citations} />
                </div>
              )}
            </section>
          )}
          {staff && <AgentAssistant ticketId={id} />}
          <section className="panel conversation-panel">
            <div className="panel-heading">
              <div>
                <h2>Conversation</h2>
                <p>
                  {messages.length} {messages.length === 1 ? "message" : "messages"}
                </p>
              </div>
            </div>
            <div className="thread">
              {messages.length ? (
                messages.map((item) => (
                  <article
                    key={item.id}
                    className={`message-card ${item.visibility === "internal" ? "internal-message" : ""}`}
                  >
                    <div className="message-meta">
                      <span className="message-avatar">
                        {item.author_id === userId ? "Y" : "S"}
                      </span>
                      <strong>
                        {item.author_id === userId
                          ? "You"
                          : customer
                            ? "Support team"
                            : `User ${item.author_id.slice(0, 8)}`}
                      </strong>
                      {item.visibility === "internal" && (
                        <span className="internal-tag">Internal note</span>
                      )}
                      <time>{formatDate(item.created_at)}</time>
                    </div>
                    <p>{item.body}</p>
                  </article>
                ))
              ) : (
                <div className="conversation-empty">
                  No messages yet. Add context below to continue.
                </div>
              )}
            </div>
            <form className="reply-form" onSubmit={send}>
              <label htmlFor="reply-body">
                {customer ? "Your message" : "Reply to conversation"}
              </label>
              {staff && (
                <div className="reply-tools">
                  <select
                    aria-label="Message visibility"
                    value={visibility}
                    onChange={(e) => setVisibility(e.target.value as Visibility)}
                  >
                    <option value="customer_visible">Customer-visible reply</option>
                    <option value="internal">Internal note</option>
                  </select>
                  {visibility === "internal" && (
                    <span className="internal-hint">Only support staff can see this note.</span>
                  )}
                </div>
              )}
              <textarea
                id="reply-body"
                rows={4}
                value={body}
                onChange={(e) => setBody(e.target.value)}
                placeholder={
                  visibility === "internal" ? "Add an internal note…" : "Write a message…"
                }
                required
              />
              <div className="reply-actions">
                <small>
                  {visibility === "internal" && !customer
                    ? "Internal notes are hidden from customers."
                    : "Your support team will see your reply."}
                </small>
                <button className="button primary" disabled={busy || !body.trim()}>
                  {busy ? "Sending…" : "Send message"}
                </button>
              </div>
            </form>
          </section>
        </div>
        <aside className="detail-side">
          <section className="panel properties-panel">
            <div className="panel-heading">
              <div>
                <h2>Ticket properties</h2>
                <p>Current status and ownership</p>
              </div>
            </div>
            <Property label="Status">
              <select
                aria-label="Ticket status"
                value={ticket.status}
                disabled={(!staff && !customer) || busy}
                onChange={changeStatus}
              >
                {(staff ? staffStatusOptions : customerStatusOptions).map((value) => (
                  <option key={value} value={value}>
                    {pretty(value)}
                  </option>
                ))}
              </select>
            </Property>
            <Property label="Priority">
              {staff ? (
                <select
                  aria-label="Ticket priority"
                  value={ticket.priority}
                  disabled={busy}
                  onChange={(e) => void changePriority(e.target.value)}
                >
                  {["low", "medium", "high", "critical"].map((value) => (
                    <option key={value}>{value}</option>
                  ))}
                </select>
              ) : (
                <span className={`priority priority-${ticket.priority}`}>
                  <i />
                  {pretty(ticket.priority)}
                </span>
              )}
            </Property>
            <Property label="Category">{ticket.category || "Not set"}</Property>
            <Property label="Customer">
              <span className="id-text">{ticket.customer_id}</span>
            </Property>
            <Property label="Assigned to">
              <span className="id-text">{ticket.assigned_agent_id || "Unassigned"}</span>
            </Property>
            <Property label="Last updated">{formatDate(ticket.updated_at)}</Property>
            {(manager || role === "administrator") && (
              <div className="assignment-box">
                <label htmlFor="agent-id">Change assignment</label>
                <small>
                  Enter an existing user ID. There is no user directory API yet.
                </small>
                <input
                  id="agent-id"
                  value={assignee}
                  onChange={(e) => setAssignee(e.target.value)}
                  placeholder="Existing agent ID"
                />
                <button
                  className="button secondary full"
                  disabled={busy || !assignee.trim()}
                  onClick={() => void changeAssignment()}
                >
                  Assign ticket
                </button>
                {ticket.assigned_agent_id && (
                  <button
                    className="text-button unassign"
                    disabled={busy}
                    onClick={() => void changeAssignment(true)}
                  >
                    Unassign ticket
                  </button>
                )}
              </div>
            )}
          </section>
          {(staff || role === "administrator") && (
            <section className="panel audit-panel">
              <div className="panel-heading">
                <div>
                  <h2>Activity</h2>
                  <p>Authorized audit history</p>
                </div>
              </div>
              {events.length ? (
                events.slice(0, 8).map((event) => (
                  <div className="audit-item" key={event.id}>
                    <span className="audit-dot" />
                    <div>
                      <strong>{pretty(event.event_type)}</strong>
                      {event.field_changed && (
                        <small>
                          {pretty(event.field_changed)}: {event.previous_value || "—"} →{" "}
                          {event.new_value || "—"}
                        </small>
                      )}
                      <time>{formatDate(event.created_at)}</time>
                    </div>
                  </div>
                ))
              ) : (
                <p className="muted small-copy">No audit events available.</p>
              )}
            </section>
          )}
        </aside>
      </div>
    </>
  );
}
function Property({ label, children }: { label: string; children: ReactNode }) {
  return (
    <div className="property">
      <span>{label}</span>
      <div>{children}</div>
    </div>
  );
}

function PredictionResult({
  title,
  prediction,
  disabled,
  onReview,
}: {
  title: string;
  prediction: AIPrediction;
  disabled: boolean;
  onReview(status: PredictionReview["review_status"], value?: string): void;
}) {
  const [override, setOverride] = useState(prediction.label);
  const pending = prediction.review_status === "pending" && Boolean(prediction.prediction_id);
  return (
    <div className="ai-result prediction-result" role="status">
      <strong>
        {title}: {prediction.label}
      </strong>
      <p>
        Confidence:{" "}
        {prediction.confidence === null
          ? "Not provided"
          : `${Math.round(prediction.confidence * 100)}%`}
        {" · "}Model: {prediction.model_version}
      </p>
      {prediction.abstained && <p>Abstained: {prediction.reason || "No reason provided."}</p>}
      {!prediction.abstained && prediction.reason && <p>{prediction.reason}</p>}
      <small>Review status: {pretty(prediction.review_status || "pending")}</small>
      {pending && (
        <div className="prediction-actions">
          <button
            className="button secondary small"
            disabled={disabled}
            onClick={() => onReview("accepted")}
          >
            Accept
          </button>
          <button
            className="button secondary small"
            disabled={disabled}
            onClick={() => onReview("rejected")}
          >
            Reject
          </button>
          <label>
            Override value
            <input value={override} onChange={(event) => setOverride(event.target.value)} />
          </label>
          <button
            className="button secondary small"
            disabled={disabled || !override.trim()}
            onClick={() => onReview("overridden", override.trim())}
          >
            Save override
          </button>
        </div>
      )}
    </div>
  );
}
