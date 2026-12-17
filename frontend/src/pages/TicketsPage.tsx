import { useEffect, useState } from "react";
import type { Ticket, TicketFilters, TicketPage, TicketPriority, TicketStatus } from "../types/api";
import { ticketApi, ApiError } from "../services/api";
import { TicketTable } from "../components/TicketTable";
import { Empty, ErrorMessage, Loading } from "../components/Feedback";
export function TicketsPage({ role, onOpen }: { role: string; onOpen(ticket: Ticket): void }) {
  const [data, setData] = useState<TicketPage | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [category, setCategory] = useState("");
  const [assignedAgent, setAssignedAgent] = useState("");
  const [customerId, setCustomerId] = useState("");
  const [page, setPage] = useState(1);
  const customer = role === "customer",
    agent = role === "support_agent",
    manager = role === "support_manager";
  useEffect(() => {
    let current = true;
    setLoading(true);
    setError("");
    const filters: TicketFilters = {
      page,
      page_size: 10,
      sort_by: "updated_at",
      sort_order: "desc",
      ...(search ? { search } : {}),
      ...(status ? { status: status as TicketStatus } : {}),
      ...(priority ? { priority: priority as TicketPriority } : {}),
      ...(category ? { category } : {}),
      ...(agent ? { assigned_to_me: true } : {}),
      ...(manager && assignedAgent ? { assigned_agent_id: assignedAgent } : {}),
      ...(manager && customerId ? { customer_id: customerId } : {}),
    };
    ticketApi
      .list(filters)
      .then((value) => {
        if (current) setData(value);
      })
      .catch((cause) => {
        if (current)
          setError(cause instanceof ApiError ? cause.message : "Could not load tickets.");
      })
      .finally(() => {
        if (current) setLoading(false);
      });
    return () => {
      current = false;
    };
  }, [page, search, status, priority, category, agent, manager, assignedAgent, customerId]);
  const title = customer
    ? "My tickets"
    : manager
      ? "Team queue"
      : role === "administrator"
        ? "All tickets"
        : "Assigned to me";
  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">TICKET MANAGEMENT</div>
          <h1>{title}</h1>
          <p>
            {customer
              ? "Review your requests and continue a conversation."
              : manager
                ? "Inspect permitted tickets and manage assignments."
                : role === "administrator"
                  ? "Inspect tickets and use authorized AI assistance."
                  : "Work through tickets assigned to your account."}
          </p>
        </div>
        <span className="count-chip">{data?.total ?? "—"} total</span>
      </div>
      <section className="panel list-panel">
        <div className="filter-bar">
          <label className="search-box">
            <span>⌕</span>
            <input
              aria-label="Search tickets"
              placeholder="Search by subject or description"
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
          </label>
          <select
            aria-label="Filter by status"
            value={status}
            onChange={(e) => {
              setStatus(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All statuses</option>
            {["open", "in_progress", "waiting_for_customer", "resolved", "closed"].map((v) => (
              <option key={v} value={v}>
                {v.replaceAll("_", " ")}
              </option>
            ))}
          </select>
          <select
            aria-label="Filter by priority"
            value={priority}
            onChange={(e) => {
              setPriority(e.target.value);
              setPage(1);
            }}
          >
            <option value="">All priorities</option>
            {["low", "medium", "high", "critical"].map((v) => (
              <option key={v}>{v}</option>
            ))}
          </select>
          <input
            aria-label="Filter by category"
            placeholder="Category"
            value={category}
            onChange={(e) => {
              setCategory(e.target.value);
              setPage(1);
            }}
          />
          {manager && (
            <>
              <input
                aria-label="Filter by assigned agent ID"
                placeholder="Agent ID"
                value={assignedAgent}
                onChange={(e) => {
                  setAssignedAgent(e.target.value);
                  setPage(1);
                }}
              />
              <input
                aria-label="Filter by customer ID"
                placeholder="Customer ID"
                value={customerId}
                onChange={(e) => {
                  setCustomerId(e.target.value);
                  setPage(1);
                }}
              />
            </>
          )}
        </div>
        {loading ? (
          <Loading label="Loading tickets" />
        ) : error ? (
          <ErrorMessage>{error}</ErrorMessage>
        ) : data?.items.length ? (
          <>
            <TicketTable tickets={data.items} onOpen={onOpen} />
            <div className="pagination">
              <span>
                Showing {(data.page - 1) * data.page_size + 1}–
                {Math.min(data.page * data.page_size, data.total)} of {data.total}
              </span>
              <div>
                <button
                  className="button secondary small"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => p - 1)}
                >
                  ← Previous
                </button>
                <button
                  className="button secondary small"
                  disabled={page * data.page_size >= data.total}
                  onClick={() => setPage((p) => p + 1)}
                >
                  Next →
                </button>
              </div>
            </div>
          </>
        ) : (
          <Empty title="No matching tickets" detail="Try adjusting your search or filters." />
        )}
      </section>
    </>
  );
}
