import { expect, test, type Page } from "@playwright/test";

const api = "**/api/v1/**";
type TestRole = "customer" | "administrator" | "support_agent" | "support_manager";

const ticket = {
  id: "synthetic-ticket",
  ticket_number: 10001,
  customer_id: "synthetic-customer",
  assigned_agent_id: null,
  subject: "Synthetic login issue",
  description: "Synthetic customer cannot sign in.",
  category: "account_access",
  priority: "medium",
  status: "open",
  sentiment: null,
  created_at: "2026-01-01T00:00:00Z",
  updated_at: "2026-01-01T00:00:00Z",
  resolved_at: null,
  closed_at: null,
};

async function mockSession(page: Page, role: TestRole) {
  await page.route(api, async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    const pathname = url.pathname;

    if (pathname.endsWith("/auth/login")) {
      await route.fulfill({
        json: {
          access_token: "synthetic-access",
          refresh_token: "synthetic-refresh",
          token_type: "bearer",
          expires_in: 900,
        },
      });
      return;
    }
    if (pathname.endsWith("/auth/register")) {
      await route.fulfill({
        json: {
          id: "synthetic-customer",
          email: "synthetic@example.com",
          display_name: "Synthetic Customer",
          is_active: true,
          roles: ["customer"],
        },
      });
      return;
    }
    if (pathname.endsWith("/auth/me")) {
      await route.fulfill({
        json: {
          id: role === "customer" ? "synthetic-customer" : "synthetic-user",
          email: "synthetic@example.com",
          display_name: "Synthetic User",
          is_active: true,
          roles: [role],
        },
      });
      return;
    }
    if (pathname.endsWith("/knowledge/sources") && request.method() === "GET") {
      await route.fulfill({
        json: {
          items: [
            {
              id: "synthetic-source",
              title: "Synthetic support policy",
              format: "txt",
              version: "1",
              status: "active",
              uploaded_by: "synthetic-user",
              failure_reason: null,
              created_at: "2026-01-01T00:00:00Z",
              updated_at: "2026-01-01T00:00:00Z",
            },
          ],
          total: 1,
          page: 1,
          page_size: 20,
        },
      });
      return;
    }
    if (pathname.endsWith("/agent/run") && request.method() === "POST") {
      await route.fulfill({
        json: {
          response: "Synthetic approved tool result.",
          tool_activity: ["search_approved_knowledge"],
          result: {
            answer: "Use the synthetic approved support procedure.",
            citations: [
              {
                source_id: "synthetic-source",
                source_title: "Synthetic support policy",
                chunk_id: "synthetic-chunk",
                quote: "Follow the synthetic procedure.",
              },
            ],
          },
        },
      });
      return;
    }
    if (pathname.endsWith("/tickets/synthetic-ticket/status")) {
      await route.fulfill({ json: { ...ticket, status: "in_progress" } });
      return;
    }
    if (pathname.endsWith("/tickets/synthetic-ticket/assign")) {
      await route.fulfill({ json: { ...ticket, assigned_agent_id: "synthetic-assignee" } });
      return;
    }
    if (pathname.endsWith("/tickets/synthetic-ticket") && request.method() === "PATCH") {
      await route.fulfill({ json: { ...ticket, priority: "high" } });
      return;
    }
    if (pathname.endsWith("/tickets/synthetic-ticket/messages")) {
      await route.fulfill({ json: [] });
      return;
    }
    if (pathname.endsWith("/tickets/synthetic-ticket/audit")) {
      await route.fulfill({ json: [] });
      return;
    }
    if (pathname.endsWith("/tickets/synthetic-ticket") && request.method() === "GET") {
      await route.fulfill({ json: ticket });
      return;
    }
    if (pathname.endsWith("/tickets") && request.method() === "GET") {
      await route.fulfill({
        json: {
          items: [ticket],
          total: 1,
          page: 1,
          page_size: url.searchParams.get("page_size")
            ? Number(url.searchParams.get("page_size"))
            : 20,
        },
      });
      return;
    }
    if (pathname.endsWith("/tickets") && request.method() === "POST") {
      await route.fulfill({ json: ticket });
      return;
    }
    await route.fulfill({ json: {} });
  });
}

async function login(page: Page) {
  await page.goto("/login");
  await page.getByLabel("Email address").fill("synthetic@example.com");
  await page.getByLabel("Password").fill("password123");
  await page.getByRole("button", { name: "Sign in" }).click();
}

async function navigate(page: Page, path: string) {
  await page.evaluate((nextPath) => {
    history.pushState({}, "", nextPath);
    window.dispatchEvent(new PopStateEvent("popstate"));
  }, path);
}

test("customer registration and login", async ({ page }) => {
  await mockSession(page, "customer");
  await page.goto("/register");
  await page.getByLabel("Full name").fill("Synthetic Customer");
  await page.getByLabel("Email address").fill("synthetic@example.com");
  await page.getByLabel("Password").fill("password123");
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(
    page.getByText("Account created. Sign in with your new customer account."),
  ).toBeVisible();

  await login(page);
  await expect(page.getByRole("heading", { name: "Your support, at a glance." })).toBeVisible();
  await expect(page.getByText("Synthetic login issue")).toBeVisible();
});

test("customer ticket journey uses synthetic UI data", async ({ page }) => {
  await mockSession(page, "customer");
  await login(page);
  await expect(page.getByText("Synthetic login issue")).toBeVisible();
  await page.getByRole("button", { name: "＋ Create a ticket" }).click();
  await expect(page.getByRole("heading", { name: "Tell us what’s going on." })).toBeVisible();
  await page.getByLabel("Subject").fill("Synthetic login issue");
  await page.getByLabel("Description").fill("Synthetic customer cannot sign in.");
  await page.getByRole("button", { name: "Submit ticket" }).click();
  await expect(page.getByRole("heading", { name: "Synthetic login issue" })).toBeVisible();
});

test("Administrator can log in and access the dashboard", async ({ page }) => {
  await mockSession(page, "administrator");
  await login(page);
  await expect(page.getByRole("heading", { name: "Support operations, in focus." })).toBeVisible();
  await expect(page.getByRole("button", { name: "All tickets" })).toBeVisible();
});

test("Administrator can access Agent Assistant", async ({ page }) => {
  await mockSession(page, "administrator");
  await login(page);
  await page.getByRole("button", { name: "Agent assistant" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Agent assistant" })).toBeVisible();
  await expect(page.getByText("CONTROLLED MCP ASSISTANT")).toBeVisible();
  await expect(page.getByText(/Requests route only to approved tools/)).toBeVisible();
});

test("Agent Assistant displays approved tools and renders mocked results safely", async ({
  page,
}) => {
  await mockSession(page, "administrator");
  await login(page);
  await page.getByRole("button", { name: "Agent assistant" }).click();
  await expect(page.getByText(/policy.*knowledge.*similar.*draft/i)).toBeVisible();
  await page.getByLabel("Request").fill("Search approved knowledge");
  await page.getByRole("button", { name: "Run approved tools" }).click();
  await expect(page.getByText("Synthetic approved tool result.")).toBeVisible();
  await expect(page.getByText("Tool used: search_approved_knowledge")).toBeVisible();
  await expect(
    page.getByText("Use the synthetic approved support procedure.", { exact: true }),
  ).toBeVisible();
});

test("Administrator can access Knowledge Management", async ({ page }) => {
  await mockSession(page, "administrator");
  await login(page);
  await page.getByRole("button", { name: "Knowledge management" }).click();
  await expect(page.getByRole("heading", { level: 1, name: "Knowledge sources" })).toBeVisible();
  await expect(page.getByText("Synthetic support policy")).toBeVisible();
  await expect(page.getByText("Upload a source")).toBeVisible();
});

test("Administrator can manage tickets and use direct assignment controls", async ({ page }) => {
  await mockSession(page, "administrator");
  await login(page);
  await page.getByRole("button", { name: "All tickets" }).click();
  await expect(page.getByRole("heading", { name: "All tickets" })).toBeVisible();
  await page.getByText("Synthetic login issue").click();
  await expect(page.getByRole("heading", { name: "Synthetic login issue" })).toBeVisible();
  await page.getByLabel("Ticket status").selectOption("in_progress");
  await page.getByLabel("Ticket priority").selectOption("high");

  page.once("dialog", (dialog) => dialog.accept());
  await page.getByPlaceholder("Existing agent ID").fill("synthetic-assignee");
  await page.getByRole("button", { name: "Assign ticket" }).click();
  await expect(page.getByPlaceholder("Existing agent ID")).toBeVisible();
});

test("Customer does not see Administrator or staff navigation", async ({ page }) => {
  await mockSession(page, "customer");
  await login(page);
  for (const label of [
    "Users",
    "Knowledge management",
    "Knowledge Q&A",
    "Agent assistant",
    "Approvals",
  ]) {
    await expect(page.getByRole("button", { name: label })).toHaveCount(0);
  }
});

for (const role of ["support_agent", "support_manager"] as const) {
  test(`${role} cannot access protected staff workspaces`, async ({ page }) => {
    await mockSession(page, role);
    await login(page);
    await navigate(page, "/assistant");
    await expect(page.getByRole("alert")).toContainText(
      "This workspace is not available for your role.",
    );
  });
}

for (const role of ["customer", "administrator"] as const) {
  test(`${role} cannot see Approvals navigation or content`, async ({ page }) => {
    await mockSession(page, role);
    await login(page);
    await expect(page.getByRole("button", { name: "Approvals" })).toHaveCount(0);
    await navigate(page, "/approvals");
    await expect(page.getByRole("heading", { name: "Assignment approvals" })).toHaveCount(0);
    await expect(page.getByText(/Submit proposal|Ticket ID|Reason/i)).toHaveCount(0);
  });
}

test("Direct navigation to /approvals does not expose approval controls or content", async ({
  page,
}) => {
  await mockSession(page, "administrator");
  await login(page);
  await navigate(page, "/approvals");
  await expect(page.getByRole("heading", { name: "Assignment approvals" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Submit proposal" })).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Approve" })).toHaveCount(0);
  await expect(page.getByText(/Assignment approvals|Coverage request/i)).toHaveCount(0);
});
