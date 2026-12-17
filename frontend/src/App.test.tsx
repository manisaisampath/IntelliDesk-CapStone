import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, test, vi } from "vitest";
import App from "./App";
import type { AssignmentApproval, KnowledgeSource, Ticket, User } from "./types/api";
import { clearSessionTokens } from "./services/api";

const user = (roles: User["roles"] = ["customer"]): User => ({
  id: "user-1",
  email: "jordan@example.com",
  display_name: "Jordan Lee",
  is_active: true,
  roles,
});
const ticket: Ticket = {
  id: "ticket-uuid",
  ticket_number: 10001,
  customer_id: "user-1",
  assigned_agent_id: "agent-1",
  subject: "Cannot access billing",
  description: "The billing page shows an error.",
  category: "billing",
  priority: "high",
  status: "open",
  sentiment: null,
  created_at: "2026-01-01T10:00:00Z",
  updated_at: "2026-01-02T10:00:00Z",
  resolved_at: null,
  closed_at: null,
  messages: [
    {
      id: "m-public",
      ticket_id: "ticket-uuid",
      author_id: "agent-1",
      body: "We are looking into this.",
      visibility: "customer_visible",
      created_at: "2026-01-02T10:00:00Z",
      updated_at: "2026-01-02T10:00:00Z",
      edited_at: null,
    },
    {
      id: "m-private",
      ticket_id: "ticket-uuid",
      author_id: "agent-1",
      body: "Investigate service logs internally.",
      visibility: "internal",
      created_at: "2026-01-02T11:00:00Z",
      updated_at: "2026-01-02T11:00:00Z",
      edited_at: null,
    },
  ],
};
const uploadedSource: KnowledgeSource = {
  id: "source-1",
  title: "support-policy.txt",
  format: "txt",
  version: "1",
  status: "indexed",
  uploaded_by: "user-1",
  failure_reason: null,
  created_at: "2026-01-01T10:00:00Z",
  updated_at: "2026-01-01T10:00:00Z",
};
let roleList: User["roles"];
let listMode: "normal" | "empty" | "error";
let calls: { url: string; init?: RequestInit }[];
let createdTicket: Ticket | null;
let approvalList: AssignmentApproval[];
let knowledgeSources: KnowledgeSource[];
beforeEach(() => {
  vi.restoreAllMocks();
  clearSessionTokens();
  roleList = ["customer"];
  listMode = "normal";
  calls = [];
  createdTicket = null;
  approvalList = [];
  knowledgeSources = [];
  vi.spyOn(window, "confirm").mockReturnValue(true);
  window.history.replaceState({}, "", "/login");
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: RequestInfo | URL, init?: RequestInit) => {
      const url = String(input);
      calls.push({ url, init });
      const path = url.replace("http://localhost:8000/api/v1", "").split("?")[0];
      const method = init?.method || "GET";
      let result: unknown = {};
      if (path === "/auth/login")
        result = {
          access_token: "access",
          refresh_token: "refresh",
          token_type: "bearer",
          expires_in: 900,
        };
      else if (path === "/auth/me") result = user(roleList);
      else if (path === "/auth/register") result = user();
      else if (path === "/tickets" && method === "GET") {
        if (listMode === "empty") result = { items: [], total: 0, page: 1, page_size: 20 };
        else if (listMode === "error")
          return new Response(JSON.stringify({ detail: "Unavailable" }), { status: 500 });
        else result = { items: [ticket], total: 1, page: 1, page_size: 20 };
      } else if (path === "/tickets" && method === "POST") {
        const body = JSON.parse(String(init?.body));
        createdTicket = {
          ...ticket,
          id: "created-ticket",
          ticket_number: 10002,
          subject: body.subject,
          description: body.description,
          messages: [],
        };
        result = createdTicket;
      } else if (path === "/tickets/ticket-uuid" && method === "GET") result = ticket;
      else if (path === "/tickets/number/10001" && method === "GET") result = ticket;
      else if (path === "/tickets/created-ticket" && method === "GET") result = createdTicket;
      else if (path === "/tickets/ticket-uuid/audit") result = [];
      else if (path === "/tickets/ticket-uuid/ai/classify")
        result = {
          prediction_type: "classification",
          label: "billing",
          confidence: 0.9,
          model_version: "test-model",
          abstained: false,
          prediction_id: "prediction-1",
          review_status: "pending",
        };
      else if (path === "/tickets/ticket-uuid/ai/predictions/prediction-1/review")
        result = {
          prediction_id: "prediction-1",
          review_status: JSON.parse(String(init?.body)).review_status,
          value: "billing",
        };
      else if (path === "/tickets/ticket-uuid/ai/knowledge" || path === "/ai/knowledge/ask")
        result = {
          answer: "Use the approved support policy.",
          evidence_status: "supported",
          citations: [
            {
              source_id: "source-1",
              source_title: "Support policy",
              chunk_id: "chunk-1",
              quote: "Follow the approved support procedure.",
            },
          ],
        };
      else if (path === "/knowledge/sources" && method === "GET")
        result = {
          items: knowledgeSources,
          total: knowledgeSources.length,
          page: 1,
          page_size: 20,
        };
      else if (path === "/knowledge/sources" && method === "POST") result = uploadedSource;
      else if (path.startsWith("/knowledge/sources/source-1/")) {
        const status = path.endsWith("/activate")
          ? "active"
          : path.endsWith("/deactivate")
            ? "inactive"
            : "indexed";
        result = { ...uploadedSource, status, version: status === "indexed" ? "2" : "1" };
      } else if (path === "/approvals" && method === "GET") result = approvalList;
      else if (path === "/approvals/approval-1" && method === "GET")
        result = approvalList.find((item) => item.id === "approval-1") ?? {};
      else if (path === "/approvals/approval-1/approve")
        result = {
          ...approvalList.find((item) => item.id === "approval-1"),
          status: "approved",
          execution_result: "Assignment updated successfully",
        };
      else if (path === "/approvals/assignment" && method === "POST")
        result = {
          id: "approval-new",
          ticket_id: "ticket-uuid",
          ticket_number: 10001,
          ticket_subject: ticket.subject,
          proposer_id: "user-1",
          proposer_name: "Jordan Lee",
          current_assignee_id: "agent-1",
          proposed_assignee_id: "agent-2",
          reason: "Coverage request",
          status: "pending",
          reviewer_id: null,
          review_comment: null,
          execution_result: null,
          created_at: "2026-01-03T10:00:00Z",
          reviewed_at: null,
        };
      else if (path === "/agent/run") {
        const request = JSON.parse(String(init?.body)).request as string;
        result = request.toLowerCase().includes("knowledge")
          ? {
              response: "Approved knowledge search completed.",
              tool_activity: ["search_knowledge"],
              result: {
                answer: "Use the approved support policy.",
                citations: [
                  {
                    source_id: "source-1",
                    source_title: "Support policy",
                    chunk_id: "chunk-1",
                    quote: "Follow the approved support procedure.",
                  },
                ],
              },
            }
          : {
              response: "Controlled synthetic agent result",
              tool_activity: ["get_ticket"],
              result: { ticket_number: 10001 },
            };
      } else if (path.endsWith("/messages") && method === "GET")
        result = path.includes("created-ticket") ? createdTicket?.messages : ticket.messages;
      else if (path === "/tickets/ticket-uuid/messages" && method === "POST")
        result = {
          ...ticket.messages[0],
          body: JSON.parse(String(init?.body)).body,
          visibility: JSON.parse(String(init?.body)).visibility,
        };
      else if (
        path === "/tickets/ticket-uuid/status" ||
        (path === "/tickets/ticket-uuid" && method === "PATCH") ||
        path === "/tickets/ticket-uuid/assign"
      )
        result = ticket;
      return new Response(JSON.stringify(result), {
        status: 200,
        headers: { "Content-Type": "application/json" },
      });
    }),
  );
});
async function signIn(roles: User["roles"] = ["customer"]) {
  roleList = roles;
  render(<App />);
  fireEvent.change(screen.getByLabelText("Email address"), {
    target: { value: "jordan@example.com" },
  });
  fireEvent.change(screen.getByLabelText("Password"), { target: { value: "password123" } });
  fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
  const heading = roles.includes("administrator")
    ? /support operations, in focus/i
    : /your support, at a glance/i;
  await screen.findByRole("heading", { name: heading });
}
async function openTicket(role: User["roles"]) {
  await signIn(role);
  const queue = role.includes("administrator") ? "All tickets" : "My tickets";
  fireEvent.click(screen.getByRole("button", { name: new RegExp(queue) }));
  await screen.findByRole("heading", { name: queue });
  fireEvent.click(await screen.findByText(ticket.subject));
  await screen.findByRole("heading", { name: ticket.subject });
}

describe("IntelliDesk frontend", () => {
  test("renders the IntelliDesk product title", () => {
    render(<App />);
    const desktopBrand = document.querySelector(".auth-art .brand");
    expect(desktopBrand).not.toBeNull();
    expect(within(desktopBrand as HTMLElement).getByText("IntelliDesk")).toBeInTheDocument();
  });

  test("logs in and loads protected role workspace", async () => {
    await signIn(["administrator"]);
    expect(
      await screen.findByRole("heading", { name: /support operations, in focus/i }),
    ).toBeInTheDocument();
    expect(screen.getByText("Jordan Lee")).toBeInTheDocument();
  });

  test("registers a customer using the supported request fields", async () => {
    window.history.replaceState({}, "", "/register");
    render(<App />);
    fireEvent.change(screen.getByLabelText("Full name"), { target: { value: "Jordan Lee" } });
    fireEvent.change(screen.getByLabelText("Email address"), {
      target: { value: "jordan@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "password123" } });
    fireEvent.click(screen.getByRole("button", { name: "Create account" }));
    await screen.findByText("Account created. Sign in with your new customer account.");
    expect(
      JSON.parse(String(calls.find((call) => call.url.endsWith("/auth/register"))?.init?.body)),
    ).toEqual({ email: "jordan@example.com", password: "password123", display_name: "Jordan Lee" });
  });

  test("creates a ticket with only subject and description", async () => {
    await signIn();
    await screen.findByRole("heading", { name: /your support, at a glance/i });
    fireEvent.click(screen.getByRole("button", { name: /create a ticket/i }));
    fireEvent.change(screen.getByLabelText("Subject"), { target: { value: "Printer offline" } });
    fireEvent.change(screen.getByLabelText("Description"), {
      target: { value: "The office printer is unavailable." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Submit ticket" }));
    await screen.findByRole("heading", { name: "Printer offline" });
    expect(
      JSON.parse(
        String(
          calls.find((call) => call.url.endsWith("/tickets") && call.init?.method === "POST")?.init
            ?.body,
        ),
      ),
    ).toEqual({ subject: "Printer offline", description: "The office printer is unavailable." });
  });

  test("shows ticket details but never renders internal notes to customers", async () => {
    await openTicket(["customer"]);
    expect(await screen.findByText("We are looking into this.")).toBeInTheDocument();
    expect(screen.queryByText("Investigate service logs internally.")).not.toBeInTheDocument();
    expect(screen.getByText("billing")).toBeInTheDocument();
  });

  test("staff can add an internal note and change status and priority", async () => {
    await openTicket(["administrator"]);
    await screen.findByText("We are looking into this.");
    expect(screen.getByText("Investigate service logs internally.")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Message visibility"), {
      target: { value: "internal" },
    });
    fireEvent.change(screen.getByLabelText("Reply to conversation"), {
      target: { value: "Check the service logs." },
    });
    fireEvent.click(screen.getByRole("button", { name: "Send message" }));
    await waitFor(() =>
      expect(
        calls.some(
          (call) =>
            call.url.endsWith("/messages") &&
            call.init?.method === "POST" &&
            JSON.parse(String(call.init.body)).visibility === "internal",
        ),
      ).toBe(true),
    );
    fireEvent.change(screen.getByLabelText("Ticket status"), { target: { value: "in_progress" } });
    await waitFor(() => expect(calls.some((call) => call.url.endsWith("/status"))).toBe(true));
    await screen.findByLabelText("Ticket priority");
    fireEvent.change(screen.getByLabelText("Ticket priority"), { target: { value: "critical" } });
    await waitFor(() =>
      expect(
        calls.some((call) => call.url.endsWith("/ticket-uuid") && call.init?.method === "PATCH"),
      ).toBe(true),
    );
  });

  test("administrator can assign with an existing agent ID and search/filter tickets", async () => {
    await openTicket(["administrator"]);
    await screen.findByText("We are looking into this.");
    fireEvent.change(screen.getByPlaceholderText("Existing agent ID"), {
      target: { value: "agent-2" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Assign ticket" }));
    await waitFor(() =>
      expect(
        calls.some(
          (call) =>
            call.url.endsWith("/assign") &&
            JSON.parse(String(call.init?.body)).assignee_id === "agent-2",
        ),
      ).toBe(true),
    );
    fireEvent.click(screen.getByRole("button", { name: /back to tickets/i }));
    expect(await screen.findByRole("heading", { name: "All tickets" })).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Search tickets"), { target: { value: "billing" } });
    fireEvent.change(screen.getByLabelText("Filter by status"), { target: { value: "open" } });
    fireEvent.change(screen.getByLabelText("Filter by priority"), { target: { value: "high" } });
    await waitFor(() =>
      expect(
        calls.some(
          (call) =>
            call.url.includes("search=billing") &&
            call.url.includes("status=open") &&
            call.url.includes("priority=high"),
        ),
      ).toBe(true),
    );
  });

  test("shows loading, empty, and API error states", async () => {
    listMode = "empty";
    await signIn();
    expect(await screen.findByText("No tickets just yet")).toBeInTheDocument();
    cleanup();
    window.history.replaceState({}, "", "/login");
    listMode = "error";
    render(<App />);
    fireEvent.change(screen.getByLabelText("Email address"), {
      target: { value: "jordan@example.com" },
    });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "password123" } });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(/Unavailable/i);
  });

  test("assignment approvals navigation is hidden", async () => {
    await signIn(["administrator"]);
    expect(screen.queryByRole("button", { name: "Approvals" })).not.toBeInTheDocument();
  });

  test("administrator can reach knowledge management and ticket AI review", async () => {
    await openTicket(["administrator"]);
    expect(screen.getByRole("region", { name: "AI assistance" })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: "Analyze ticket" }));
    expect(await screen.findByText(/Category: billing/i)).toBeInTheDocument();
    expect(screen.getByText(/90%/)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Accept" }));
    await waitFor(() =>
      expect(
        calls.some(
          (call) =>
            call.url.endsWith("/ai/predictions/prediction-1/review") &&
            JSON.parse(String(call.init?.body)).review_status === "accepted",
        ),
      ).toBe(true),
    );

    fireEvent.click(screen.getByRole("button", { name: "Knowledge management" }));
    expect(
      await screen.findByRole("heading", { level: 1, name: "Knowledge sources" }),
    ).toBeInTheDocument();
  });

  test("administrator can upload and activate a knowledge source", async () => {
    await signIn(["administrator"]);
    fireEvent.click(screen.getByRole("button", { name: "Knowledge management" }));
    await screen.findByRole("heading", { level: 1, name: "Knowledge sources" });

    const file = new File(["Approved support procedure"], "support-policy.txt", {
      type: "text/plain",
    });
    fireEvent.change(screen.getByLabelText("Document"), { target: { files: [file] } });
    fireEvent.submit(screen.getByLabelText("Document").closest("form") as HTMLFormElement);
    expect(await screen.findByText("support-policy.txt")).toBeInTheDocument();

    const uploadCall = calls.find(
      (call) => call.url.endsWith("/knowledge/sources") && call.init?.method === "POST",
    );
    expect(uploadCall?.init?.body).toBeInstanceOf(FormData);
    expect(new Headers(uploadCall?.init?.headers).has("Content-Type")).toBe(false);

    fireEvent.click(screen.getByRole("button", { name: "Activate" }));
    expect(await screen.findByText("Active")).toBeInTheDocument();
    expect(calls.some((call) => call.url.endsWith("/knowledge/sources/source-1/activate"))).toBe(
      true,
    );
  });

  test("administrator loads existing knowledge sources from the API", async () => {
    knowledgeSources = [uploadedSource];
    await signIn(["administrator"]);
    fireEvent.click(screen.getByRole("button", { name: "Knowledge management" }));

    expect(await screen.findByText("support-policy.txt")).toBeInTheDocument();
    expect(
      calls.some(
        (call) =>
          call.url.endsWith("/knowledge/sources?page=1&page_size=20") &&
          (call.init?.method || "GET") === "GET",
      ),
    ).toBe(true);
  });

  test("support agent can ask approved knowledge from the assistant page", async () => {
    await signIn(["administrator"]);
    fireEvent.click(screen.getByRole("button", { name: "Knowledge Q&A" }));
    await screen.findByRole("heading", { name: "Knowledge assistant" });
    fireEvent.change(screen.getByLabelText("Question"), {
      target: { value: "What is the support policy?" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Ask knowledge" }));

    expect(await screen.findByText("Use the approved support policy.")).toBeInTheDocument();
    expect(screen.getByText("Support policy")).toBeInTheDocument();
    expect(
      calls.some(
        (call) =>
          call.url.endsWith("/ai/knowledge/ask") &&
          JSON.parse(String(call.init?.body)).question === "What is the support policy?",
      ),
    ).toBe(true);
  });

  test("agent assistant displays the MCP tool result and citations", async () => {
    await signIn(["administrator"]);
    fireEvent.click(screen.getByRole("button", { name: "Agent assistant" }));
    fireEvent.change(screen.getByLabelText("Request"), {
      target: { value: "Search approved knowledge" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Run approved tools" }));

    expect(await screen.findByText("Approved knowledge search completed.")).toBeInTheDocument();
    expect(screen.getByText("Follow the approved support procedure.")).toBeInTheDocument();
    expect(calls.some((call) => call.url.endsWith("/agent/run"))).toBe(true);
  });

  test("agent assistant resolves a public ticket number before running ticket tools", async () => {
    await signIn(["administrator"]);
    fireEvent.click(screen.getByRole("button", { name: "Agent assistant" }));
    fireEvent.change(
      screen.getByLabelText("Ticket number or ID (needed for ticket-specific tools)"),
      {
        target: { value: "10001" },
      },
    );
    fireEvent.change(screen.getByLabelText("Request"), {
      target: { value: "Retrieve ticket details and summarize the issue" },
    });
    fireEvent.click(screen.getByRole("button", { name: "Run approved tools" }));

    await screen.findByText("Controlled synthetic agent result");
    const lookupCall = calls.find((call) => call.url.endsWith("/tickets/number/10001"));
    const runCall = calls.find((call) => call.url.endsWith("/agent/run"));
    expect(lookupCall).toBeDefined();
    expect(JSON.parse(String(runCall?.init?.body)).ticket_id).toBe("ticket-uuid");
  });

  test("protected route offers sign-in when no in-memory session exists", async () => {
    window.history.replaceState({}, "", "/tickets");
    render(<App />);
    expect(
      await screen.findByRole("heading", { name: "Your workspace awaits" }),
    ).toBeInTheDocument();
  });
});
