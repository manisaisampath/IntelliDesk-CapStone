export function Loading({ label = "Loading" }: { label?: string }) {
  return (
    <div className="state-card" role="status">
      <span className="spinner" />
      {label}…
    </div>
  );
}
export function ErrorMessage({ children }: { children: string }) {
  return (
    <div className="error-banner" role="alert">
      {children}
    </div>
  );
}
export function Empty({ title, detail }: { title: string; detail: string }) {
  return (
    <div className="state-card empty">
      <span className="empty-icon">⌕</span>
      <strong>{title}</strong>
      <span>{detail}</span>
    </div>
  );
}
