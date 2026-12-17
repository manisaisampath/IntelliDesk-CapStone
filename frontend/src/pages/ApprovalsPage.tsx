import { useEffect, useMemo, useState, type FormEvent } from "react";
import { useAuth } from "../contexts/AuthContext";
import { Empty, ErrorMessage, Loading } from "../components/Feedback";
import { ApiError, approvalApi } from "../services/api";
import type { AssignmentApproval } from "../types/api";
import { formatDate, pretty } from "../utils/format";

export function ApprovalsPage({ role }: { role: string }) {
  const { user } = useAuth();
  const [items, setItems] = useState<AssignmentApproval[]>([]);
  const [details, setDetails] = useState<Record<string, AssignmentApproval>>({});
  const [loading, setLoading] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState<string | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [proposalBusy, setProposalBusy] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [comments, setComments] = useState<Record<string, string>>({});
  const [ticketId, setTicketId] = useState("");
  const [assigneeId, setAssigneeId] = useState("");
  const [reason, setReason] = useState("");
  const manager = role === "support_manager";
  const canReview = manager || role === "administrator";
  const canPropose = ["support_agent", "support_manager", "administrator"].includes(role);
  const sortedItems = useMemo(
    () =>
      [...items].sort((a, b) => Number(b.status === "pending") - Number(a.status === "pending")),
    [items],
  );

  useEffect(() => {
    let active = true;
    approvalApi
      .list()
      .then((data) => active && setItems(data))
      .catch((caught) => {
        if (active) {
          setError(caught instanceof ApiError ? caught.message : "Could not load approvals.");
        }
      })
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, []);

  async function propose(event: FormEvent) {
    event.preventDefault();
    setProposalBusy(true);
    setError("");
    setNotice("");
    try {
      const approval = await approvalApi.propose(ticketId.trim(), assigneeId.trim(), reason.trim());
      setItems((current) => [approval, ...current.filter((item) => item.id !== approval.id)]);
      setTicketId("");
      setAssigneeId("");
      setReason("");
      setNotice("Assignment proposal submitted for manager or administrator review.");
    } catch (caught) {
      setError(
        caught instanceof ApiError ? caught.message : "The proposal could not be submitted.",
      );
    } finally {
      setProposalBusy(false);
    }
  }

  async function loadDetails(id: string) {
    setLoadingDetail(id);
    setError("");
    try {
      const detail = await approvalApi.get(id);
      setDetails((current) => ({ ...current, [id]: detail }));
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "Could not load proposal details.");
    } finally {
      setLoadingDetail(null);
    }
  }

  async function review(id: string, decision: "approve" | "reject") {
    const approval = items.find((item) => item.id === id);
    if (!approval || approval.proposer_id === user?.id || approval.status !== "pending") return;
    if (
      !window.confirm(
        `${decision === "approve" ? "Approve" : "Reject"} the assignment proposal for ticket ${approval.ticket_number ?? "unknown"}?`,
      )
    ) {
      return;
    }
    setBusyId(id);
    setError("");
    setNotice("");
    try {
      const updated =
        decision === "approve"
          ? await approvalApi.approve(id, comments[id])
          : await approvalApi.reject(id, comments[id]);
      setItems((current) => current.map((item) => (item.id === id ? updated : item)));
      setDetails((current) => ({ ...current, [id]: updated }));
      setNotice(`Proposal ${pretty(updated.status)}.`);
    } catch (caught) {
      setError(caught instanceof ApiError ? caught.message : "The review could not be completed.");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">HUMAN REVIEW</div>
          <h1>Assignment approvals</h1>
          <p>
            {canReview
              ? "Review proposals before ticket assignments are changed."
              : "Track assignment proposals you submitted."}
          </p>
        </div>
      </div>

      {canPropose && (
        <section className="panel approval-proposal-panel">
          <div className="panel-heading">
            <div>
              <h2>Propose an assignment change</h2>
              <p>Submitting a proposal does not change the ticket assignment.</p>
            </div>
          </div>
          <form className="create-form" onSubmit={propose}>
            <label htmlFor="proposal-ticket-id">
              Ticket ID
              <input
                id="proposal-ticket-id"
                value={ticketId}
                onChange={(event) => setTicketId(event.target.value)}
                required
              />
            </label>
            <label htmlFor="proposal-agent-id">
              Existing support agent ID
              <input
                id="proposal-agent-id"
                value={assigneeId}
                onChange={(event) => setAssigneeId(event.target.value)}
                required
              />
            </label>
            <label htmlFor="proposal-reason">
              Reason
              <textarea
                id="proposal-reason"
                value={reason}
                onChange={(event) => setReason(event.target.value)}
                maxLength={1000}
                rows={3}
                required
              />
            </label>
            <div className="form-actions">
              <button
                className="button primary"
                disabled={proposalBusy || !ticketId.trim() || !assigneeId.trim() || !reason.trim()}
              >
                {proposalBusy ? "Submitting…" : "Submit proposal"}
              </button>
            </div>
          </form>
        </section>
      )}

      {error && <ErrorMessage>{error}</ErrorMessage>}
      {notice && (
        <div className="success-banner" role="status">
          {notice}
        </div>
      )}
      <section className="panel approval-list-panel">
        <div className="panel-heading">
          <div>
            <h2>Assignment requests</h2>
            <p>
              {canReview
                ? "Pending requests are shown first; review requests from other users."
                : "Your submitted requests, with pending items shown first."}
            </p>
          </div>
        </div>
        {loading ? (
          <Loading label="Loading approval requests" />
        ) : sortedItems.length === 0 ? (
          <Empty title="No approval requests" detail="New assignment proposals will appear here." />
        ) : (
          <div className="approval-list">
            {sortedItems.map((item) => {
              const detailsLoaded = details[item.id];
              const canReviewItem =
                canReview && item.status === "pending" && item.proposer_id !== user?.id;
              return (
                <article className="approval-card" key={item.id}>
                  <div className="approval-card-heading">
                    <div>
                      <strong>
                        Ticket {item.ticket_number ?? "unknown"}:{" "}
                        {item.ticket_subject ?? "Untitled"}
                      </strong>
                      <small>
                        Proposed by {item.proposer_name ?? item.proposer_id} ·{" "}
                        {formatDate(item.created_at)}
                      </small>
                    </div>
                    <span className={`badge approval-status-${item.status}`}>
                      {pretty(item.status)}
                    </span>
                  </div>
                  <p>
                    Assignee: {item.current_assignee_id ?? "Unassigned"} →{" "}
                    {item.proposed_assignee_id}
                  </p>
                  <p>Reason: {item.reason}</p>
                  {item.execution_result && (
                    <p className="approval-execution">Execution result: {item.execution_result}</p>
                  )}
                  {item.review_comment && <p>Review comment: {item.review_comment}</p>}
                  <div className="source-actions">
                    <button
                      className="button secondary small"
                      disabled={loadingDetail === item.id}
                      onClick={() => void loadDetails(item.id)}
                    >
                      {loadingDetail === item.id
                        ? "Loading…"
                        : detailsLoaded
                          ? "Refresh details"
                          : "View details"}
                    </button>
                    {canReviewItem && (
                      <>
                        <label className="approval-comment">
                          Review comment
                          <input
                            value={comments[item.id] ?? ""}
                            onChange={(event) =>
                              setComments((current) => ({
                                ...current,
                                [item.id]: event.target.value,
                              }))
                            }
                          />
                        </label>
                        <button
                          className="button primary small"
                          disabled={busyId === item.id}
                          onClick={() => void review(item.id, "approve")}
                        >
                          {busyId === item.id ? "Working…" : "Approve"}
                        </button>
                        <button
                          className="button secondary small"
                          disabled={busyId === item.id}
                          onClick={() => void review(item.id, "reject")}
                        >
                          {busyId === item.id ? "Working…" : "Reject"}
                        </button>
                      </>
                    )}
                    {canReview && item.proposer_id === user?.id && item.status === "pending" && (
                      <small className="muted">You cannot review your own proposal.</small>
                    )}
                  </div>
                  {detailsLoaded && (
                    <dl className="approval-details">
                      <div>
                        <dt>Approval ID</dt>
                        <dd>{detailsLoaded.id}</dd>
                      </div>
                      <div>
                        <dt>Current assignee ID</dt>
                        <dd>{detailsLoaded.current_assignee_id ?? "Unassigned"}</dd>
                      </div>
                      <div>
                        <dt>Proposed assignee ID</dt>
                        <dd>{detailsLoaded.proposed_assignee_id}</dd>
                      </div>
                      <div>
                        <dt>Reviewed</dt>
                        <dd>
                          {detailsLoaded.reviewed_at
                            ? formatDate(detailsLoaded.reviewed_at)
                            : "Not reviewed"}
                        </dd>
                      </div>
                      {detailsLoaded.execution_result && (
                        <div>
                          <dt>Execution result</dt>
                          <dd>{detailsLoaded.execution_result}</dd>
                        </div>
                      )}
                    </dl>
                  )}
                </article>
              );
            })}
          </div>
        )}
      </section>
    </>
  );
}
