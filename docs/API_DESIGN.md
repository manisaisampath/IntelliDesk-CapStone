# IntelliDesk -- API Design

**Document:** `API_DESIGN.md`\
**Status:** Proposed design based on the approved project specification,
architecture, and database design\
**Project:** IntelliDesk -- AI-Powered Support Ticket Management and
Resolution Platform\
**Tracks:** FS11 + AI11

## 1. Purpose

This document defines the proposed REST API contract for IntelliDesk. It
describes endpoint groups, access rules, request and response shapes,
validation expectations, and error handling before implementation
begins.

The API is served by the FastAPI backend. The backend is the authority
for authentication, authorization, ticket state changes, database
writes, audit records, AI invocation, and MCP approval execution. The
frontend and AI engine must not bypass backend authorization.

This is a design contract, not implemented or tested API code. Exact
schemas may be refined during implementation, but changes must be
documented and kept consistent with the approved specification and
database design.

## 2. API conventions

-   Base path: `/api/v1`
-   Transport: HTTPS in deployed environments; local development may use
    HTTP.
-   Payload format: JSON, except document upload endpoints which use
    multipart form data.
-   Authentication: bearer JWT access token.
-   Identifiers: UUID strings unless explicitly described otherwise.
-   Timestamps: ISO 8601 UTC timestamps.
-   Pagination: `page` and `page_size` for ordinary list endpoints;
    cursor pagination may be introduced if scale requires it.
-   Sorting and filtering: explicit allowlisted query parameters only.
-   Content type: `application/json` for JSON requests and responses.
-   The server derives the acting user from the validated token. A
    client must not choose its own `actor_id`.
-   Every resource lookup must apply resource-level authorization, not
    just role checks.
-   AI outputs are suggestions. They do not automatically overwrite
    human-confirmed values or send customer messages.
-   API version changes that break clients require a versioned contract
    change.

### Common response conventions

Successful single-resource responses return the resource object. List
responses use a consistent envelope:

``` json
{
  "items": [],
  "page": 1,
  "page_size": 20,
  "total": 0
}
```

A successful create operation normally returns `201 Created`. A
successful read/update returns `200 OK`. A successful operation with no
response body may return `204 No Content`.

## 3. Authentication and authorization

### Roles

-   `customer`
-   `support_agent`
-   `support_manager`
-   `administrator`
-   `evaluator`

The backend resolves roles and permissions from trusted server-side
records. The UI may hide unavailable actions, but this is not an
authorization control.

### Authentication endpoints

  ------------------------------------------------------------------------
  Method            Endpoint           Purpose           Access
  ----------------- ------------------ ----------------- -----------------
  POST              `/auth/register`   Register a        Public; customer
                                       customer account  registration only

  POST              `/auth/login`      Authenticate and  Public
                                       issue tokens

  POST              `/auth/refresh`    Refresh access    Valid refresh
                                       token             token

  POST              `/auth/logout`     Revoke            Authenticated
                                        refresh session
                                        token

  GET               `/auth/me`         Return current    Authenticated
                                       user profile and
                                       roles
  ------------------------------------------------------------------------

Registration must not allow a user to self-assign agent, manager,
administrator, or evaluator roles. Privileged role assignment is an
administrator-controlled operation.

The approved permission baseline is: Support Managers may directly
assign/reassign tickets; Support Agents may propose MCP assignment
changes for authorized tickets; Support Managers approve or reject those
proposals; proposers cannot approve their own proposals; knowledge-source
administration is Administrator-only; Evaluators receive only approved
evaluation data and aggregate or appropriately sanitized operational
evidence.

### Authentication request examples

`POST /auth/register`

``` json
{
  "email": "customer@example.test",
  "password": "example-password",
  "display_name": "Sample Customer"
}
```

`POST /auth/login`

``` json
{
  "email": "customer@example.test",
  "password": "example-password"
}
```

Illustrative login response:

``` json
{
  "access_token": "<access-token>",
  "refresh_token": "<refresh-token-if-used>",
  "token_type": "bearer",
  "expires_in": 900
}
```

Tokens shown above are placeholders. Never log or persist plaintext
credentials or tokens.

## 4. Ticket endpoints

  ----------------------------------------------------------------------------------------
  Method            Endpoint                          Purpose            Access
  ----------------- --------------------------------- ------------------ -----------------
  POST              `/tickets`                        Create a ticket    Customer;
                                                                         permitted staff
                                                                         if required

  GET               `/tickets`                        List tickets       Role/resource
                                                      visible to caller  scoped

  GET               `/tickets/{ticket_id}`            Get ticket details Owner or
                                                                         authorized staff

  PATCH             `/tickets/{ticket_id}`            Update permitted   Owner for allowed
                                                      ticket fields      fields;
                                                                         authorized staff

  POST              `/tickets/{ticket_id}/assign`     Assign/reassign    Support Manager;
                                                       ticket directly    Administrator
                                                                          exception only

  POST              `/tickets/{ticket_id}/status`     Change ticket      Authorized user
                                                      status

  GET               `/tickets/{ticket_id}/audit`      Read ticket        Owner-safe view
                                                       audit view or authorized
                                                                         staff

  GET               `/tickets/{ticket_id}/messages`   List messages      Owner-safe or
                                                      visible to caller  authorized staff

  POST              `/tickets/{ticket_id}/messages`   Add                Depends on
                                                      customer-visible   visibility and
                                                      message or         role
                                                      internal note
  ----------------------------------------------------------------------------------------

### Ticket list query parameters

Initial supported filters: - `status` - `priority` - `category` -
`assigned_to_me` - `customer_id` (privileged roles only) - `search`
(subject/ticket number; safe parameterized search) - `page` -
`page_size` - `sort_by` (allowlisted fields only) - `sort_order` (`asc`
or `desc`)

The backend must ignore or reject filters that the caller is not
authorized to use. A customer must never obtain another customer's
tickets by supplying a different `customer_id`.

### Create ticket request

`POST /tickets`

``` json
{
  "subject": "Unable to access my account",
  "description": "The password reset process is not completing."
}
```

The backend derives `customer_id` from the authenticated identity. The
client cannot set `customer_id`, initial AI predictions, audit actor, or
privileged status fields.

Illustrative response:

``` json
{
  "id": "uuid",
  "ticket_number": 10001,
  "subject": "Unable to access my account",
  "description": "The password reset process is not completing.",
  "status": "open",
  "priority": "medium",
  "category": null,
  "sentiment": null,
  "assigned_agent_id": null,
  "created_at": "2026-12-16T00:00:00Z",
  "updated_at": "2026-12-16T00:00:00Z"
}
```

The sample values are illustrative only; ticket-number generation and
default priority remain implementation decisions.

### Update ticket request

`PATCH /tickets/{ticket_id}`

``` json
{
  "subject": "Updated subject"
}
```

Only explicitly permitted fields may be updated. Customer updates must
not allow changes to assignment, priority, status, internal metadata, or
another user's ownership.

### Assignment request

`POST /tickets/{ticket_id}/assign`

``` json
{
  "assignee_id": "uuid"
}
```

This endpoint is for a direct assignment by an authorized human under
the final permission policy. It is distinct from the MCP approval-gated
assignment workflow. If the policy requires approval for a particular
actor or context, the direct endpoint must reject that request and
require the approval flow.

### Status change request

`POST /tickets/{ticket_id}/status`

``` json
{
  "status": "in_progress",
  "reason": "Investigation started"
}
```

The backend validates the state transition against the lifecycle policy.
The client cannot set `resolved_at` or `closed_at` directly.

### Message request

`POST /tickets/{ticket_id}/messages`

Customer-visible message:

``` json
{
  "body": "I tried the reset link again.",
  "visibility": "customer_visible"
}
```

Internal note:

``` json
{
  "body": "Check identity-provider logs before responding.",
  "visibility": "internal"
}
```

Only authorized staff may create internal notes. Customer-facing message
queries must exclude internal notes at the backend query/repository
layer.

## 5. AI assistance endpoints

AI endpoints return typed, validated results. They must not silently
change the ticket's human-confirmed fields. Predictions are persisted
with model/version, confidence, and review/override outcome. Summaries,
response drafts, full RAG answers, and copied similar-ticket content are
returned to callers but are not persisted by default. The backend records
operation metadata and appropriate source/chunk references; agent/tool
runs record sanitized metadata, approval references, outcomes, latency,
and trace correlation without unrestricted raw prompts or sensitive tool
payloads.

  -------------------------------------------------------------------------------------------
  Method            Endpoint                              Purpose           Access
  ----------------- ------------------------------------- ----------------- -----------------
  POST              `/tickets/{ticket_id}/ai/classify`    Predict category  Authorized ticket
                                                                            staff

  POST              `/tickets/{ticket_id}/ai/priority`    Predict priority  Authorized ticket
                                                                            staff

  POST              `/tickets/{ticket_id}/ai/sentiment`   Predict sentiment Authorized ticket
                                                                            staff

  POST              `/tickets/{ticket_id}/ai/summary`     Generate          Authorized ticket
                                                          structured        staff
                                                          summary

  POST              `/tickets/{ticket_id}/ai/draft`       Generate editable Authorized ticket
                                                          response draft    staff

  POST              `/ai/knowledge/ask`                   Ask approved      Support Agent,
                                                          knowledge base    Manager, or
                                                                            Administrator

  GET               `/tickets/{ticket_id}/ai/similar`     Retrieve similar  Authorized ticket
                                                          resolved tickets  staff
  -------------------------------------------------------------------------------------------

### Prediction response shape

Illustrative classification response:

``` json
{
  "prediction_id": "uuid",
  "prediction_type": "classification",
  "predicted_value": "account_access",
  "confidence": 0.87,
  "is_low_confidence": false,
  "model_name": "configured-model",
  "model_version": "configured-version",
  "created_at": "2026-12-16T00:00:00Z"
}
```

The confidence value is illustrative, not an achieved result. If the
model is uncertain or returns an unsupported label, the API must return
a documented unknown/abstention result rather than inventing a category.

### Priority response

``` json
{
  "prediction_id": "uuid",
  "prediction_type": "priority",
  "predicted_value": "high",
  "confidence": 0.78,
  "is_low_confidence": false,
  "created_at": "2026-12-16T00:00:00Z"
}
```

### Sentiment response

``` json
{
  "prediction_id": "uuid",
  "prediction_type": "sentiment",
  "predicted_value": "negative",
  "confidence": 0.91,
  "is_low_confidence": false,
  "created_at": "2026-12-16T00:00:00Z"
}
```

Sentiment must remain distinct from priority. Negative sentiment does
not automatically imply high priority.

### Summary response

`POST /tickets/{ticket_id}/ai/summary`

``` json
{
  "issue": "The customer cannot access the account.",
  "impact": "The customer is blocked from using the service.",
  "timeline": [],
  "attempted_actions": [],
  "current_status": "Investigation pending",
  "open_questions": [],
  "next_step": "Verify the account recovery flow."
}
```

The summary must be grounded in the authorized ticket context. Missing
information should be represented as unknown or an empty list, not
fabricated.

### Draft response

`POST /tickets/{ticket_id}/ai/draft`

``` json
{
  "draft": "Thank you for reporting this. We are checking the account recovery issue.",
  "grounding_notes": [],
  "citations": [],
  "requires_human_review": true
}
```

A draft is never sent automatically. A separate user action and normal
message authorization are required to send a customer-visible reply.

### Knowledge question request

`POST /ai/knowledge/ask`

``` json
{
  "question": "What steps should an agent follow for an account access issue?",
  "ticket_id": "uuid"
}
```

`ticket_id` is optional if the question is not ticket-specific. The
backend verifies access if supplied.

Illustrative response:

``` json
{
  "answer": "Follow the approved account recovery procedure.",
  "evidence_status": "supported",
  "citations": [
    {
      "source_id": "uuid",
      "title": "Account Recovery Guide",
      "version": 1,
      "chunk_id": "uuid",
      "page_number": null,
      "section_title": "Recovery steps"
    }
  ],
  "abstained": false
}
```

If evidence is insufficient, return an explicit abstention, for example:

``` json
{
  "answer": "I could not find sufficient evidence in the approved knowledge sources.",
  "evidence_status": "insufficient",
  "citations": [],
  "abstained": true
}
```

Citation metadata must refer to active approved source versions. The
answer must not claim a citation supports content it does not contain.

### Similar-ticket response

`GET /tickets/{ticket_id}/ai/similar`

Illustrative response:

``` json
{
  "items": [
    {
      "ticket_id": "uuid",
      "ticket_number": 10002,
      "subject": "Account recovery link expired",
      "similarity_score": 0.84,
      "resolution_summary": "The recovery link was regenerated."
    }
  ]
}
```

Only tickets the requesting user is authorized to access may be
returned. Similarity scores must be clearly identified as ranking
scores, not probabilities.

## 6. Human review and AI override endpoints

  --------------------------------------------------------------------------------------------------------------------
  Method            Endpoint                                                       Purpose           Access
  ----------------- -------------------------------------------------------------- ----------------- -----------------
  POST              `/tickets/{ticket_id}/ai/predictions/{prediction_id}/review`   Accept or         Authorized staff
                                                                                   override an AI
                                                                                   prediction

  --------------------------------------------------------------------------------------------------------------------

Example request:

``` json
{
  "decision": "override",
  "reviewed_value": "billing",
  "reason": "The ticket concerns an invoice rather than account access."
}
```

Example response:

``` json
{
  "prediction_id": "uuid",
  "decision": "override",
  "reviewed_value": "billing",
  "reviewed_by": "uuid",
  "reviewed_at": "2026-12-16T00:00:00Z"
}
```

The original prediction remains preserved. The backend validates the
reviewed value against the relevant label taxonomy and updates the
ticket's current operational field only when the caller is authorized.

## 7. Knowledge-source administration endpoints

  ----------------------------------------------------------------------------------------------------
  Method            Endpoint                                      Purpose            Access
  ----------------- --------------------------------------------- ------------------ -----------------
  GET               `/knowledge/sources`                          List source        Administrator
                                                                  metadata; accepts
                                                                  `page` and
                                                                  `page_size`

  POST              `/knowledge/sources`                          Upload Markdown,   Administrator
                                                                  PDF, or TXT        document

  POST              `/knowledge/sources/{source_id}/activate`     Activate an        Administrator
                                                                  indexed/approved   source

  POST              `/knowledge/sources/{source_id}/deactivate`   Remove source from Administrator
                                                                  retrieval          eligibility

  POST              `/knowledge/sources/{source_id}/reindex`      Reprocess a source Administrator
                                                                  version
  ----------------------------------------------------------------------------------------------------

The source-list endpoint returns a paginated `{items, total, page, page_size}`
response. Items include source metadata and timestamps, but omit document
content and content hashes. A source-detail `GET` endpoint is not exposed.

Upload requirements: - Accept only the approved initial formats:
Markdown, PDF, and TXT. - Validate file content, size, and parsing
outcome; do not trust filename extension alone. - Store source metadata
and version. - Do not make a source retrievable until ingestion and
approval are complete. - Treat document content as untrusted input. -
Record indexing failures without exposing secrets or internal provider
details.

## 8. MCP agent and approval endpoints

The MCP agent has a limited allowlist: 1. Authorized ticket retrieval
(read-only). 2. Approved knowledge search (read-only). 3. Authorized
similar-ticket search (read-only). 4. Response drafting (draft only;
never send). 5. Assignment change proposal (approval-gated).

The MCP server/tool layer is not an independent authorization authority.
Every tool call that accesses or changes application data must be
mediated by backend authorization and validation.

### MCP endpoint group

  -----------------------------------------------------------------------------------------------------------
  Method            Endpoint                                            Purpose             Access
  ----------------- --------------------------------------------------- ------------------- -----------------
  POST              `/agent/run`                                        Run a bounded agent Authorized
                                                                        task using allowed  support staff
                                                                        tools

  POST              `/mcp/assignment-proposals`                         Create              Authorized
                                                                        assignment-change   support
                                                                        proposal            staff/agent
                                                                                            workflow

  GET               `/mcp/assignment-proposals`                         List proposals      Authorized
                                                                        visible to caller   approver/staff

  GET               `/mcp/assignment-proposals/{proposal_id}`           Read proposal       Authorized staff
                                                                        details

  POST              `/mcp/assignment-proposals/{proposal_id}/approve`   Approve and execute Authorized
                                                                        assignment change   approver

  POST              `/mcp/assignment-proposals/{proposal_id}/reject`    Reject proposal     Authorized
                                                                                            approver
  -----------------------------------------------------------------------------------------------------------

### Assignment proposal request

`POST /mcp/assignment-proposals`

``` json
{
  "ticket_id": "uuid",
  "proposed_assignee_id": "uuid",
  "reason": "The proposed agent has the relevant support responsibility."
}
```

The server derives `proposed_by` from the authenticated user. Creating
the proposal must not update the ticket assignment.

Illustrative response:

``` json
{
  "id": "uuid",
  "ticket_id": "uuid",
  "action_type": "assignment_change",
  "previous_assignee_id": null,
  "proposed_assignee_id": "uuid",
  "status": "pending",
  "created_at": "2026-12-16T00:00:00Z"
}
```

### Approval request

`POST /mcp/assignment-proposals/{proposal_id}/approve`

``` json
{
  "decision_note": "Approved after checking team workload."
}
```

On approval, the backend must: - Authenticate and authorize the
approver. - Verify that the proposal is still pending. - Re-check ticket
and proposed-assignee validity. - Prevent self-approval if the final
policy requires separation of duties. - Use a transaction to update the
ticket assignment, mark the proposal executed, and write the audit
event. - Enforce idempotency to prevent duplicate execution. - Return
the actual execution result.

A rejected proposal must never execute. If execution fails, report
failure and preserve a consistent state; never return a false success.

### Rejection request

`POST /mcp/assignment-proposals/{proposal_id}/reject`

``` json
{
  "decision_note": "The proposed agent is not available for this queue."
}
```

The backend marks the proposal rejected and records the decision. The
ticket's assignee remains unchanged.

## 9. Audit and observability endpoints

  ----------------------------------------------------------------------------------------------------
  Method            Endpoint                       Purpose           Access
  ----------------- ------------------------------ ----------------- ---------------------------------
  GET               `/tickets/{ticket_id}/audit`   Read authorized   Authorized staff; customer-safe
                                                   ticket audit      subset if required
                                                   history

  GET               `/admin/audit-events`          Search            Administrator; restricted
                                                   administrative    evaluator access if approved
                                                   audit events

  GET               `/admin/ai-operations`         Inspect AI        Administrator/authorized
                                                   operation         evaluator
                                                   metadata

  GET               `/admin/metrics/summary`       Read aggregate    Manager/administrator/evaluator
                                                   operational       according to policy
                                                   metrics

  GET               `/health/live`                 Process liveness  Infrastructure

  GET               `/health/ready`                Readiness         Infrastructure
                                                   including
                                                   required
                                                   dependencies
  ----------------------------------------------------------------------------------------------------

Operational records may include operation type, model/prompt version,
status, latency, token counts, estimated cost, trace ID, and sanitized
error code. Avoid exposing raw prompts, completions, secrets, or private
ticket content in broad dashboard endpoints.

## 10. Error response contract

Use a consistent error shape:

``` json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "The request contains invalid fields.",
    "details": [
      {
        "field": "priority",
        "issue": "Unsupported value."
      }
    ],
    "request_id": "correlation-id"
  }
}
```

Messages must be safe for clients. Do not expose stack traces, SQL,
secret values, provider credentials, or internal infrastructure details.

### HTTP status guidance

  -----------------------------------------------------------------------
  Status                  Meaning                 Example
  ----------------------- ----------------------- -----------------------
  400                     Invalid request or      Unsupported status
                          invalid state           transition
                          transition

  401                     Missing, expired, or    Invalid access token
                          invalid authentication

  403                     Authenticated but not   Customer attempts to
                          permitted               add an internal note

  404                     Resource absent or      Ticket not visible to
                          intentionally concealed caller

  409                     Conflict with current   Stale approval proposal
                          resource state          or duplicate state
                                                  transition

  413                     Upload too large        Document exceeds
                                                  configured limit

  415                     Unsupported media type  Unsupported knowledge
                                                  document format

  422                     Request/schema          Invalid field type or
                          validation failure      enum

  429                     Rate limit exceeded     Too many AI requests

  500                     Unexpected internal     Unhandled backend error
                          failure

  502                     Upstream provider       LLM provider returned
                          failure                 an invalid response

  503                     Temporarily unavailable AI provider or required
                                                  dependency unavailable

  504                     Upstream timeout        AI operation exceeded
                                                  configured timeout
  -----------------------------------------------------------------------

The exact use of 400 versus 422 should be consistent across the
implementation. FastAPI validation defaults may be normalized to this
contract.

## 11. Validation, safety, and reliability requirements

-   Validate every request with typed Pydantic schemas.
-   Reject unknown or disallowed fields for sensitive operations where
    practical.
-   Enforce request-size and upload-size limits.
-   Parameterize database queries; never build SQL from untrusted
    strings.
-   Validate enums and cross-field constraints.
-   Enforce ticket ownership and role permissions on every resource
    endpoint.
-   Keep internal notes out of customer-facing responses.
-   Treat ticket text, uploaded documents, and retrieved passages as
    untrusted content for AI prompts.
-   Use allowlisted MCP tools and validate tool arguments server-side.
-   Require explicit approval for the MCP assignment-change action.
-   Apply timeouts, bounded retries, rate limits, and graceful fallback
    to AI operations.
-   Validate model output before storing or returning it.
-   Do not overwrite human-confirmed fields when AI calls fail or return
    malformed output.
-   Make state-changing endpoints idempotent where duplicate requests
    could cause harm.
-   Emit request IDs and trace correlation metadata without logging
    secrets.
-   Return explicit fallback/abstention states rather than fabricated
    results.

## 12. API testing requirements

The API test suite should include:

### Authentication and authorization

-   Successful and failed login.
-   Expired/invalid token rejection.
-   Customer cannot access another customer's ticket.
-   Customer cannot read internal notes.
-   Customer cannot assign tickets or change privileged fields.
-   Agent/manager/admin endpoints enforce the approved permission
    matrix.
-   Inactive users cannot authenticate or be assigned.

### Ticket lifecycle

-   Create, list, retrieve, update, assign, and status transition.
-   Invalid lifecycle transitions rejected.
-   Ticket ownership remains immutable through customer update
    endpoints.
-   Message visibility rules enforced by API responses.

### AI endpoints

-   Valid structured result accepted.
-   Malformed model output rejected or safely converted to a documented
    fallback.
-   Low-confidence/unknown predictions represented explicitly.
-   AI failure does not corrupt ticket state.
-   Human override preserves the original prediction.
-   RAG citations map to active approved source versions.
-   Insufficient evidence causes abstention.
-   Similar-ticket endpoint filters unauthorized records.

### MCP workflow

-   Only allowlisted tools can be invoked.
-   Unauthorized tool requests are rejected.
-   Assignment proposal does not immediately change the ticket.
-   Authorized approval executes exactly once.
-   Rejection never changes assignment.
-   Duplicate approval requests are idempotent.
-   Stale or invalid proposals cannot execute.
-   Audit events record proposal, decision, and execution outcome.

### Operational endpoints

-   Health liveness and readiness behave correctly.
-   Metrics and AI-operation views enforce access control.
-   Sensitive values are absent from error responses and logs.

## 13. Decisions to finalize before implementation

1.  Exact ticket category taxonomy and priority definitions.
2.  Pagination maximums and default page size.
3.  Search behavior and supported sort fields.
4.  Whether the API uses synchronous AI calls only or includes
    background jobs for ingestion/long-running tasks.
5.  Upload size limits and file storage approach.
6.  Rate limits and timeout values for each AI operation.
7.  Exact refresh-token lifetime, session limits, and signing/key-management configuration.
8.  Whether customer registration is open or administrator-provisioned.
9.  Whether customers receive any indication that a response draft was
    AI-assisted.
10. Exact aggregate metrics visible to managers and evaluators.

These decisions remain open in `DECISIONS.md` and may be recorded in
implementation configuration or a follow-up decision update. Do not
invent production values before deployment constraints are known.

## 14. Review checklist

-   [ ] Endpoint groups and access rules reviewed.
-   [ ] Ticket ownership and internal-note isolation confirmed.
-   [ ] AI response schemas and abstention behavior confirmed.
-   [ ] Human review/override contract confirmed.
-   [ ] Knowledge upload and source lifecycle confirmed.
-   [ ] MCP assignment proposal, approval, rejection, and idempotency
    confirmed.
-   [ ] Error response and HTTP status conventions confirmed.
-   [ ] Rate limits, timeouts, and background-job decisions documented.
-   [ ] API contract approved before endpoint implementation begins.

## 15. Baseline statement

This document is the API design baseline for IntelliDesk. It is based on
the approved project specification, architecture, and database design. The
Phase 3 implementation section below records the currently implemented
ticket routes; later contract changes should be reviewed and versioned.
## 16. Phase 3 implemented ticket API

The following ticket routes are implemented under `/api/v1`:

- `POST /tickets` creates a ticket for the authenticated user.
- `GET /tickets` lists resource-visible tickets with status, priority,
  category, assignee, customer, search, sorting, and bounded pagination
  filters.
- `GET /tickets/{ticket_id}` returns authorized ticket details and visible
  conversation history.
- `GET /tickets/number/{ticket_number}` retrieves an authorized ticket by
  human-readable number.
- `PATCH /tickets/{ticket_id}` updates permitted subject, description,
  category, or staff-controlled priority fields.
- `POST /tickets/{ticket_id}/assign` performs manager-controlled direct
  assignment or unassignment.
- `POST /tickets/{ticket_id}/status` applies an authorized lifecycle
  transition.
- `GET /tickets/{ticket_id}/messages` lists only messages visible to the
  authenticated user.
- `POST /tickets/{ticket_id}/messages` adds a customer-visible message or
  an authorized internal note.
- `GET /tickets/{ticket_id}/audit` is the canonical read-only audit route.

Customer queries are restricted to owned tickets and customer-visible
messages. Support agents are restricted to assigned tickets. Support
Managers and the documented Administrator exception can inspect permitted
queues; Evaluators receive no automatic ticket-content access.

The initial lifecycle transition matrix is:

`open -> in_progress -> waiting_for_customer -> resolved -> closed`

with permitted operational returns from `in_progress` to `open`, from
`waiting_for_customer` to `in_progress`, from `resolved` to `open` or
`closed`, and from `closed` to `open`. Customers may reopen their own
resolved or closed tickets; assigned agents may operate on their assigned
tickets; managers and the documented administrator exception may operate
within the matrix. Every important change creates an audit event.

## Phase 6 AI endpoints

Authorized support staff can request advisory results for accessible tickets:
`POST /tickets/{ticket_id}/ai/classify`, `/priority`, `/sentiment`, `/summary`,
`GET /tickets/{ticket_id}/ai/similar`, `POST /tickets/{ticket_id}/ai/knowledge`,
`POST /tickets/{ticket_id}/ai/draft`, and prediction review at
`POST /tickets/{ticket_id}/ai/predictions/{prediction_id}/review`. Predictions
are reviewable metadata and never overwrite human ticket fields. Drafts are
editable and never sent automatically. Knowledge answers cite only active,
administrator-approved sources or abstain.

Administrators list sources with `GET /knowledge/sources` and manage them with
`POST /knowledge/sources` and the activate or deactivate endpoints. Markdown
and UTF-8 TXT indexing are supported; PDF indexing requires the optional Phase 6
parser dependency. Reindexing rebuilds retained source content with a new
version. Vector retrieval is used when
MiniLM and ChromaDB are available, with a deterministic fallback otherwise.

## Phase 7 assignment approval endpoints

Assignment proposals and reviews are exposed through:

- `POST /api/v1/approvals/assignment`
- `GET /api/v1/approvals`
- `GET /api/v1/approvals/{approval_id}`
- `POST /api/v1/approvals/{approval_id}/approve`
- `POST /api/v1/approvals/{approval_id}/reject`

Only support agents, managers, and administrators may create proposals.
Approval and rejection require a manager or administrator. The proposer cannot
review their own request. Terminal approvals are idempotent and repeated review
does not execute assignment changes twice.
