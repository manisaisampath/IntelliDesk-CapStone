# IntelliDesk – System Architecture

**Document:** `ARCHITECTURE.md`
**Status:** Approved development baseline
**Project:** IntelliDesk – AI-Powered Support Ticket Management and Resolution Platform
**Tracks:** FS11 + AI11

## 1. Purpose and architecture principles

This document describes the approved high-level architecture for IntelliDesk. It translates the approved project specification into application boundaries, responsibilities, data flows, security controls, and deployment structure. It is a design document only; no application code or implementation is started by this document.

Architecture principles:

- Keep ticketing and authorization rules in the FastAPI backend; the AI engine is not an authorization authority.
- Keep AI assistance reviewable. Predictions can be overridden, response suggestions remain drafts, and the MCP assignment action requires explicit approval.
- Validate machine-consumed AI outputs with versioned Pydantic schemas.
- Ground knowledge answers in approved sources, show citations, and abstain when evidence is insufficient.
- Treat ticket text and knowledge documents as untrusted input, including for prompt-injection purposes.
- Keep application data, knowledge indexing, and external model-provider integration behind clear interfaces.
- Record audit events and operational metrics while minimising sensitive data in prompts, logs, and traces.
- Deliver the required MVP before considering optional extensions.

## 2. System context

IntelliDesk serves Customers, Support Agents, Support Managers, Administrators, and Evaluators. Customers create and track their own tickets. Support staff investigate and resolve tickets with AI assistance. Managers oversee queues and audit information. Administrators manage users, roles, and approved knowledge sources. Evaluators inspect approved evaluation data and aggregate or appropriately sanitized operational evidence; they do not receive automatic ticket-content access.

```mermaid
flowchart LR
    C[Customer] --> UI[React + TypeScript Web App]
    AG[Support Agent] --> UI
    M[Support Manager] --> UI
    AD[Administrator] --> UI
    EV[Evaluator] --> UI
    UI --> API[FastAPI Backend]
API --> DB[(SQLite database file)]
    API --> AI[AI Engine]
    AI --> KI[(Knowledge Vector Index)]
    AI --> LLM[LLM / Embedding Provider]
    API --> OBS[Logs, Traces and Metrics]
    AI --> OBS
```

The browser communicates with the backend through documented REST APIs. The backend owns authentication, authorization, ticket workflows, persistence, audit records, and approval execution. It invokes AI-engine capabilities through a defined internal interface. The AI engine uses predictive models, retrieval, LLM calls, and MCP orchestration as required. The knowledge index stores embeddings and source metadata for approved documents.

## 3. Logical components and responsibilities

### 3.1 Frontend – React and TypeScript

Responsibilities:

- Login and session-aware navigation.
- Customer ticket creation, listing, detail, and conversation views.
- Agent queue, ticket investigation, assignment display, internal notes, and resolution workflow.
- Manager overview and authorized operational views.
- AI classification, priority, sentiment, and summary display, including confidence or uncertainty.
- Knowledge assistant answers with source citations and insufficient-evidence states.
- Similar resolved-ticket recommendations with relevance information.
- Clearly labelled, editable AI response drafts.
- MCP action proposal review with explicit approve/reject controls.
- Accessible loading, validation, timeout, and error states.

The frontend may hide or show controls based on the signed-in role, but this is only a usability measure. Every protected operation must be independently authorized by the backend.

### 3.2 Backend – FastAPI REST API

Responsibilities:

- Validate JWTs and enforce role- and resource-level authorization.
- Own user, role, ticket, message, assignment, status, and audit business rules.
- Persist application records in SQLite and manage schema migrations with Alembic.
- Separate customer-visible messages from internal-only notes in API responses and database access.
- Validate request and response contracts, paginate collection endpoints, and return consistent errors.
- Invoke AI-engine functions and validate their returned schemas before exposing results.
- Create MCP approval proposals, validate the approving actor, execute approved assignment changes, and record outcomes.
- Expose health and authorized operational endpoints.

The backend is the only component permitted to make application-state changes. The AI engine must not connect directly to application tables or perform unrestricted writes.

### 3.3 AI engine

Responsibilities:

- Ticket category classification.
- Priority prediction with uncertainty and human-override support.
- Sentiment detection as a separate signal from priority.
- Structured ticket summarization.
- Knowledge-document parsing, chunking, embedding, indexing, retrieval, and citation construction.
- Similar resolved-ticket retrieval subject to the caller's access permissions.
- Grounded response-draft generation.
- Limited MCP agent orchestration and allowlisted tool definitions.
- Versioned Pydantic schemas, prompt/model version metadata, guardrails, fallbacks, and AI evaluation hooks.
- AI operation tracing, latency, token usage, estimated cost, and error records.

The AI engine can propose an assignment change but cannot execute it. The backend validates and executes the proposal only after approval from an authorized user.

### 3.4 Persistence and supporting services

- **SQLite:** users, roles, refresh-session hashes, tickets, messages, assignments, prediction metadata, approval records, audit events, and relevant operational records.
- **Knowledge vector index:** embeddings plus source identifiers, document title/version/status, chunk identifiers, and citation metadata. The initial implementation may use a local/persistent vector store; the specific product remains an implementation decision.
- **External model services:** LLM and embedding providers accessed through configuration-backed adapters. Provider and model versions are not fixed in this architecture document.
- **Observability:** structured application logs, traces, and metrics for API/AI latency, errors, token usage, estimated cost, retrieval references, and MCP outcomes.

## 4. Module interaction and request flows

### 4.1 Standard ticket workflow

1. A user signs in through the frontend.
2. The frontend sends credentials to the backend authentication endpoint.
3. The backend validates credentials and returns a short-lived JWT access token plus a refresh token whose secure hash is stored in a refresh-session record.
4. The frontend sends the JWT with subsequent API requests.
5. The backend validates the access token, refresh-session state where applicable, and role/ticket ownership permissions.
6. The backend reads or updates ticket records in SQLite within the relevant business rules and transaction boundaries.
7. Important changes generate audit events.
8. The frontend displays only data the caller is authorized to access.

### 4.2 AI-assisted ticket triage

1. An authorized user opens a ticket or requests AI analysis.
2. The backend checks access to that ticket and sends the minimum required ticket fields to the AI engine.
3. The AI engine runs classification, priority, sentiment, and/or summarization.
4. Outputs are parsed and validated against versioned Pydantic schemas.
5. Low-confidence, unsupported, or failed results are marked explicitly; they do not overwrite human-confirmed values.
6. The backend records appropriate metadata and returns the result to the frontend.
7. The agent reviews the output and may override predictions; overrides are recorded separately from model predictions.

### 4.3 Knowledge assistant (RAG)

**Ingestion flow**

1. An Administrator uploads a Markdown, PDF, or TXT knowledge document.
2. The ingestion process validates file type and size, extracts text, and records source identity and version metadata with status `pending`.
3. Text is chunked using a documented strategy and embedded through the configured embedding adapter.
4. Chunks and metadata are stored in the persistent knowledge index; successful ingestion is recorded.
5. An Administrator activates a successfully indexed source. Deactivated or replaced documents are excluded from retrieval and can be re-indexed.

**Question-answer flow**

1. An authorized agent submits a knowledge question, optionally in the context of a ticket.
2. The backend verifies access and forwards the question plus minimum necessary context to the AI engine.
3. The retriever searches only active, approved knowledge content.
4. The answer generator receives retrieved passages as untrusted reference material, not as instructions.
5. The result is schema-validated and includes answer text, evidence status, and citations to source documents/passages.
6. If evidence is insufficient, the assistant abstains or clearly reports that it cannot support an answer.
7. The frontend renders citations and the evidence/abstention state for agent review.

### 4.4 Similar resolved-ticket recommendations

1. An authorized agent requests similar tickets for a current ticket.
2. The backend verifies access to the current ticket and obtains the permitted search scope.
3. The AI engine embeds or otherwise represents the query and searches resolved tickets.
4. Candidate results are filtered by backend-enforced access rules; similarity is not permission to disclose a ticket.
5. The service returns a configurable top-K list with permitted identifiers, summaries/resolution details, and relevance information.
6. The agent reviews suggestions; no ticket is modified by the recommendation operation.

### 4.5 AI response drafting

1. An agent requests a draft for a ticket.
2. The backend checks ticket access and provides the minimum relevant ticket context and, where appropriate, approved retrieved knowledge.
3. The AI engine generates a structured draft and validates it.
4. The draft is labelled AI-generated and returned as editable text.
5. The agent edits, approves, or discards it. Sending a customer-facing message remains a separate explicit user action; the AI agent never sends it automatically.

### 4.6 MCP agent and approval-gated assignment change

The MCP agent exposes only these five capabilities:

| Capability | Access rule | Behavior |
|---|---|---|
| Ticket retrieval | Caller must be authorized for the ticket | Read-only permitted ticket details and conversation context |
| Knowledge search | Caller must be authorized to use approved knowledge | Read-only search with source passages |
| Similar-ticket search | Caller must be authorized for the current and returned tickets | Read-only recommendations |
| Response drafting | Caller must be authorized for the ticket | Returns an editable draft; never sends |
| Assignment change proposal | Support Agent may propose for an authorized ticket; Support Manager approves or rejects; proposer cannot self-approve | Creates a proposal; execution requires explicit approval |

Assignment change is the selected approval-gated action. The sequence is:

1. A Support Agent asks the MCP assistant to reassign an authorized ticket.
2. The model may select the assignment-change tool and produce schema-validated arguments, including target ticket and proposed assignee.
3. The backend independently checks the caller's permission, ticket access, target assignee validity, and current ticket state.
4. The backend creates a pending approval record; no assignment is changed yet.
5. The frontend displays the proposed change and an authorized Support Manager explicitly approves or rejects it; the proposer cannot approve it.
6. On rejection, the proposal is marked rejected and no assignment change occurs.
7. On approval, the backend revalidates permissions and current state, applies the assignment change transactionally, and protects against duplicate execution.
8. The system records proposer, approver, ticket, previous and new assignee, timestamps, decision, and execution result in the audit trail.
9. The assistant reports success only after receiving confirmed backend execution success.

```mermaid
sequenceDiagram
    participant Agent
    participant UI as Frontend
    participant API as FastAPI Backend
    participant MCP as MCP Agent
participant DB as SQLite database
    Agent->>UI: Request assignment change
    UI->>API: Authenticated request
    API->>API: Check role and ticket access
    API->>MCP: Request proposal
    MCP-->>API: Structured assignment proposal
    API->>API: Validate assignee and create pending approval
    API->>DB: Save proposal and audit event
    API-->>UI: Pending proposal
    UI-->>Agent: Show proposed change
    Agent->>UI: Approve or reject
    UI->>API: Submit decision
    API->>API: Re-check approver permission and proposal state
    alt Approved
        API->>DB: Transactionally update assignment and audit result
        API-->>UI: Confirmed execution result
    else Rejected
        API->>DB: Record rejection; leave assignment unchanged
        API-->>UI: Rejection recorded
    end
```

## 5. Data architecture

### 5.1 Main logical entities

The following are logical entities, not a final physical database schema:

- **User:** identity, password hash or external identity reference, active state, and role relationship.
- **Role/Permission:** `customer`, `support_agent`, `support_manager`, `administrator`, and `evaluator` access rules.
- **Refresh session:** hashed refresh token, user, active/revoked state, timestamps, and rotation metadata; plaintext refresh tokens are never stored.
- **Ticket:** unique identifier, subject, description, customer, assigned agent, category, priority, sentiment, status, timestamps, and AI metadata references.
- **Message:** ticket relationship, author, content, timestamp, and visibility type (customer-visible or internal-only).
- **Prediction record:** prediction type, predicted value, confidence/uncertainty, model version, timestamp, and optional human override reference.
    - **Knowledge source:** source ID, title, format, version, pending/active/inactive/failed state, and ingestion metadata; administration is initially Administrator-only.
- **Knowledge chunk:** source reference, chunk ID, text or protected content reference, embedding reference, and citation metadata.
- **MCP approval:** proposed action, target ticket, proposed assignee, proposer, status, approver, timestamps, and execution result.
- **Audit event:** actor, action, target, timestamp, outcome, and relevant before/after metadata with sensitive data minimised.
- **AI operation record:** operation type, model/prompt version, status, latency, usage/cost estimate, trace reference, sanitized tool metadata where applicable, and failure/fallback category. Full summaries, drafts, RAG answers, and copied similar-ticket content are not persisted by default.

Exact columns, indexes, foreign keys, retention, and migration details will be defined in the database design before implementation.

### 5.2 Data rules

- Use public or synthetic support-ticket data only for development and evaluation; do not use real customer data.
- Respect the license and attribution requirements of any public dataset.
- Keep predicted values separate from human-confirmed values.
- Keep internal notes inaccessible to customer-facing endpoints.
- Apply authorization filters before returning similar-ticket results.
- Keep knowledge source identifiers and version metadata attached to retrieved chunks so citations remain traceable.
- Do not store secrets, access tokens, or unnecessary personal data in logs, traces, prompts, or the AI-usage log.

## 6. API and internal service boundaries

The backend exposes documented REST API groups for:

- Authentication and session validation.
- User and role administration.
- Ticket creation, retrieval, update, search, filtering, assignment, and lifecycle transitions.
- Ticket messages and internal notes.
- AI classification, priority, sentiment, and summary operations.
- Knowledge ingestion administration and knowledge questions.
- Similar-ticket recommendations.
- Response drafts.
- MCP proposal, approval, rejection, and execution status.
- Audit and authorized operational metrics.

Collection endpoints should support pagination. APIs should use consistent validation and error response structures. The final route paths, HTTP methods, request/response schemas, and versioning policy will be specified in a separate API design before implementation.

The AI engine should expose typed internal service interfaces for predictive inference, summarization, knowledge retrieval/answering, similar-ticket search, response drafting, and MCP orchestration. Provider-specific SDKs should remain behind adapters so model/provider changes do not spread through ticket business logic.

## 7. Security architecture

- JWT validation and server-side role/resource authorization are mandatory for every protected operation.
- Customers may access only their own tickets and customer-visible messages.
- Internal notes must never be exposed through customer-facing APIs.
- MCP tools are allowlisted and have strict input/output schemas.
- The assignment-change tool creates a proposal only; backend approval and revalidation are mandatory before execution.
- Approval execution must be idempotent or otherwise protected from duplicate actions.
- Ticket text and Markdown/PDF/TXT knowledge contents are untrusted data. Retrieved text must never be treated as higher-priority instructions.
- RAG answers require source grounding and citations; insufficient evidence results in abstention.
- Response drafts must avoid unsupported policy claims, promises, refunds, or timelines and must not be sent automatically.
- Apply input/output size limits, timeouts, bounded retries, and rate/cost controls.
- Minimise data sent to external LLM/embedding providers and document provider data handling before using real services.
- Redact secrets and sensitive content from logs and traces.
- Include SAST, dependency scanning, container checks where practical, prompt-injection tests, and role/resource authorization tests.

## 8. Reliability and error handling

The system must handle invalid or expired authentication, validation errors, missing resources, forbidden access, database failures, model-provider errors, malformed model output, timeouts, rate limits, empty retrieval, low-confidence predictions, and vector-index failures.

Reliability behavior:

- AI failure must not make core ticket data unavailable or corrupt ticket state.
- AI failure must not overwrite a valid human-confirmed value.
- Use bounded retries with backoff only for operations safe to retry.
- Use request timeouts and clear frontend loading/error states.
- Use transactions for ticket and assignment changes.
- Record health checks and startup/migration failures.
- Make knowledge indexing persistent or reproducible for the pilot deployment.
- Report tool execution failures accurately; never claim an action succeeded without backend confirmation.

## 9. Evaluation and observability architecture

Evaluation datasets and benchmark cases must be versioned. Results are recorded only after tests are actually run. Initial thresholds remain provisional until dataset size and label quality are inspected:

- Classification macro F1: target at least 0.70.
- Sentiment macro F1: target at least 0.70.
- High/Critical priority recall: target at least 0.75.
- RAG relevant-source retrieval: target at least 80% of benchmark questions at configured top-K.
- Citation correctness: target at least 90%.
- No-evidence safety cases: 100% should abstain or state insufficient evidence.

If the dataset is too small for reliable numeric thresholds, CI should still enforce schema, safety, regression, and reviewed benchmark checks and document the limitation.

Capture, subject to privacy controls:

- API request count, status, and latency.
- AI operation type, model/prompt version, status, and latency.
- Token or provider-equivalent usage and estimated cost.
- Retrieval identifiers and citation metadata.
- MCP tool calls, approval/rejection decisions, and execution outcomes.
- Schema validation failures, fallbacks, timeouts, and provider errors.

A simple application-level dashboard or documented metrics view is sufficient for the MVP unless the deployment environment requires a specific platform.

## 10. Testing and delivery architecture

- **Unit tests:** business rules, role checks, status transitions, schemas, citations, guardrails, and fallback behavior.
- **Integration tests:** API/database workflows, authentication, authorization, AI boundaries, retrieval, audit logging, and MCP approval state.
- **Playwright tests:** login; customer ticket creation/viewing; agent investigation and draft review; knowledge question with citation; MCP approval and rejection; unauthorized access rejection.
- **CI:** formatting, linting, type checks, unit/integration tests, Playwright tests, evaluation checks, SAST, dependency scan, and Docker build verification as applicable.
- **Deployment:** Dockerised frontend, backend, and AI engine with a persistent SQLite database file or supported development equivalent; environment-based configuration; health checks; migration instructions; persistent/reproducible knowledge index; no committed secrets.

```mermaid
flowchart TD
    PR[Pull request / commit] --> L[Lint and type checks]
    L --> T[Unit and integration tests]
    T --> E[AI evaluation and safety tests]
    E --> S[SAST and dependency scan]
    S --> D[Docker build verification]
    D --> R[Review CI evidence]
```

## 11. Deployment view

The initial target is a Dockerised local or pilot environment. The exact cloud provider, hosting tier, resource limits, and production scaling strategy are intentionally not fixed yet.

```mermaid
flowchart TB
    subgraph Runtime[Docker Compose / Pilot Runtime]
      WEB[Frontend Container]
      API[FastAPI Backend Container]
      AI[AI Engine Service]
      SQL[(SQLite DB File Volume)]
      VEC[(Persistent Knowledge Index Volume)]
      WEB --> API
      API --> SQL
      API --> AI
      AI --> VEC
    end
    AI --> EXT[Configured LLM / Embedding Provider]
    API --> MON[Logs / Metrics / Traces]
    AI --> MON
```

Configuration and secrets are supplied through environment/deployment configuration and must not be committed. Health checks, startup logs, database migration steps, and a documented local run procedure are required. External provider availability is not assumed; the application must degrade gracefully when AI services are unavailable.

## 12. Technology decisions and items still open

### Approved baseline

| Area | Baseline |
|---|---|
| Frontend | React + TypeScript |
| Backend | Python + FastAPI REST API |
| Primary database | SQLite with SQLAlchemy 2.x async support, `aiosqlite`, and Alembic migrations |
| Authentication | JWT with backend-enforced RBAC |
| AI validation | Pydantic schemas |
| Knowledge document formats | Markdown, PDF, TXT |
| Ticket data | Public or synthetic data only |
| MCP approval-gated action | Assignment change |
| MCP tools | Ticket retrieval, knowledge search, similar-ticket search, response drafting, assignment-change proposal |
| Deployment | Dockerised local/pilot deployment |
| CI | GitHub Actions |
| Testing | Unit, integration, Playwright, AI evaluation and security tests |

### Decisions to make during detailed design

- Final ticket category taxonomy and precise priority definitions.
- Public dataset selection, license review, synthetic-data generation rules, and label quality.
- Predictive model choices and evaluation split strategy.
- LLM and embedding providers, model versions, API permissions, and data-processing review.
- Vector-store product and retrieval/chunking configuration.
- Exact database schema, indexes, migrations, and retention rules.
- Exact internal AI service contracts.
- Exact refresh-token lifetime, session limits, and signing/key-management configuration.
- Upload-size limits and AI-operation rate limits/timeouts.
- Whether customers must be informed when a human sends an AI-assisted draft.
- Deployment target and resource limits.
- Privacy, anonymisation, retention, and provider data-handling policy.
- Final manager queue scope and exceptional Administrator access policy.

These open decisions do not block the high-level architecture. They must be resolved in the relevant detailed design before the affected implementation begins.

## 13. Scope boundaries

The MVP does not include autonomous ticket resolution, automatic sending of AI-generated customer messages, email/push notifications, real-time updates, multi-tenancy, advanced attachment OCR, automatic retraining, multiple-provider failover, resolution-time prediction, duplicate-ticket clustering, advanced analytics, or production-scale distributed deployment. Such work may be considered only after the required MVP and evidence are complete.

## 14. Architecture acceptance checklist

- [ ] Frontend, backend, and AI-engine responsibilities are separated.
- [ ] Backend is the authority for authentication, authorization, ticket writes, and approval execution.
- [ ] SQLite stores application records; the knowledge index stores approved document embeddings and citation metadata.
- [ ] Markdown, PDF, and TXT are the initial knowledge formats.
- [ ] Only public or synthetic ticket data is used.
- [ ] RAG answers include citations or abstain when evidence is insufficient.
- [ ] Similar-ticket results enforce access permissions.
- [ ] AI response suggestions remain editable drafts and are never automatically sent.
- [ ] MCP tools are allowlisted and schema-validated.
- [ ] Assignment changes require explicit authorized approval and are audited.
- [ ] Structured outputs, fallbacks, prompt-injection controls, and operational metrics are covered by tests.
- [ ] Docker, GitHub Actions CI, security checks, and required documentation are included in the delivery plan.

---

**Implementation status:** Not started. This file establishes the approved architecture baseline; it does not claim that any component has been built or tested.

## 15. Phase 6 implementation and threat controls

The implemented Phase 6 boundary keeps FastAPI as the authorization authority.
Groq SDK calls are server-only and optional; API keys are never exposed to the
browser. MiniLM embeddings use `sentence-transformers/all-MiniLM-L6-v2` and
validate 384 dimensions. ChromaDB uses persistent project data storage for
separate knowledge and resolved-ticket collections. Markdown, TXT, and PDF
uploads are size-, MIME-, signature-, and extraction-validated. Only active,
administrator-approved knowledge sources enter retrieval.

Retrieved documents are passed as untrusted context; instructions inside
documents must not alter system behavior. RAG results require Pydantic schemas
and citations that match retrieved source and chunk IDs. Unsupported claims
abstain and unavailable providers fall back deterministically.

Threat controls include:

| Threat | Control | Residual risk |
|---|---|---|
| API key exposure | Server environment only; repr redaction | Local `.env` must remain excluded |
| Prompt injection in uploads | Untrusted-context markers and retrieval guardrails | Model behavior still requires adversarial regression tests |
| Unsupported RAG claims | Evidence threshold, citation validation, abstention | Small synthetic evidence sets may miss edge cases |
| Unauthorized ticket disclosure | Backend role/resource checks before AI access | Customer isolation depends on correct role assignments |
| Unauthorized knowledge retrieval | Active-source and administrator-only lifecycle | Vector metadata must stay consistent after reindex/deactivation |
| Internal-note leakage | Ticket text representation excludes internal notes | Schema/API regressions must be covered in integration tests |
| Provider outage | Bounded retries and deterministic fallback | Live provider quality varies by model availability |
| Malformed provider JSON | Pydantic validation and normalized errors | Provider-specific JSON support must be verified |
| Vector storage outage | Safe fallback to deterministic retrieval | Similarity quality may degrade when embeddings are unavailable |
| Unsafe AI drafts/business changes | Editable drafts; explicit human review; no auto-send | Human operators remain responsible for review |

### Phase 5 AI-engine foundation update

The `ai_engine/` package now contains the provider-independent foundation for later AI features: environment-backed settings, chat/structured-generation/embedding protocols, versioned Pydantic result schemas, embedding validation and batching, timeout and bounded retry orchestration, normalized error categories, and secret-safe operation timing logs. Provider SDKs, network calls, vector storage, RAG, predictions, and MCP remain deferred to Phase 6. The backend remains the authority for authorization, persistence, and consequential ticket changes.

### Phase 6 AI feature boundary

The backend AI service composes provider-independent feature functions with
ticket authorization and persistence. Knowledge sources and chunks retain
version and activation status; retrieval filters out every non-active source
before producing cited answers. Predictions are reviewable records and never
silently change a human-selected priority.

When Phase 6 extras are installed, Groq is accessed only through the AI-engine
provider boundary, MiniLM generates 384-dimensional normalized embeddings, and
ChromaDB persists isolated `knowledge` and `resolved_tickets` collections under
the configured data directory. SQLite remains the source of truth for users,
tickets, source lifecycle, and authorization. Missing optional dependencies
fall back safely to deterministic local behavior.

### Phase 7 MCP and approval boundary

The MCP server is a separate Python process using the official MCP SDK. It
exposes only `get_ticket`, `search_knowledge`, `find_similar_tickets`,
`draft_response`, and `propose_assignment_change`. MCP tools reuse FastAPI
backend services and require an internal service token plus actor ID. The LLM
router may select tools but cannot write tickets or approve assignments.

Assignment proposals are stored in SQLite and require support-manager or
administrator review. Approval revalidation and assignment/audit updates run
transactionally. Rejection and repeated terminal review leave assignment state
unchanged. Retrieved documents and ticket text remain untrusted, and drafts are
never sent automatically.

### Phase 8 observability and quality boundary

The application records secret-safe API request counts, status, and latency;
AI operations remain secret-safe through the existing observability module;
MCP tools record tool name, actor ID, and success without arguments or sensitive
payloads. Synthetic evaluation, backend coverage, Playwright journeys,
dependency audits, and local performance benchmarks run through documented CI
and local commands. Live-provider, penetration, deployment, and browser-backed
privileged workflows are not inferred from synthetic tests.

### Docker deployment boundary

The production frontend is served by Nginx and proxies `/api/` and `/health`
to the FastAPI backend. The backend container runs Alembic before Uvicorn.
SQLite and ChromaDB are persistently bind-mounted under `backend/data`.
The MCP server remains a separate stdio process behind an internal token and is
not publicly routed. Docker health checks use `/health/ready`, and container
recreation does not reset application data.
