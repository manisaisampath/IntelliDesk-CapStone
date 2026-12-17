import type { ReactNode } from "react";
import { useAuth } from "../contexts/AuthContext";
export function ProtectedRoute({ children }: { children: ReactNode }) {
  const { user } = useAuth();
  return user ? <>{children}</> : <SignInNotice />;
}
function SignInNotice() {
  return (
    <section className="auth-page">
      <div className="auth-card">
        <Brand />
        <h1>Your workspace awaits</h1>
        <p>Sign in to view your support workspace.</p>
        <a className="button primary full" href="/login">
          Sign in
        </a>
      </div>
    </section>
  );
}
export function Brand() {
  return (
    <div className="brand">
      <span className="brand-mark">i</span>
      <span>IntelliDesk</span>
    </div>
  );
}
