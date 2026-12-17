import type { Ticket } from "../types/api";
import { pretty } from "../utils/format";
import { Empty, ErrorMessage, Loading } from "../components/Feedback";
export function HomePage({
  tickets = [],
  role,
  onOpen,
  navigate,
  loading = false,
  error = "",
}: {
  tickets?: Ticket[];
  role: string;
  onOpen(ticket: Ticket): void;
  navigate(path: string): void;
  loading?: boolean;
  error?: string;
}) {
  const safeTickets = Array.isArray(tickets) ? tickets : [];
  const customer = role === "customer";
  const title = customer
    ? "Your support, at a glance."
    : role === "support_manager"
      ? "Team support, in focus."
      : role === "administrator"
        ? "Support operations, in focus."
        : "Your queue, in focus.";
  const open = safeTickets.filter(
    (ticket) => !["resolved", "closed"].includes(ticket.status),
  ).length;
  const urgent = safeTickets.filter((ticket) =>
    ["high", "critical"].includes(ticket.priority),
  ).length;
  return (
    <>
      <div className="welcome-row">
        <div>
          <div className="eyebrow">
            {new Date()
              .toLocaleDateString(undefined, { weekday: "long", month: "long", day: "numeric" })
              .toUpperCase()}
          </div>
          <h1>{title}</h1>
          <p>
            {customer
              ? "Keep track of your requests and stay in the loop with your support team."
              : role === "administrator"
                ? "Review tickets, manage approved knowledge, and oversee assignment proposals."
                : "Here’s what’s happening across the tickets you can access."}
          </p>
        </div>
        {customer && (
          <button className="button primary" onClick={() => navigate("/new")}>
            ＋ Create a ticket
          </button>
        )}
      </div>
      {error && <ErrorMessage>{error}</ErrorMessage>}
      <section className="metric-grid">
        <Metric
          label={customer ? "My requests" : "Visible tickets"}
          value={safeTickets.length}
          detail="In your current view"
          icon="▤"
        />
        <Metric label="Needs attention" value={open} detail="Not yet resolved" icon="◷" />
        <Metric label="High priority" value={urgent} detail="High or critical" icon="↗" />
      </section>
      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>{customer ? "Recent tickets" : "Recent queue activity"}</h2>
            <p>{customer ? "Your latest support requests" : "Tickets visible to your account"}</p>
          </div>
          <button className="text-button" onClick={() => navigate("/tickets")}>
            View all <span>→</span>
          </button>
        </div>
        {loading ? (
          <Loading label="Loading tickets" />
        ) : error ? (
          <Empty
            title="Tickets could not be loaded"
            detail="Try again after checking your connection."
          />
        ) : safeTickets.length ? (
          <div className="compact-list">
            {safeTickets.slice(0, 5).map((ticket) => (
              <button className="compact-ticket" key={ticket.id} onClick={() => onOpen(ticket)}>
                <span className="ticket-mark">#{ticket.ticket_number}</span>
                <span className="compact-main">
                  <strong>{ticket.subject}</strong>
                  <small>Updated {new Date(ticket.updated_at).toLocaleDateString()}</small>
                </span>
                <span className={`badge status-${ticket.status}`}>{pretty(ticket.status)}</span>
                <span className={`priority priority-${ticket.priority}`}>
                  <i />
                  {pretty(ticket.priority)}
                </span>
                <span className="row-arrow">→</span>
              </button>
            ))}
          </div>
        ) : (
          <div className="home-empty">
            <span className="empty-icon">▤</span>
            <strong>{customer ? "No tickets just yet" : "Your queue is clear"}</strong>
            <span>
              {customer
                ? "Create a ticket and your support journey will show up here."
                : "Your visible queue is clear."}
            </span>
            {customer && (
              <button className="button secondary" onClick={() => navigate("/new")}>
                Create your first ticket
              </button>
            )}
          </div>
        )}
      </section>
    </>
  );
}
function Metric({
  label,
  value,
  detail,
  icon,
}: {
  label: string;
  value: number;
  detail: string;
  icon: string;
}) {
  return (
    <article className="metric-card">
      <div className="metric-top">
        <span>{label}</span>
        <span className="metric-icon">{icon}</span>
      </div>
      <strong>{value}</strong>
      <small>{detail}</small>
    </article>
  );
}
