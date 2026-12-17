import { useEffect, useState } from "react";
import { AuthProvider, useAuth } from "./contexts/AuthContext";
import { AppLayout } from "./layouts/AppLayout";
import { AuthPage } from "./pages/AuthPage";
import { CreateTicketPage } from "./pages/CreateTicketPage";
import { HomePage } from "./pages/HomePage";
import { TicketDetailPage } from "./pages/TicketDetailPage";
import { TicketsPage } from "./pages/TicketsPage";
import { KnowledgeAskPage } from "./pages/KnowledgeAskPage";
import { KnowledgeManagementPage } from "./pages/KnowledgeManagementPage";
import { UsersPage } from "./pages/UsersPage";
import { AgentAssistant } from "./components/AgentAssistant";
import { ProtectedRoute } from "./routes/ProtectedRoute";
import { ticketApi } from "./services/api";
import type { Ticket } from "./types/api";
import { Loading } from "./components/Feedback";
import { primaryRole } from "./utils/roles";
import "./styles.css";

function Router() {
  const { user, loading } = useAuth();
  const [path, setPath] = useState(window.location.pathname);
  const [homeTickets, setHomeTickets] = useState<Ticket[]>([]);
  const [homeError, setHomeError] = useState("");
  const [homeLoading, setHomeLoading] = useState(false);
  function navigate(next: string) {
    window.history.pushState({}, "", next);
    setPath(next);
  }
  useEffect(() => {
    const back = () => setPath(window.location.pathname);
    window.addEventListener("popstate", back);
    return () => window.removeEventListener("popstate", back);
  }, []);
  useEffect(() => {
    const canViewOverview = user?.roles.some((role) =>
      ["customer", "administrator"].includes(role),
    );
    if (user && path === "/" && canViewOverview) {
      let active = true;
      setHomeLoading(true);
      setHomeError("");
      ticketApi
        .list({
          page: 1,
          page_size: 20,
          sort_by: "updated_at",
          sort_order: "desc",
          ...(user.roles.includes("support_agent") && !user.roles.includes("support_manager")
            ? { assigned_to_me: true }
            : {}),
        })
        .then((data) => {
          if (!active) return;
          if (!Array.isArray(data?.items))
            throw new Error("The ticket service returned an invalid ticket list.");
          setHomeTickets(data.items);
        })
        .catch((error) => {
          if (active) {
            setHomeTickets([]);
            setHomeError(error instanceof Error ? error.message : "Could not load overview.");
          }
        })
        .finally(() => {
          if (active) setHomeLoading(false);
        });
      return () => {
        active = false;
      };
    }
  }, [user, path]);
  if (loading) return <Loading />;
  if (path === "/login" || path === "/register")
    return (
      <AuthPage register={path === "/register"} navigate={navigate} onDone={() => navigate("/")} />
    );
  if (!user)
    return (
      <ProtectedRoute>
        <div />
      </ProtectedRoute>
    );
  const role = primaryRole(user.roles);
  const hasAdminRole = user.roles.includes("administrator");
  const hasSupportRole = hasAdminRole;
  const canViewTickets = user.roles.some((item) =>
    ["customer", "administrator"].includes(item),
  );
  const ticketMatch = path.match(/^\/tickets\/([^/]+)$/);
  const content =
    !canViewTickets ? (
      <AccessDeniedPage />
    ) : ticketMatch && canViewTickets ? (
      <TicketDetailPage
        id={decodeURIComponent(ticketMatch[1])}
        role={role}
        userId={user.id}
        back={() => navigate("/tickets")}
      />
    ) : path === "/new" && role === "customer" ? (
      <CreateTicketPage
        back={() => navigate("/")}
        onCreated={(id) => navigate(`/tickets/${encodeURIComponent(id)}`)}
      />
    ) : path === "/tickets" && canViewTickets ? (
      <TicketsPage
        role={role}
        onOpen={(ticket) => navigate(`/tickets/${encodeURIComponent(ticket.id)}`)}
      />
    ) : path === "/assistant" && hasSupportRole ? (
      <section className="page-section">
        <div className="page-heading">
          <div>
            <div className="eyebrow">CONTROLLED MCP TOOLS</div>
            <h1>Agent assistant</h1>
            <p>Run a request through the existing allowlisted support tools.</p>
          </div>
        </div>
        <AgentAssistant />
      </section>
    ) : path === "/knowledge-ask" && hasSupportRole ? (
      <KnowledgeAskPage />
    ) : path === "/knowledge" && hasAdminRole ? (
      <KnowledgeManagementPage />
    ) : path === "/users" && hasAdminRole ? (
      <UsersPage />
    ) : role === "evaluator" ? (
      <FutureRolePage role={role} />
    ) : ticketMatch ||
      path === "/tickets" ||
      path === "/new" ||
      path === "/assistant" ||
      path === "/knowledge-ask" ||
      path === "/knowledge" ||
      path === "/users" ? (
      <AccessDeniedPage />
    ) : path === "/" ? (
      <HomePage
        tickets={homeTickets}
        role={role}
        loading={homeLoading}
        error={homeError}
        navigate={navigate}
        onOpen={(ticket) => navigate(`/tickets/${encodeURIComponent(ticket.id)}`)}
      />
    ) : (
      <TicketsPage
        role={role}
        onOpen={(ticket) => navigate(`/tickets/${encodeURIComponent(ticket.id)}`)}
      />
    );
  if (!user && path !== "/login" && path !== "/register") {
    return <AuthPage register={false} navigate={navigate} onDone={() => navigate(path)} />;
  }

  return (
    <AppLayout page={ticketMatch ? "/detail" : path} navigate={navigate}>
      <ProtectedRoute>{content}</ProtectedRoute>
    </AppLayout>
  );
}
function FutureRolePage({ role }: { role: string }) {
  return (
    <section className="future-card">
      <div className="future-symbol">✦</div>
      <div className="eyebrow">{role.toUpperCase().replaceAll("_", " ")} WORKSPACE</div>
      <h1>Your workspace is ready for a later phase.</h1>
      <p>
        No evaluation or observability API is currently exposed by the backend, so this workspace
        does not show fabricated metrics.
      </p>
      <span className="future-pill">{role.replaceAll("_", " ")} workspace</span>
    </section>
  );
}

function AccessDeniedPage() {
  return (
    <section className="future-card" role="alert">
      <h1>This workspace is not available for your role.</h1>
      <p>
        The backend permissions are unchanged. Sign in with an account authorized for this area.
      </p>
    </section>
  );
}
function App() {
  return (
    <AuthProvider>
      <Router />
    </AuthProvider>
  );
}
export default App;
