import type {
  AuditEvent,
  Ticket,
  TicketFilters,
  TicketPage,
  User,
  Tokens,
  Message,
  Visibility,
  TicketStatus,
  TicketPriority,
  AIPrediction,
  TicketSummary,
  RAGAnswer,
  ResponseDraft,
  AssignmentApproval,
  AgentRunResponse,
  KnowledgeSource,
  KnowledgeSourcePage,
  PredictionReview,
} from "../types/api";

const BASE_URL = (import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1").replace(
  /\/$/,
  "",
);
let accessToken: string | null = null;
let refreshToken: string | null = null;
let refreshing: Promise<boolean> | null = null;
export const setSessionTokens = (tokens: Tokens | null) => {
  accessToken = tokens?.access_token ?? null;
  refreshToken = tokens?.refresh_token ?? null;
};
export const clearSessionTokens = () => setSessionTokens(null);
export const getRefreshToken = () => refreshToken;

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
    public detail?: unknown,
  ) {
    super(message);
    this.name = "ApiError";
  }
}
async function rotate(): Promise<boolean> {
  if (!refreshToken) return false;
  if (!refreshing)
    refreshing = fetch(`${BASE_URL}/auth/refresh`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh_token: refreshToken }),
    })
      .then(async (response) => {
        if (!response.ok) return false;
        const tokens = (await response.json()) as Tokens;
        setSessionTokens(tokens);
        return true;
      })
      .catch(() => false)
      .finally(() => {
        refreshing = null;
      });
  return refreshing;
}
async function request<T>(path: string, init: RequestInit = {}, retry = true): Promise<T> {
  const headers = new Headers(init.headers);
  if (init.body && !(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }
  if (accessToken) headers.set("Authorization", `Bearer ${accessToken}`);
  let response: Response;
  try {
    response = await fetch(`${BASE_URL}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(0, "Unable to reach the IntelliDesk API. Check the backend connection.");
  }
  if (response.status === 401 && retry && refreshToken && (await rotate()))
    return request<T>(path, init, false);
  if (response.status === 401 && (refreshToken || !retry)) {
    clearSessionTokens();
    window.dispatchEvent(new Event("intellidesk:session-expired"));
  }
  if (response.status === 204) return undefined as T;
  const body = (await response.json().catch(() => undefined)) as { detail?: unknown } | undefined;
  if (!response.ok) {
    const detail = body?.detail;
    const message =
      response.status === 401 && path !== "/auth/login"
        ? "Your session has expired. Please sign in again."
        : response.status === 403
          ? "You do not have permission to perform this action."
          : response.status === 404
            ? "The requested resource could not be found."
            : typeof detail === "string"
              ? detail
              : response.status === 422
                ? "Some submitted information is invalid."
                : "The request could not be completed.";
    throw new ApiError(response.status, message, detail);
  }
  return body as T;
}
const json = (method: string, data?: unknown): RequestInit => ({
  method,
  ...(data === undefined ? {} : { body: JSON.stringify(data) }),
});
export const authApi = {
  login: (email: string, password: string) =>
    request<Tokens>("/auth/login", json("POST", { email, password })),
  register: (email: string, password: string, display_name: string) =>
    request<User>("/auth/register", json("POST", { email, password, display_name })),
  me: () => request<User>("/auth/me"),
  logout: (token: string | null) =>
    request<void>("/auth/logout", json("POST", token ? { refresh_token: token } : {})),
};
export const ticketApi = {
  list: (filters: TicketFilters = {}) => {
    const params = new URLSearchParams();
    Object.entries(filters).forEach(([key, value]) => {
      if (value !== undefined && value !== "") params.set(key, String(value));
    });
    return request<TicketPage>(`/tickets${params.toString() ? `?${params.toString()}` : ""}`);
  },
  detail: (id: string) => request<Ticket>(`/tickets/${encodeURIComponent(id)}`),
  byNumber: (ticketNumber: string) =>
    request<Ticket>(`/tickets/number/${encodeURIComponent(ticketNumber)}`),
  messages: (id: string) => request<Message[]>(`/tickets/${encodeURIComponent(id)}/messages`),
  create: (subject: string, description: string) =>
    request<Ticket>("/tickets", json("POST", { subject, description })),
  message: (id: string, body: string, visibility: Visibility) =>
    request<Message>(
      `/tickets/${encodeURIComponent(id)}/messages`,
      json("POST", { body, visibility }),
    ),
  status: (id: string, status: TicketStatus, reason?: string) =>
    request<Ticket>(
      `/tickets/${encodeURIComponent(id)}/status`,
      json("POST", { status, ...(reason ? { reason } : {}) }),
    ),
  update: (
    id: string,
    data: { priority?: TicketPriority; subject?: string; description?: string; category?: string },
  ) => request<Ticket>(`/tickets/${encodeURIComponent(id)}`, json("PATCH", data)),
  assign: (id: string, assignee_id: string | null) =>
    request<Ticket>(`/tickets/${encodeURIComponent(id)}/assign`, json("POST", { assignee_id })),
  audit: (id: string) => request<AuditEvent[]>(`/tickets/${encodeURIComponent(id)}/audit`),
};
export const aiApi = {
  classify: (id: string) => request<AIPrediction>(`/tickets/${id}/ai/classify`, json("POST")),
  priority: (id: string) => request<AIPrediction>(`/tickets/${id}/ai/priority`, json("POST")),
  sentiment: (id: string) => request<AIPrediction>(`/tickets/${id}/ai/sentiment`, json("POST")),
  summary: (id: string) => request<TicketSummary>(`/tickets/${id}/ai/summary`, json("POST")),
  similar: (id: string) =>
    request<Array<{ ticket_id: string; relevance: number; summary: string }>>(
      `/tickets/${id}/ai/similar`,
    ),
  knowledge: (id: string, question: string) =>
    request<RAGAnswer>(`/tickets/${id}/ai/knowledge`, json("POST", { question })),
  askKnowledge: (question: string) =>
    request<RAGAnswer>("/ai/knowledge/ask", json("POST", { question })),
  draft: (id: string) => request<ResponseDraft>(`/tickets/${id}/ai/draft`, json("POST")),
  reviewPrediction: (
    ticketId: string,
    predictionId: string,
    review_status: PredictionReview["review_status"],
    value?: string,
  ) =>
    request<PredictionReview>(
      `/tickets/${encodeURIComponent(ticketId)}/ai/predictions/${encodeURIComponent(predictionId)}/review`,
      json("POST", { review_status, ...(value === undefined ? {} : { value }) }),
    ),
};

export const knowledgeApi = {
  list: (page = 1, page_size = 20) => {
    const params = new URLSearchParams({ page: String(page), page_size: String(page_size) });
    return request<KnowledgeSourcePage>(`/knowledge/sources?${params.toString()}`);
  },
  upload: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<KnowledgeSource>("/knowledge/sources", { method: "POST", body: form });
  },
  activate: (sourceId: string) =>
    request<KnowledgeSource>(
      `/knowledge/sources/${encodeURIComponent(sourceId)}/activate`,
      json("POST"),
    ),
  deactivate: (sourceId: string) =>
    request<KnowledgeSource>(
      `/knowledge/sources/${encodeURIComponent(sourceId)}/deactivate`,
      json("POST"),
    ),
  reindex: (sourceId: string) =>
    request<KnowledgeSource>(
      `/knowledge/sources/${encodeURIComponent(sourceId)}/reindex`,
      json("POST"),
    ),
};

export const approvalApi = {
  list: () => request<AssignmentApproval[]>("/approvals"),
  get: (id: string) => request<AssignmentApproval>(`/approvals/${encodeURIComponent(id)}`),
  propose: (ticket_id: string, proposed_assignee_id: string, reason: string) =>
    request<AssignmentApproval>(
      "/approvals/assignment",
      json("POST", { ticket_id, proposed_assignee_id, reason }),
    ),
  approve: (id: string, comment?: string) =>
    request<AssignmentApproval>(
      `/approvals/${encodeURIComponent(id)}/approve`,
      json("POST", { ...(comment ? { comment } : {}) }),
    ),
  reject: (id: string, comment?: string) =>
    request<AssignmentApproval>(
      `/approvals/${encodeURIComponent(id)}/reject`,
      json("POST", { ...(comment ? { comment } : {}) }),
    ),
};

export const agentApi = {
  run: (requestText: string, ticket_id?: string, proposed_assignee_id?: string) =>
    request<AgentRunResponse>(
      "/agent/run",
      json("POST", {
        request: requestText,
        ...(ticket_id ? { ticket_id } : {}),
        ...(proposed_assignee_id ? { proposed_assignee_id } : {}),
      }),
    ),
};

export const usersApi = {
  list: () => request<User[]>("/users"),
  create: (payload: { email: string; password: string; display_name: string; roles: string[] }) =>
    request<User>("/users", json("POST", payload)),
  updateRoles: (userId: string, roles: string[]) =>
    request<User>(`/users/${encodeURIComponent(userId)}/roles`, json("PATCH", { roles })),
};
