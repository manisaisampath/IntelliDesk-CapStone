import { useState, type FormEvent } from "react";
import { ApiError, ticketApi } from "../services/api";
export function CreateTicketPage({
  onCreated,
  back,
}: {
  onCreated(id: string): void;
  back(): void;
}) {
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const ticket = await ticketApi.create(subject, description);
      onCreated(ticket.id);
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "Your ticket could not be created.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <button className="text-button back-button" onClick={back}>
        ← Back to overview
      </button>
      <div className="page-heading">
        <div>
          <div className="eyebrow">WE’RE HERE TO HELP</div>
          <h1>Tell us what’s going on.</h1>
          <p>Share a few details and our support team will take it from here.</p>
        </div>
      </div>
      <form className="panel create-form" onSubmit={submit}>
        {error && <div className="error-banner">{error}</div>}
        <label>
          Subject
          <input
            required
            maxLength={200}
            value={subject}
            onChange={(e) => setSubject(e.target.value)}
            placeholder="A short summary of the issue"
          />
        </label>
        <label>
          Description
          <textarea
            required
            rows={7}
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            placeholder="Include details that will help us investigate…"
          />
        </label>
        <div className="form-note">
          <span>ⓘ</span>Only include information relevant to resolving your request.
        </div>
        <div className="form-actions">
          <button type="button" className="button secondary" onClick={back}>
            Cancel
          </button>
          <button className="button primary" disabled={busy}>
            {busy ? "Creating…" : "Submit ticket"}
          </button>
        </div>
      </form>
    </>
  );
}
