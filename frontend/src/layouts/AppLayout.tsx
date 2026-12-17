import type { ReactNode } from "react";
import { useAuth } from "../contexts/AuthContext";
import type { Role } from "../types/api";
import { Brand } from "../routes/ProtectedRoute";
import { primaryRole } from "../utils/roles";
export function AppLayout({
  children,
  page,
  navigate,
}: {
  children: ReactNode;
  page: string;
  navigate(path: string): void;
}) {
  const { user, logout } = useAuth();
  const roles = user?.roles ?? [];
  const role = primaryRole(roles);
  const customer = role === "customer";
  const nav: { label: string; path: string; icon: string; roles: Role[] }[] = [
    {
      label: "Overview",
      path: "/",
      icon: "⌂",
      roles: ["customer", "administrator"],
    },
    {
      label: customer
        ? "My tickets"
        : "All tickets",
      path: "/tickets",
      icon: "▤",
      roles: ["customer", "administrator"],
    },
    { label: "New ticket", path: "/new", icon: "+", roles: ["customer"] },
    {
      label: "Agent assistant",
      path: "/assistant",
      icon: "✦",
      roles: ["administrator"],
    },
    {
      label: "Knowledge Q&A",
      path: "/knowledge-ask",
      icon: "?",
      roles: ["administrator"],
    },
    {
      label: "Knowledge management",
      path: "/knowledge",
      icon: "⌕",
      roles: ["administrator"],
    },
    {
      label: "Users",
      path: "/users",
      icon: "⊕",
      roles: ["administrator"],
    },
  ];
  return (
    <div className="app-shell">
      <aside className="sidebar">
        <Brand />
        <div className="workspace-label">WORKSPACE</div>
        <nav>
          {nav
            .filter(
              (item) =>
                roles.some((userRole) => item.roles.includes(userRole)) &&
                !(item.path === "/new" && role !== "customer"),
            )
            .map((item) => (
              <button
                key={item.path}
                className={page === item.path ? "nav-link active" : "nav-link"}
                aria-label={item.label}
                onClick={() => navigate(item.path)}
              >
                <span>{item.icon}</span>
                {item.label}
              </button>
            ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="help-card">
            <span className="help-icon">✦</span>
            <strong>Need a hand?</strong>
            <small>Your team is here to help.</small>
          </div>
          <button className="nav-link" onClick={() => void logout()}>
            <span>↪</span>Sign out
          </button>
        </div>
      </aside>
      <main className="main-area">
        <header className="topbar">
          <div className="crumb">
            Support workspace <span>/</span>{" "}
            <b>
              {page === "/"
                ? "Overview"
                : page === "/tickets"
                  ? customer
                    ? "My tickets"
                    : "All tickets"
                  : page === "/new"
                    ? "New ticket"
                    : page === "/assistant"
                      ? "Agent assistant"
                      : page === "/knowledge-ask"
                        ? "Knowledge Q&A"
                        : page === "/knowledge"
                          ? "Knowledge management"
                                : page === "/users"
                                  ? "User management"
                                  : "Ticket details"}
            </b>
          </div>
          <div className="user-menu">
            <div className="avatar">{user?.display_name.slice(0, 1).toUpperCase()}</div>
            <div>
              <b>{user?.display_name}</b>
              <small>
                {user?.roles
                  .filter((r) => r === "customer" || r === "administrator")
                  .map((r) => r.replaceAll("_", " "))
                  .join(", ")}
              </small>
            </div>
          </div>
        </header>
        <div className="content">
          {children}
          <footer>
            IntelliDesk <span>·</span> Support operations, made clearer
          </footer>
        </div>
      </main>
    </div>
  );
}
