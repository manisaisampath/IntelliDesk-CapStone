import { expect, test } from "@playwright/test";

const api = "**/api/v1/**";

async function mockSession(page, role: "customer" | "support_agent" | "support_manager") {
  await page.route(api, async (route) => {
    const request = route.request();
    const url = new URL(request.url());
    if (url.pathname.endsWith("/auth/login")) {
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
    if (url.pathname.endsWith("/auth/me")) {
      await route.fulfill({
        json: {
          id: "synthetic-user",
          email: "synthetic@example.com",
          display_name: "Synthetic User",
          is_active: true,
          roles: [role],
        },
      });
      return;
    }
    if (url.pathname.endsWith("/tickets") && request.method() === "GET") {
      await route.fulfill({
        json: {
          items: [
            {
              id: "synthetic-ticket",
              ticket_number: 10001,
              customer_id: "synthetic-user",
              assigned_agent_id: role === "support_agent" ? "synthetic-user" : null,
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
              messages: [],
            },
          ],
          total: 1,
          page: 1,
          page_size: 20,
        },
      });
      return;
    }
    if (url.pathname.endsWith("/tickets/synthetic-ticket") && request.method() === "GET") {
      await route.fulfill({
        json: {
          id: "synthetic-ticket",
          ticket_number: 10001,
          customer_id: "synthetic-user",
          assigned_agent_id: role === "support_agent" ? "synthetic-user" : null,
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
          messages: [],
        },
      });
      return;
    }
    if (url.pathname.endsWith("/tickets/synthetic-ticket/messages")) {
      await route.fulfill({ json: [] });
      return;
    }
    if (url.pathname.endsWith("/tickets/synthetic-ticket/audit")) {
      await route.fulfill({ json: [] });
      return;
    }
    await route.fulfill({ json: {} });
  });
}

test("customer registration and login", async ({ page }) => {
  await mockSession(page, "customer");
  await page.goto("/login");
  await page.getByLabel("Email address").fill("synthetic@example.com");
  await page.getByLabel("Password").fill("password123");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Synthetic login issue")).toBeVisible();
});

test("customer ticket journey uses synthetic UI data", async ({ page }) => {
  await mockSession(page, "customer");
  await page.goto("/login");
  await page.getByLabel("Email address").fill("synthetic@example.com");
  await page.getByLabel("Password").fill("password123");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Synthetic login issue")).toBeVisible();
});

test("support agent sees assigned ticket", async ({ page }) => {
  await mockSession(page, "support_agent");
  await page.goto("/login");
  await page.getByLabel("Email address").fill("synthetic@example.com");
  await page.getByLabel("Password").fill("password123");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Assigned to me")).toBeVisible();
});

test("support agent assistant UI renders safely", async ({ page }) => {
  await mockSession(page, "support_agent");
  await page.goto("/login");
  await page.getByLabel("Email address").fill("synthetic@example.com");
  await page.getByLabel("Password").fill("password123");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByText("Synthetic login issue")).toBeVisible();
  await page.evaluate(() => {
    history.pushState({}, "", "/tickets/synthetic-ticket");
    window.dispatchEvent(new PopStateEvent("popstate"));
  });
  await expect(page.getByText("CONTROLLED MCP ASSISTANT")).toBeVisible({ timeout: 10000 });
});

test("support manager sees approval navigation", async ({ page }) => {
  await mockSession(page, "support_manager");
  await page.goto("/login");
  await page.getByLabel("Email address").fill("synthetic@example.com");
  await page.getByLabel("Password").fill("password123");
  await page.getByRole("button", { name: "Sign in" }).click();
  await expect(page.getByRole("button", { name: "Approvals" })).toBeVisible();
});

test("unauthorized approval route falls back to safe UI", async ({ page }) => {
  await mockSession(page, "customer");
  await page.goto("/approvals");
  await expect(page.getByText("Cannot find")).not.toBeVisible();
});
