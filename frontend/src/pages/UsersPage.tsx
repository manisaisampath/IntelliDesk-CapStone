import { useEffect, useState, type FormEvent } from "react";
import { Empty, ErrorMessage, Loading } from "../components/Feedback";
import { ApiError, usersApi } from "../services/api";
import type { User } from "../types/api";

const AVAILABLE_ROLES = ["customer", "administrator"] as const;

export function UsersPage() {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [email, setEmail] = useState("");
  const [displayName, setDisplayName] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<string>("customer");
  const [submitting, setSubmitting] = useState(false);
  const [submitError, setSubmitError] = useState("");
  const [updatingId, setUpdatingId] = useState<string | null>(null);

  async function loadUsers() {
    setLoading(true);
    setError("");
    try {
      setUsers(await usersApi.list());
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "Could not load users.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void loadUsers();
  }, []);

  async function handleCreate(event: FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    setSubmitError("");
    try {
      const created = await usersApi.create({
        email: email.trim(),
        display_name: displayName.trim(),
        password,
        roles: [role],
      });
      setUsers((prev) => [created, ...prev]);
      setEmail("");
      setDisplayName("");
      setPassword("");
      setRole("customer");
    } catch (cause) {
      setSubmitError(cause instanceof ApiError ? cause.message : "Could not create user.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleRoleChange(userId: string, nextRole: string) {
    setUpdatingId(userId);
    setError("");
    try {
      const updated = await usersApi.updateRoles(userId, [nextRole]);
      setUsers((prev) => prev.map((item) => (item.id === userId ? updated : item)));
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "Could not update user role.");
    } finally {
      setUpdatingId(null);
    }
  }

  return (
    <>
      <div className="page-heading">
        <div>
          <div className="eyebrow">ADMINISTRATION</div>
          <h1>User management</h1>
          <p>Create support staff accounts and manage role assignments.</p>
        </div>
      </div>

      <section className="panel">
        <h2>Create user</h2>
        <form className="create-form" onSubmit={handleCreate}>
          <label htmlFor="admin-user-email">
            Email
            <input
              id="admin-user-email"
              type="email"
              required
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              placeholder="agent@intellidesk.local"
            />
          </label>
          <label htmlFor="admin-user-name">
            Display name
            <input
              id="admin-user-name"
              type="text"
              required
              value={displayName}
              onChange={(event) => setDisplayName(event.target.value)}
              placeholder="Alex Rivera"
            />
          </label>
          <label htmlFor="admin-user-password">
            Temporary password
            <input
              id="admin-user-password"
              type="password"
              required
              minLength={8}
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              placeholder="Minimum 8 characters"
            />
          </label>
          <label htmlFor="admin-user-role">
            Role
            <select
              id="admin-user-role"
              value={role}
              onChange={(event) => setRole(event.target.value)}
            >
              {AVAILABLE_ROLES.map((item) => (
                <option key={item} value={item}>
                  {item.replaceAll("_", " ")}
                </option>
              ))}
            </select>
          </label>
          {submitError && <ErrorMessage>{submitError}</ErrorMessage>}
          <div className="form-actions">
            <button className="button primary" disabled={submitting}>
              {submitting ? "Creating…" : "Create user"}
            </button>
          </div>
        </form>
      </section>

      <section className="panel">
        <h2>Platform users</h2>
        {loading && <Loading label="Loading users" />}
        {error && <ErrorMessage>{error}</ErrorMessage>}
        {!loading && !error && users.length === 0 && (
          <Empty title="No users found" detail="Create a user above to get started." />
        )}
        {!loading && users.length > 0 && (
          <div className="ticket-list">
            {users.map((item) => (
              <div key={item.id} className="ticket-row">
                <div>
                  <strong>{item.display_name}</strong>
                  <div className="muted">{item.email}</div>
                </div>
                <div className="form-actions">
                  <select
                    aria-label={`Role for ${item.email}`}
                    value={
                      item.roles.some((r) => r === "customer" || r === "administrator")
                        ? (item.roles.find((r) => r === "customer" || r === "administrator") ??
                          "customer")
                        : "customer"
                    }
                    disabled={updatingId === item.id}
                    onChange={(event) => void handleRoleChange(item.id, event.target.value)}
                  >
                    {AVAILABLE_ROLES.map((r) => (
                      <option key={r} value={r}>
                        {r.replaceAll("_", " ")}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </>
  );
}
