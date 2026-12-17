import { useState, type FormEvent } from "react";
import { ApiError, authApi } from "../services/api";
import { useAuth } from "../contexts/AuthContext";
import { Brand } from "../routes/ProtectedRoute";
export function AuthPage({
  register,
  onDone,
  navigate,
}: {
  register: boolean;
  onDone(): void;
  navigate(path: string): void;
}) {
  const { login } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [name, setName] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [notice, setNotice] = useState("");
  async function submit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError("");
    setNotice("");
    try {
      if (register) {
        await authApi.register(email, password, name);
        setNotice("Account created. Sign in with your new customer account.");
        navigate("/login");
      } else {
        await login(email, password);
        onDone();
      }
    } catch (cause) {
      setError(cause instanceof ApiError ? cause.message : "Unable to complete this request.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <main className="auth-page">
      <div className="auth-art">
        <div className="art-grid" />
        <div className="art-copy">
          <Brand />
          <div className="art-message">
            <span className="eyebrow">SUPPORT, IN SYNC</span>
            <h1>
              Every conversation.
              <br />
              One clear view.
            </h1>
            <p>
              Bring your support team and customers together in a workspace designed to move things
              forward.
            </p>
          </div>
          <span className="art-caption">Thoughtful support starts here.</span>
        </div>
      </div>
      <section className="auth-panel">
        <div className="auth-mobile-brand">
          <Brand />
        </div>
        <form className="auth-form" onSubmit={submit}>
          <div className="eyebrow">WELCOME TO INTELLIDESK</div>
          <h2>{register ? "Create your account" : "Welcome back"}</h2>
          <p>
            {register
              ? "Set up your customer account to get started."
              : "Sign in to continue to your workspace."}
          </p>
          {error && (
            <div className="error-banner" role="alert">
              {error}
            </div>
          )}
          {notice && <div className="success-banner">{notice}</div>}
          {register && (
            <label>
              Full name
              <input
                required
                maxLength={120}
                autoComplete="name"
                value={name}
                onChange={(e) => setName(e.target.value)}
                placeholder="Jordan Lee"
              />
            </label>
          )}
          <label>
            Email address
            <input
              required
              type="email"
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@company.com"
            />
          </label>
          <label>
            Password
            <input
              required
              type="password"
              minLength={register ? 8 : 1}
              maxLength={128}
              autoComplete={register ? "new-password" : "current-password"}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="At least 8 characters"
            />
          </label>
          <button className="button primary full" disabled={busy}>
            {busy ? "Please wait…" : register ? "Create account" : "Sign in"}
          </button>
          <div className="auth-switch">
            {register ? "Already have an account?" : "New to IntelliDesk?"}{" "}
            <button type="button" onClick={() => navigate(register ? "/login" : "/register")}>
              {register ? "Sign in" : "Create an account"}
            </button>
          </div>
        </form>
        <small className="auth-foot">
          By continuing, you agree to use IntelliDesk responsibly.
        </small>
      </section>
    </main>
  );
}
