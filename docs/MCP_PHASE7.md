# Phase 7 MCP and Approval Workflow

## MCP server

The separate server is [backend/mcp_server.py](/C:/IntelliDesk_Codex_Test/backend/mcp_server.py).
It uses the official Python MCP SDK `FastMCP` and exposes only five tools:

| Tool | Permission |
|---|---|
| `get_ticket` | Ticket owner, assigned support agent, support manager, or administrator |
| `search_knowledge` | Authenticated support staff |
| `find_similar_tickets` | Ticket owner or authorized support staff |
| `draft_response` | Ticket owner/authorized support staff according to ticket access |
| `propose_assignment_change` | Support agent, support manager, or administrator |

The server requires `MCP_INTERNAL_SERVICE_TOKEN`. Every tool call verifies the
internal token and actor ID through backend sessions. It does not accept SQL,
Python, filesystem, or arbitrary network operations.

Start from `backend/`:

```powershell
$env:MCP_INTERNAL_SERVICE_TOKEN = "<random-local-service-secret>"
..\.venv\Scripts\python.exe mcp_server.py
```

The server runs over MCP stdio. Configure the MCP client locally with this
command and environment; never expose the token to browser code or commit it.

## Approval lifecycle

1. An authorized support agent or manager proposes an assignment through
   `POST /api/v1/approvals/assignment`.
2. The backend validates the ticket and proposed support agent.
3. A `pending` `AssignmentApproval` record and audit event are created.
4. A support manager or administrator can list and review it.
5. The proposer cannot approve or reject their own proposal.
6. Approval revalidates the ticket and assignee, then updates assignment and
   audit data in one database transaction.
7. Rejection leaves assignment unchanged.
8. Repeated review of a terminal approval is a safe no-op.

## Agent endpoint

Authenticated support staff can call:

```text
POST /api/v1/agent/run
```

The deterministic offline router selects only the five approved tools. Provider
failures remain deterministic and cannot execute assignment changes directly.
The agent does not send customer replies or approve proposals.

## Security

- Authorization remains in FastAPI and backend services.
- Ticket text and retrieved knowledge are untrusted.
- Drafts remain editable and unsent.
- Secrets are redacted and not returned in MCP results.
- Assignment execution is transactional and idempotent.
