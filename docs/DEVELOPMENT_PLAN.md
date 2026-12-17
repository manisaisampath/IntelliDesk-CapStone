# IntelliDesk -- Development Plan

**Document:** `DEVELOPMENT_PLAN.md`\
**Status:** Proposed implementation plan based on the approved project
specification, database design, and API design\
**Project:** IntelliDesk -- AI-Powered Support Ticket Management and
Resolution Platform\
**Tracks:** FS11 + AI11

## 1. Purpose

This document converts the approved IntelliDesk design into an ordered,
testable implementation plan. It defines phases, work items,
dependencies, deliverables, and exit criteria.

Development remains spec-first. Each phase should be reviewed and its
acceptance criteria met before moving to dependent work. No phase should
be marked complete merely because code was generated; it must be run,
tested, reviewed, and documented.

## 2. Delivery principles

-   Implement the approved MVP before optional features.
-   Keep frontend, backend, and AI-engine responsibilities separated as
    defined in the architecture.
-   The FastAPI backend is the authorization and application-state
    authority.
-   Use SQLite as the application system of record for the local/pilot deployment.
-   Keep AI outputs reviewable; do not auto-send responses or
    autonomously perform consequential actions.
-   MCP assignment changes require explicit authorized approval.
-   Use only public or synthetic ticket data.
-   Use Markdown, PDF, and TXT for the initial knowledge-document
    formats.
-   Validate every phase with tests and record evidence.
-   Commit stable milestones to Git; do not commit secrets, real
    customer data, or generated local environments.
-   Track AI-assisted work accurately in `AI_USAGE_LOG.md`.

## 3. Workstreams

  -----------------------------------------------------------------------
  Workstream                          Responsibility
  ----------------------------------- -----------------------------------
  Product and design                  Approved specification,
                                      architecture, database, API,
                                      decisions and acceptance criteria

  Backend                             FastAPI, authentication, RBAC,
                                      ticket workflows, persistence,
                                      audit and API contract

  Frontend                            React + TypeScript screens,
                                      role-aware navigation, ticket
                                      flows, AI review and approvals

  AI engine                           Prediction, summarization, RAG,
                                      similar tickets, response drafting,
                                      MCP orchestration and evaluation

  Quality and security                Unit/integration/E2E tests,
                                      evaluation gates, SAST, dependency
                                      scanning and threat review

  Deployment and observability        Docker, CI, health checks, logs,
                                      traces, latency and cost reporting

  Documentation                       README, model/prompt cards, AI-use
                                      log, evaluation and security
                                      evidence
  -----------------------------------------------------------------------

## 4. Phase plan

### Phase 0 -- Design baseline and repository planning

**Goal:** Ensure the approved design is complete enough to guide
implementation.

Tasks: - \[ \] Keep the approved project specification as the
requirements baseline. - \[ \] Review and retain `ARCHITECTURE.md`. -
\[x\] Approve `DATABASE_DESIGN.md`. - \[x\] Approve `API_DESIGN.md`. -
\[x\] Synchronize the design documents with the approved
`DECISIONS.md` baseline. - \[ \] Create `DEVELOPMENT_PLAN.md`
and review the sequence. - \[ \] Define repository structure and
branch/commit conventions. - \[ \] Create `AI_USAGE_LOG.md` before
AI-assisted implementation begins. - \[ \] Record initial risks,
assumptions, and deferred decisions.

Deliverables: - Approved design-document set. - Repository layout
decision. - Initial AI-use log and decision/risk log.

Exit criteria: - Team agrees on module boundaries, database/API
baseline, MVP scope, and first implementation milestone.

### Phase 1 -- Repository foundation and development quality

**Goal:** Establish a reproducible project skeleton and basic quality
checks.

Tasks: - \[ \] Create repository structure for `frontend`, `backend`,
and `ai_engine`. -
\[ \] Add shared `.gitignore`, environment example files, and
secret-handling guidance. - \[ \] Configure Python project/dependency
management and formatting/linting. - \[ \] Configure frontend TypeScript
project, formatting, linting, and build scripts. - \[ \] Add backend and
frontend health/startup placeholders. - \[ \] Add initial unit-test
frameworks and test commands. - \[ \] Add GitHub Actions workflow for
lint, type checks, tests, and build. - \[ \] Add contribution and commit
conventions.

Deliverables: - Reproducible local project skeleton. - Initial CI
pipeline. - Environment-variable template without real secrets.

Exit criteria: - Fresh checkout can install dependencies and run basic
checks using documented commands. - CI passes on the foundation branch.

### Phase 2 -- Backend persistence, authentication, and authorization

**Goal:** Implement the database foundation and secure identity/access
layer.

Tasks: - \[ \] Configure FastAPI application structure and settings. -
\[ \] Configure the SQLite async connection using
`sqlite+aiosqlite:///./data/intellidesk.db` and Alembic migration tooling. - \[ \]
Implement database models and migrations from the approved database
design. - \[ \] Seed the initial role records safely. - \[ \] Implement
user registration (customer-only if enabled), login, short-lived access-token
validation, refresh-token rotation, refresh-session hashing,
logout revocation, and deactivation/credential-reset revocation. - \[ \]
Implement the current-user endpoint and role resolution with reusable
permission checks. - \[ \] Implement resource-level authorization
helpers. - \[ \] Add tests for authentication, inactive users, role
restrictions, and cross-user resource access.

Deliverables: - Migrated SQLite schema. - Authentication
endpoints. - RBAC and resource-authorization layer. - Backend unit and
integration tests.

Exit criteria: - Users can authenticate using the selected policy. -
Unauthorized and cross-customer access attempts are rejected. - No
secrets or plaintext passwords are stored in the repository/database.

### Phase 3 -- Core ticket and conversation workflows

**Goal:** Deliver the non-AI support-ticket application.

Tasks: - \[ \] Implement ticket creation, listing, detail retrieval, and
permitted updates. - \[ \] Implement ticket status transitions and
timestamp handling. - \[ \] Implement direct human assignment according
to the approved permission policy. - \[ \] Implement customer-visible
messages and internal notes. - \[ \] Enforce message visibility in
backend queries. - \[ \] Implement the canonical ticket audit endpoint and audit-event
creation. - \[ \] Add pagination, filtering, sorting, and safe search. -
\[ \] Add tests for ticket lifecycle, ownership, assignment, messages,
and audit records.

Deliverables: - Core ticket REST API. - Conversation and internal-note
API. - Audit history. - Backend integration-test coverage for core
flows.

Exit criteria: - Customer and staff workflows work through API calls. -
Customers cannot read another customer's tickets or internal notes. -
Invalid state transitions and unauthorized updates are rejected.

### Phase 4 -- Frontend core application

**Goal:** Deliver the main user-facing ticket-management flows.

Tasks: - \[ \] Implement authentication screens and session handling. -
\[ \] Implement role-aware navigation and route protection. - \[ \]
Implement customer ticket creation and ticket list/detail screens. - \[
\] Implement support-agent queue with filters and ticket detail. - \[ \]
Implement conversation display and internal-note composer for authorized
staff. - \[ \] Implement permitted assignment and status controls. - \[
\] Implement basic manager overview. - \[ \] Add loading, empty,
validation, and error states. - \[ \] Add frontend component tests where
useful. - \[ \] Add Playwright flows for login, customer ticket
creation/view, and agent investigation.

Deliverables: - Working React + TypeScript application for core ticket
flows. - Initial end-to-end test suite.

Exit criteria: - A customer can create and view their ticket. -
Authorized staff can view and work permitted tickets. - Internal notes
are not visible in customer-facing screens or API responses. - Core
Playwright flows pass.

### Phase 5 -- AI engine foundation and structured outputs

**Goal:** Add a controlled AI integration boundary with typed outputs
and reliable failures.

Tasks: - \[ \] Select and document initial LLM provider/model and
embedding approach. - \[ \] Define Pydantic schemas for classification,
priority, sentiment, summary, RAG, similar-ticket results, response
drafts, and agent proposals. - \[ \] Implement provider configuration
through environment variables/secrets management. - \[ \] Implement
bounded timeouts, retries, rate-limit handling, and safe error
normalization. - \[ \] Implement output validation and explicit
unknown/abstention results. - \[ \] Record operation metadata, model
version, prompt version, latency, token counts, estimated cost, and
trace correlation where available. - \[ \] Add mocked unit tests for
provider success, malformed output, timeout, rate limit, and provider
failure. - \[ \] Ensure failed AI calls do not overwrite ticket state.

Persistence rule: persist classification, priority, and sentiment
prediction records with review/override outcomes. Return summaries,
response drafts, full RAG answers, and copied similar-ticket content
without persisting their full text by default. Record operation metadata,
source/chunk references, and sanitized agent/tool metadata as defined in
`DECISIONS.md`.

Deliverables: - AI integration boundary. - Typed schemas and
prompt/model versioning. - Error/fallback behavior and mocked tests.

Exit criteria: - AI responses are schema-validated. - Provider failures
are handled predictably. - No real provider secrets are committed. - AI
output is never treated as an authoritative ticket update without the
approved review flow.

### Phase 5 implementation status

The provider-independent foundation is implemented in `ai_engine/`. It is
ready for provider adapters and feature services in Phase 6, while no
provider SDK, real API call, RAG workflow, prediction model, vector store,
or MCP feature has been introduced.

### Phase 6 -- Ticket intelligence features

**Goal:** Implement the ticket-level AI assistance features.

Tasks: - \[ \] Implement ticket category classification. - \[ \]
Implement priority prediction with confidence/uncertainty. - \[ \]
Implement sentiment detection separately from priority. - \[ \]
Implement structured ticket summaries. - \[ \] Persist prediction
history and human review/override outcomes. - \[ \] Add UI panels that
show AI suggestions, confidence/unknown states, and review actions. - \[
\] Add tests for valid labels, invalid labels, low confidence, human
override, and failure behavior.

Deliverables: - Classification, priority, sentiment, and summary
services. - Prediction history and review API. - Frontend AI-assistance
panels.

Exit criteria: - Staff can inspect AI suggestions and make human
decisions. - Original predictions remain auditable after overrides. - AI
errors do not damage ticket data.

### Phase 7 -- Knowledge ingestion and RAG

**Goal:** Build approved-document retrieval with traceable citations and
abstention.

Tasks: - \[ \] Select persistent vector-store implementation and
embedding model. - \[ \] Implement ingestion for Markdown, PDF, and
TXT. - \[ \] Validate file type/content and enforce configured size
limits. - \[ \] Store source title, version, status, and chunk
metadata. - \[ \] Implement chunking, embedding, indexing, activation,
deactivation, and re-indexing. - \[ \] Implement retrieval that filters
to active approved sources. - \[ \] Implement answer generation with
structured citations and evidence status. - \[ \] Implement abstention
when evidence is insufficient. - \[ \] Treat retrieved document text as
untrusted input. - \[ \] Add prompt-injection and citation-correctness
tests. - \[ \] Add UI for knowledge questions and source citations.

Deliverables: - Knowledge-source administration. - Persistent retrieval
index. - RAG question endpoint with citations and abstention. - RAG UI
and test evidence.

Exit criteria: - Supported documents can be ingested and searched. -
Responses cite the correct active source/version. - No-evidence cases
abstain. - Deactivated sources are excluded from retrieval.

Knowledge-source upload, activation, deactivation, and re-indexing are
Administrator-only in the MVP. The source lifecycle is pending → indexed
or failed → Administrator activation, with inactive sources excluded
from retrieval.

### Phase 8 -- Similar resolved tickets and response drafting

**Goal:** Add retrieval-assisted investigation and editable response
suggestions.

Tasks: - \[ \] Index eligible resolved tickets using the selected
embedding approach. - \[ \] Implement authorization-filtered
similar-ticket search. - \[ \] Return top recommendations with clearly
identified similarity scores. - \[ \] Implement grounded response drafts
using ticket context and approved knowledge where relevant. - \[ \] Mark
every draft as requiring human review. - \[ \] Ensure draft generation
does not send messages. - \[ \] Add frontend similar-ticket and
draft-review components. - \[ \] Evaluate similar-ticket usefulness on a
documented set of at least 10 queries, as required by the project
brief. - \[ \] Profile endpoint latency and record results.

Deliverables: - Similar-ticket API and UI. - Editable AI response-draft
API and UI. - Similarity evaluation and latency evidence.

Exit criteria: - Similar-ticket results respect access control. - Drafts
remain unsent until a user explicitly submits a normal message. -
Evaluation and latency results are documented; targets are not claimed
unless measured.

### Phase 9 -- MCP agent and approval-gated assignment

**Goal:** Add a bounded agent using only the approved tool allowlist.

Tasks: - \[ \] Implement authorized read-only ticket retrieval tool. -
\[ \] Implement approved knowledge search tool. - \[ \] Implement
authorized similar-ticket search tool. - \[ \] Implement
response-drafting tool with no send capability. - \[ \] Implement
assignment-change proposal tool. - \[ \] Implement approval and
rejection endpoints/UI. - \[ \] Re-check permissions and proposal
validity at execution time. - \[ \] Implement transactional assignment
update, audit event, and idempotency protection. - \[ \] Add tests for
unauthorized calls, invalid arguments, rejected proposals, duplicate
approvals, stale proposals, and tool failures. - \[ \] Record tool-call
and approval outcomes in operational traces/audit records.

Support Agents may propose assignment changes for authorized tickets.
Support Managers approve or reject them, and proposers cannot approve
their own proposals. The backend remains the only execution authority.

Deliverables: - MCP server/tool integration. - Agent workflow. -
Approval/rejection UI and API. - Security and audit test evidence.

Exit criteria: - Only allowlisted tools can run. - Assignment never
changes merely because an agent proposed it. - Only an authorized
approval executes the assignment change. - Rejection and duplicate
requests behave safely.

### Phase 10 -- Evaluation, security, and observability

**Goal:** Demonstrate AI quality, safety, and operational behavior.

Tasks: - \[ \] Prepare documented public/synthetic evaluation datasets
and test cases. - \[ \] Implement classification and sentiment metrics,
including macro F1 and per-class results. - \[ \] Evaluate High/Critical
priority recall. - \[ \] Evaluate RAG retrieval, citation correctness,
answer grounding, and abstention. - \[ \] Evaluate similar-ticket
retrieval using Precision@K/Recall@K/MRR or reviewed usefulness. - \[ \]
Evaluate agent tool selection, arguments, evidence use, authorization,
approvals, and failure behavior. - \[ \] Add summarization quality
rubric and reviewed examples. - \[ \] Confirm numeric thresholds after
inspecting the dataset; store thresholds as CI configuration. - \[ \]
Add prompt-injection and authorization security tests. - \[ \] Run SAST
and dependency scanning. - \[ \] Maintain a threat list and record
residual risks. - \[ \] Add traces and dashboard/query views for
latency, token usage, estimated cost, failures, and tool outcomes. - \[
\] Verify sensitive values are not exposed in logs/traces.

Deliverables: - Evaluation suite and benchmark results. - CI evaluation
gates. - Security scan outputs and threat list. - Observability
dashboard or documented metrics views.

Exit criteria: - Evaluation results are reproducible and limitations are
stated. - Agreed thresholds are enforced in CI. - Security checks and
prompt-injection tests run. - Operational latency/cost/failure evidence
is available.

### Phase 11 -- Docker deployment, reliability, and final documentation

**Goal:** Deliver a reproducible containerized application and complete
handover evidence.

Tasks: - \[ \] Create Dockerfiles for required services. - \[ \]
Configure Docker Compose for frontend, backend, and AI engine (if separately
deployed), with a persistent SQLite database-file volume. - \[ \] Configure health checks and
startup/readiness behavior. - \[ \] Apply migrations safely during the
documented startup/deployment process. - \[ \] Configure bounded AI
timeouts and graceful degradation. - \[ \] Test restart behavior and
dependency-unavailable behavior. - \[ \] Run full unit, integration,
Playwright, evaluation, and security suites. - \[ \] Complete README
with setup, architecture, API, environment variables, tests, and known
limitations. - \[ \] Complete model cards and prompt cards. - \[ \]
Complete `AI_USAGE_LOG.md` with AI-vs-human contribution details. - \[
\] Capture screenshots and test/scan evidence. - \[ \] Review Git
history and ensure no secrets or real customer data are committed.

Deliverables: - Dockerized IntelliDesk deployment. - CI and test
evidence. - README and technical documentation. - Model/prompt cards,
AI-use log, evaluation and security evidence.

Exit criteria: - A fresh environment can follow the documented steps to
run the application. - Health checks, migrations, and required services
work. - Full agreed test and evaluation suites pass or documented
exceptions are approved. - All instructor deliverables are present.

## 5. Dependency order

``` mermaid
flowchart TD
    A[Approved specification and designs] --> B[Repository foundation and CI]
    B --> C[Database, authentication and RBAC]
    C --> D[Ticket and conversation APIs]
    D --> E[Frontend core flows]
    C --> F[AI integration foundation]
    F --> G[Ticket intelligence]
    F --> H[Knowledge ingestion and RAG]
    G --> I[Similar tickets and response drafts]
    H --> I
    D --> J[MCP tools and approval workflow]
    I --> J
    E --> K[End-to-end integration]
    J --> K
    K --> L[Evaluation, security and observability]
    L --> M[Docker deployment and final documentation]
```

Some work can proceed in parallel after its prerequisites are stable.
For example, frontend screens can use agreed API contracts and mocked
responses while backend endpoints are being implemented. Integration
must use the real API before a phase is considered complete.

## 6. Suggested milestone commits

Use small, meaningful commits after a coherent and tested milestone.
Suggested commit subjects:

1.  `docs: approve IntelliDesk design baseline`
2.  `chore: establish frontend backend and AI project structure`
3.  `feat(backend): add database schema and migrations`
4.  `feat(auth): implement authentication and role authorization`
5.  `feat(tickets): implement ticket lifecycle and conversations`
6.  `feat(frontend): add core ticket management flows`
7.  `feat(ai): add validated provider integration and fallbacks`
8.  `feat(ai): add ticket classification and structured summaries`
9.  `feat(rag): add knowledge ingestion and cited answers`
10. `feat(ai): add similar tickets and response drafts`
11. `feat(agent): add MCP tools and approval-gated assignment`
12. `test: add evaluation security and end-to-end coverage`
13. `chore(deploy): add Docker reliability and observability`
14. `docs: complete README model cards and AI usage log`

These are suggested commit boundaries, not claims that commits have been
created.

## 7. AI-assisted development workflow

Use the following workflow for each implementation task:

1.  Read the relevant approved design section.
2.  Define the task, scope, acceptance criteria, and files allowed to
    change.
3.  Ask Codex in VS Code to inspect the existing repository before
    editing.
4.  Request a small implementation with tests; prohibit unrelated
    refactoring.
5.  Review every changed file and understand the implementation.
6.  Run formatting, lint, type checks, and the relevant tests.
7.  Inspect the diff and correct issues manually or with a focused
    follow-up prompt.
8.  Update documentation and `AI_USAGE_LOG.md`.
9.  Commit only after the checks pass and the user has reviewed the
    result.
10. If Codex usage is unavailable, use GitHub Copilot and record the
    actual tool used.

For every AI-assisted task, record: - Date and task/phase. - Tool used
(Codex or GitHub Copilot). - Prompt or concise prompt summary. - Files
created or changed. - Human review and modifications. - Commands/tests
run and their actual results. - Known issues or follow-up work.

Never record a test as passed unless it was actually run and passed.
Never claim an AI tool changed files unless the diff confirms it.

## 8. MVP scope control

### Included in the MVP

-   Authentication and role/resource authorization.
-   Ticket lifecycle, messages, internal notes, and audit history.
-   Classification, priority, sentiment, and structured summary.
-   Approved knowledge ingestion and cited RAG with abstention.
-   Similar resolved-ticket recommendations.
-   Editable response drafts that are never auto-sent.
-   Five allowlisted MCP capabilities, including approval-gated
    assignment change.
-   Evaluation, prompt-injection/security tests, observability, CI, and
    Docker deployment.

### Deferred unless the MVP is complete and approved

-   Resolution-time prediction.
-   Duplicate detection and clustering.
-   Email/push notifications and real-time updates.
-   Multi-tenancy.
-   Automatic model retraining.
-   Autonomous ticket resolution or automatic customer replies.
-   OCR and advanced attachment processing.
-   Complex workflow automation.
-   Distributed production-scale deployment.

## 9. Risks and decision gates

  -----------------------------------------------------------------------
  Risk / unresolved       Impact                  Required action
  decision
  ----------------------- ----------------------- -----------------------
  Dataset labels or class Metrics may be          Inspect
  balance unsuitable      misleading              public/synthetic data
                                                  before fixing
                                                  thresholds

  LLM/embedding provider  AI integration and cost Select provider/model
  not selected            assumptions uncertain   and document
                                                  constraints

  Privacy and             Sensitive content       Define data
  external-provider data  exposure risk           minimization and
  handling undecided                              provider policy before
                                                  sending ticket content

  Knowledge               Ingestion/retrieval     Select vector store,
  storage/vector          design may change       file storage, and
  implementation                                  deletion/deactivation
  undecided                                       behavior

  Hosting/resource limits Deployment design       Confirm target
  unknown                 uncertain               environment before
                                                  production-specific
                                                  tuning

  Evaluation dataset      Statistical confidence  State limitations and
  small                   limited                 retain deterministic
                                                  safety/regression tests
  -----------------------------------------------------------------------

## 10. Definition of done

The capstone is complete only when:

-   Approved design and implementation documentation are present and
    consistent.
-   Core customer and support-staff ticket flows work.
-   Authentication and resource-level authorization are tested.
-   Internal notes are protected from customers.
-   AI features return validated, reviewable outputs with documented
    failure behavior.
-   RAG citations are traceable and insufficient evidence leads to
    abstention.
-   Similar-ticket results respect authorization and have evaluation
    evidence.
-   AI response drafts are not auto-sent.
-   MCP assignment changes require authorized approval and are
    idempotent/audited.
-   Unit, integration, Playwright, evaluation, and security checks run
    in CI according to the agreed scope.
-   Latency, cost, errors, and tool outcomes can be inspected.
-   Docker deployment and health checks work using documented
    instructions.
-   README, model/prompt cards, threat list, evaluation evidence, and
    AI-use log are complete.
-   Known limitations and residual risks are stated honestly.

## 11. Review checklist

-   [ ] Phase order and dependencies reviewed.
-   [ ] MVP scope and deferred features confirmed.
-   [ ] First implementation milestone selected.
-   [ ] Provider, dataset, and remaining open implementation decisions assigned.
-   [ ] Repository and AI-use logging conventions confirmed.
-   [ ] Acceptance criteria and evidence requirements agreed.
-   [ ] Development plan approved before coding begins.

## 12. Baseline statement

This document is the implementation plan for IntelliDesk. It is based on
the approved project specification, database design, and API design. Phase
status notes record verified work, while each remaining phase must still be
supported by actual evidence before being marked complete.

## Phase 6 implementation status

The initial AI slice implements deterministic classification, priority,
sentiment, summaries, cited approved-source retrieval, similar resolved-ticket
recommendations, and editable response drafts. Administrator-only source
activation/deactivation and prediction review persistence are included. A
production provider, PDF parser, and durable vector index remain blocked until
approved dependencies are available.

The Phase 6 completion work adds optional Groq, MiniLM, ChromaDB, and pypdf
adapters, retained-content reindexing, vector-first retrieval with safe
fallbacks, synthetic evaluation coverage, and expanded frontend AI controls.
The 2026-12-16 verification used the project virtual environment and installed
declared Phase 6 extras. Backend suite: 27 passed. AI-engine suite: 18 passed.
Frontend lint, format, build, and 9 tests passed. Groq completed a live
Pydantic-validated structured call. MiniLM produced 384-dimensional finite
vectors. ChromaDB persistent insertion/reopen/query passed. Synthetic PDF text
extraction passed. The live SQLite database was upgraded from migration
`f1a2b3c4d5e6` to head `f2b3c4d5e6f7` without resetting or rewriting records.
`alembic check` reports a SQLite metadata FLOAT/Double comparison only.
## 13. Phase 3 implementation status

The Phase 3 core ticket backend has been implemented with ticket,
conversation, internal-note, direct assignment, lifecycle, filtering,
pagination, and audit APIs. Migration and integration verification use
temporary SQLite databases. Frontend work, AI features, MCP workflows,
attachments, and notifications remain scheduled for later phases.

## Phase 7 implementation status

The official Python MCP SDK server, five-tool allowlist, deterministic
controlled agent router, assignment approval model/API, transactional
manager review, audit events, and frontend approval/agent surfaces are
implemented. Migration `g1a2b3c4d5e8` is the current head and was applied
to the existing SQLite database without resetting data.

Automated verification: backend 30 tests passed, AI engine 20 tests passed,
backend and AI Ruff passed, MCP stdio startup/import passed, frontend lint,
format check, build, and 10 tests passed. Live MCP client and browser
verification remain manual follow-up.

## Phase 8 implementation status

Phase 8 adds reproducible synthetic evaluation, backend coverage measurement,
MCP/security/reliability checks, local performance benchmarks, structured
API/MCP logging, Playwright journeys, dependency checks, and CI quality gates.
Automated verification: backend 30 tests passed; AI engine 20 tests passed;
frontend Vitest 10 tests passed; Playwright
6 journeys passed; backend/AI Ruff, frontend lint, format, and build passed.
Backend statement coverage was 70% in the final root-suite measurement.

## Phase 9 implementation status

Production Dockerfiles, Docker Compose, persistent SQLite/Chroma bind mounts,
safe migration startup, frontend Nginx proxying, readiness checks, and deployment
documentation are implemented. Compose YAML is parsed successfully. Docker
Desktop's Linux daemon was unavailable for image builds and container startup,
so live container verification remains an explicit limitation.
