# IntelliDesk -- Phase 0 Decision Record

**Document:** `DECISIONS.md`\
**Status:** Approved working baseline\
**Project:** IntelliDesk -- AI-Powered Support Ticket Management and
Resolution Platform\
**Scope:** Phase 0 decisions required before repository foundation and
feature implementation

## 1. Purpose

This document records the decisions adopted after reviewing the
IntelliDesk readiness report. It supplements the approved project
specification, architecture, database design, API design, and
development plan.

If a decision here conflicts with an earlier design document, this
decision record is the current Phase 0 clarification for the specific
topic. The affected design documents should be updated consistently
before the relevant feature is implemented.

### Approved database technology

- Use SQLite as the application database for the local/pilot deployment.
- Use SQLAlchemy 2.x asynchronous support with `aiosqlite`.
- Use Alembic for reproducible database migrations.
- Use the local connection URL `sqlite+aiosqlite:///./data/intellidesk.db`.
- Exclude the local SQLite database file from Git.
- Preserve all required transactional, authorization, audit, and
  persistence behavior; SQLite compatibility alternatives must be
  documented rather than silently removing functionality.

## 2. Canonical roles

Use these role identifiers consistently in the database, backend, API,
frontend, tests, and documentation:

-   `customer`
-   `support_agent`
-   `support_manager`
-   `administrator`
-   `evaluator`

Do not introduce a separate `knowledge_manager` role in the MVP.
Knowledge-source administration is initially an Administrator
responsibility.

A user may have multiple roles only if explicitly granted by an
Administrator. The backend must resolve permissions from trusted role
records; the frontend must not be treated as an authorization authority.

## 3. Initial permission baseline

  -----------------------------------------------------------------------------------------------------------
  Capability                   Customer      Support        Support Manager    Administrator        Evaluator
                                               Agent
  ------------------------ ------------ ------------ ---------------------- ---------------- ----------------
  Create own ticket                 Yes   No, unless  No, unless separately   Administrative               No
                                          separately              permitted     support only
                                           permitted

  Read own ticket                   Yes      Only if Yes, within authorized  As required for     No automatic
                                          authorized                  scope   administration   ticket-content
                                             for the                                                   access
                                              ticket

  Read assigned/permitted            No          Yes                    Yes  As required for               No
  queue                                                                       administration

  Add customer-visible       Own ticket   Authorized      Authorized ticket  As required for               No
  message                                     ticket                          administration

  Add internal note                  No   Authorized      Authorized ticket  As required for               No
                                              ticket                          administration

  Change ticket status          Limited   Authorized      Authorized ticket   Administrative               No
                               customer       ticket                          exception only
                           reopen where
                                allowed

  Directly assign/reassign           No        No by                    Yes   Administrative               No
  ticket                                     default                          exception only

  Propose MCP assignment             No  Yes, for an                    Yes    No by default               No
  change                                  authorized
                                              ticket

  Approve/reject MCP                 No           No        Yes, subject to    No by default               No
  assignment proposal                                  separation-of-duties
                                                                       rule

  Manage knowledge sources           No           No      No in initial MVP              Yes               No

  Manage users and roles             No           No                     No              Yes               No

  View approved aggregate            No           No    Limited operational              Yes              Yes
  evaluation/operational                                              views
  evidence

  View raw prompts or                No           No          No by default    No by default               No
  unrestricted ticket
  content
  -----------------------------------------------------------------------------------------------------------

Important: - Every operation also requires resource-level
authorization. - A role alone does not grant access to every ticket. -
Administrator access to ticket content is not unrestricted by default;
any exceptional support access must be explicit and audited. - Evaluator
access is limited to approved evaluation data and aggregate or
appropriately sanitized operational evidence. - Customer ticket creation
is the initial supported customer workflow. - Any exception must be
documented and tested before implementation.

## 4. Assignment and MCP approval

-   Support Managers may directly assign or reassign tickets through the
    normal human workflow.
-   Support Agents may create an MCP assignment-change proposal for a
    ticket they are authorized to access.
-   Support Managers are the approvers for MCP assignment-change
    proposals.
-   The proposer cannot approve their own proposal.
-   Creating a proposal must not change the ticket's current assignee.
-   A rejected proposal must never execute.
-   Approval execution must re-check permissions, ticket state, and
    proposed-assignee validity.
-   The assignment update, proposal execution state, and audit event
    must be committed transactionally.
-   Idempotency protection must prevent duplicate execution.
-   The backend is the only authority that can execute the assignment
    change.

## 5. Authentication lifecycle

-   Use JWT bearer access tokens.
-   Access tokens should be short-lived; the initial implementation
    target is 15 minutes, configurable through environment settings.
-   Use refresh tokens to maintain a user session.
-   Store only a secure hash of each refresh token in the database;
    never store the plaintext refresh token.
-   Support refresh-token rotation.
-   Revoke the active refresh session on logout.
-   Provide a way to revoke sessions when a user is deactivated or
    credentials are reset.
-   Validate user active status and token/session validity on protected
    operations according to the chosen implementation.
-   Do not store passwords or tokens in plaintext.
-   Registration, if enabled, creates only a `customer` account.
    Privileged roles are assigned by an Administrator.

The exact cryptographic library, hash parameters, signing algorithm, and
key-management approach must be selected during implementation and
documented securely.

## 6. API audit route

Use the following canonical endpoint:

`GET /api/v1/tickets/{ticket_id}/audit`

Do not implement a separate `/history` endpoint for the same audit
resource in the MVP. If a customer-safe activity timeline is later
needed, define it as a separate response with an explicit
customer-visible event allowlist.

All endpoint paths in `API_DESIGN.md` are relative to the `/api/v1` base
path unless the document explicitly states otherwise.

## 7. AI artifact persistence

Use the following persistence baseline:

-   **Predictions:** Persist classification, priority, and sentiment
    prediction records, including model/version, confidence where
    available, and human review/override outcome.
-   **Summaries:** Return structured summaries to the caller. Do not
    persist raw summary text by default. Persist operation metadata and
    a reference/version only if a later approved requirement needs
    reproducibility or history.
-   **Response drafts:** Return editable drafts to the caller. Do not
    automatically send or persist draft text by default. The user must
    submit a normal authorized message to send a reply.
-   **RAG answers:** Return answer, evidence status, and citation
    metadata. Do not persist full answer text by default. Record
    operation metadata and source/chunk references needed for
    observability where appropriate.
-   **Similar-ticket results:** Return authorized recommendations.
    Persist aggregate operation metadata, not copied ticket content.
-   **Agent runs and tool calls:** Record operation status, tool name,
    sanitized arguments/metadata, approval reference, outcome, latency,
    and trace correlation where appropriate. Do not store unrestricted
    raw prompts or sensitive tool payloads by default.
-   **Evaluation artifacts:** Store versioned benchmark inputs/labels
    and evaluation results in the evaluation workspace or approved
    artifact store. Use public or synthetic data only.

Any future persistence of full prompts, completions, summaries, drafts,
or ticket excerpts requires a documented purpose, access policy,
retention rule, and privacy review.

## 8. Knowledge-source lifecycle

Initial supported formats: - Markdown - PDF - TXT

Lifecycle: 1. Administrator uploads a document. 2. The backend validates
file size, actual content type, and supported format. 3. The source is
recorded with status `pending`. 4. The ingestion process extracts text,
chunks it, and indexes it. 5. The system records ingestion/indexing
success or failure. 6. An Administrator reviews and activates the
successfully indexed source. 7. Only active sources are eligible for RAG
retrieval. 8. An Administrator may deactivate a source; deactivated
sources must be excluded from retrieval even if stale vectors remain
temporarily. 9. Re-indexing must preserve source/version traceability
for citations.

Initial implementation choices still to be selected: - Vector-store
product. - Embedding model/provider. - File storage location. - PDF
parsing library. - Whether chunk text is stored in SQLite or a
separate store.

These are implementation choices, not permission to broaden the
supported document formats.

## 9. Canonical labels and lifecycle values

The final category taxonomy and detailed priority definitions require
dataset and workflow review. Until that review is completed, use
configurable label sets rather than scattering hard-coded values across
the application.

Initial status values: - `open` - `in_progress` -
`waiting_for_customer` - `resolved` - `closed`

Initial priority values: - `low` - `medium` - `high` - `critical`

Initial sentiment values: - `positive` - `neutral` - `negative`

Category labels remain to be selected after inspecting the
public/synthetic ticket dataset. Unknown or low-confidence model results
must be representable without forcing an incorrect label.

## 10. Repository and AI-use conventions

-   Keep approved design documents in `docs/`.
-   Use top-level module names `frontend/`, `backend/`, and
    `ai_engine/`.
-   Create `AI_USAGE_LOG.md` before AI-assisted implementation begins.
-   Use Codex in VS Code as the primary AI coding assistant; use GitHub
    Copilot if Codex usage is unavailable.
-   Record the actual tool used for each task.
-   Record date, task/phase, prompt or summary, files changed, human
    review, commands/tests actually run, and known limitations.
-   Never claim tests passed unless they were actually executed and
    passed.
-   Never commit secrets, real customer data, local virtual
    environments, or generated dependency folders.
-   Use public or synthetic ticket data only.

Git initialization, branch naming, remote repository setup, and commit
conventions are to be confirmed as part of repository foundation.

## 11. Decisions still open

These remain open and must be resolved before the relevant
implementation phase:

1.  Final ticket category taxonomy after dataset inspection.
2.  Precise definitions and operational handling for each priority
    level, especially `critical`.
3.  Public/synthetic dataset selection, license, label quality, and
    benchmark split.
4.  LLM provider/model and embedding provider/model.
5.  Vector store, file storage, and PDF parser.
6.  Exact refresh-token lifetime, session limits, and
    signing/key-management configuration.
7.  Upload size limits and AI operation rate limits/timeouts.
8.  Retention periods, backup schedule, and deployment target.
9.  Customer-facing disclosure policy for human-sent AI-assisted drafts.
10. Final manager queue scope and exceptional administrator access
    policy.

Do not silently invent these values. Record them in a later decision
update when evidence and implementation constraints are available.

## 12. Approval and change control

This document is the adopted Phase 0 working decision baseline for the
items above. The approved project specification and design documents
remain in force except where this record clarifies a specific point.

Any change to roles, permissions, authentication, assignment approval,
persistence, or knowledge-source access must be: - documented, -
reflected consistently in affected design documents, - reviewed before
implementation, - covered by relevant tests.

## 13. Baseline statement

This decision record describes the agreed design direction. The Phase 3
clarifications below record the ticket-workflow decisions made during
implementation; later feature work remains subject to the same review and
verification process.
## 14. Phase 3 ticket workflow clarifications

For the initial non-AI ticket backend, use this status transition matrix:

- `open` -> `in_progress`.
- `in_progress` -> `open`, `waiting_for_customer`, or `resolved`.
- `waiting_for_customer` -> `in_progress` or `resolved`.
- `resolved` -> `closed` or `open`.
- `closed` -> `open`.

Customers may reopen only their own resolved or closed tickets. Assigned
Support Agents may change statuses on their assigned tickets. Support
Managers may operate on permitted queues, and the documented exceptional
Administrator access is audited. Evaluators do not receive automatic raw
ticket access. Invalid transitions are rejected by the backend.

Ticket numbers use an application-allocated integer starting at 10001 for
the local SQLite pilot and are unique. Category taxonomy remains open;
until dataset review selects labels, the category field is nullable and
bounded but not restricted to a final label set. MCP assignment proposals,
AI predictions, attachments, and notifications remain out of scope for
Phase 3.
