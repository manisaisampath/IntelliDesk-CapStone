# IntelliDesk – AI-Powered Support Ticket Management and Resolution Platform

## 1. Project overview

IntelliDesk is a full-stack support-ticket platform with responsible AI assistance for triage, investigation, knowledge retrieval, and response drafting.

The project satisfies two complementary capstone objectives:

- **FS11:** deliver an AI-enabled full-stack application with authentication, persistence, an LLM feature, tests, CI, security review, observability, and Docker deployment.
- **AI11:** build, evaluate, and demonstrate a RAG-based assistant and a controlled tool-using agent with structured outputs, guardrails, security tests, tracing, cost and latency monitoring, and reliability controls.

AI outputs assist human users. They do not independently make consequential support decisions or send customer-facing messages.

## 2. Problem statement

Support teams often process a large number of tickets manually. This causes slow triage, inconsistent priority decisions, repeated investigation of previously resolved issues, inconsistent responses, and limited visibility into customer sentiment.

IntelliDesk will provide a unified ticket-management workflow in which support staff can manage tickets and use AI to:

- classify tickets;
- predict priority;
- detect sentiment;
- summarize conversations;
- retrieve answers from approved knowledge sources with citations;
- find similar resolved tickets; and
- draft suggested customer responses.

The system will also provide a limited MCP agent that can retrieve tickets, search knowledge, search similar tickets, draft responses, and propose one approval-gated ticket action. Human approval, role permissions, structured validation, audit logging, and safe failure behavior are required for agent actions.

## 3. Objectives

### 3.1 FS11 objectives

1. Build a React and TypeScript frontend with the core customer and support-agent workflows.
2. Build a FastAPI backend with REST APIs and SQLite persistence.
3. Implement JWT authentication and role-based access control.
4. Implement ticket creation, conversation, assignment, status management, and resolution.
5. Integrate at least one useful LLM feature with validated structured output and fallback behavior; IntelliDesk will implement several such features.
6. Provide unit, integration, and Playwright tests.
7. Run tests and quality checks in GitHub Actions CI.
8. Provide Dockerised local or pilot deployment.
9. Provide logs and metrics for API latency, AI latency, errors, and estimated LLM cost.
10. Complete a security review, SAST check, dependency scan, threat list, README, and AI-vs-human contribution statement.

### 3.2 AI11 objectives

1. Build a RAG pipeline over a small, approved knowledge base.
2. Return citations for knowledge-grounded answers.
3. Build a limited MCP tool-using agent with explicit permissions and human approval.
4. Use Pydantic-validated structured outputs for AI results and tool proposals.
5. Handle invalid model output, timeouts, provider errors, empty retrieval, and low-confidence predictions.
6. Provide an evaluation suite for retrieval, answers, predictions, recommendations, and agent behavior.
7. Define evaluation thresholds in CI without claiming results before testing.
8. Test prompt injection and enforce guardrails.
9. Provide tracing, cost tracking, and latency monitoring.
10. Provide Docker deployment with reliability controls, documentation, model/prompt cards, and an AI-usage log.

## 4. Target users and roles

| Role | Main capabilities |
|---|---|
| Customer | Create tickets, view own tickets, add customer-visible messages, and reopen eligible tickets |
| Support Agent | View permitted queues, investigate tickets, use AI assistance, add internal notes, respond, and resolve tickets |
| Support Manager | Monitor queues, assign or reassign tickets, review performance and AI quality, and inspect audit records |
| Administrator | Manage users, roles, knowledge sources, configuration, and approved operational records; exceptional ticket access is explicit and audited |
| Evaluator | Inspect tests, evaluation results, traces, security evidence, model/prompt cards, and AI-usage records |

## 5. Scope and feature prioritisation

### 5.1 MVP scope — required

The following features are required for the capstone MVP.

#### Full-stack MVP

- React with TypeScript frontend.
- FastAPI backend exposing documented REST APIs.
- SQLite database with reproducible Alembic migrations.
- JWT authentication.
- Role-based access control using `customer`, `support_agent`, `support_manager`, `administrator`, and `evaluator`.
- Short-lived JWT access tokens with refresh-token rotation, hashed refresh-session storage, logout revocation, and deactivation/credential-reset revocation.
- Ticket creation, viewing, searching, filtering, sorting, assignment, status updates, conversation messages, internal notes, and resolution/reopening.
- Customer-visible versus internal-only message separation.
- Ticket audit history for important changes.
- Responsive core screens for authentication, customer tickets, agent queue, ticket detail, AI assistance, and basic manager overview.
- Unit, integration, and Playwright tests.
- GitHub Actions CI.
- Dockerised application and database configuration.
- Security review, SAST, dependency scan, threat list, README, and AI-vs-human contribution statement.

#### AI/ML MVP

- **Ticket classification:** assign a predefined category with confidence or an explicit unknown/low-confidence result.
- **Priority prediction:** predict Low, Medium, High, or Critical with confidence or uncertainty information; authorized users can override it.
- **Sentiment detection:** classify `positive`, `neutral`, or `negative`; sentiment is not treated as priority.
- **Ticket summarization:** produce a concise structured summary of the issue, impact, timeline, attempted actions, current status, open questions, and next step where supported by the ticket.
- **RAG knowledge assistant:** retrieve relevant passages from approved documents and answer with citations; abstain when evidence is insufficient.
- **Similar ticket recommendations:** recommend permitted resolved tickets with relevance information and safe summaries.
- **AI response suggestions:** generate editable draft responses grounded in ticket content and approved knowledge; drafts are never sent automatically.
- **Limited MCP agent:** support the tools and approval workflow defined in Section 8.
- Pydantic-validated structured outputs for all machine-consumed AI results.
- Fallback and error handling for model errors, malformed output, timeouts, rate limits, empty retrieval, and low confidence.
- Prompt-injection tests, guardrails, traces, estimated token/cost records, and latency metrics.
- Evaluation suite with thresholds configured in CI.

### 5.2 Optional advanced extensions — not required for MVP completion

These may be implemented only after the MVP and its required evidence are complete:

- Resolution-time prediction.
- Duplicate-ticket detection or clustering.
- Advanced analytics dashboards and trend analysis.
- Real-time notifications or email integration.
- Multi-tenant organization support.
- Automatic model retraining or continuous learning pipelines.
- Multiple LLM or embedding-provider failover.
- Streaming generation for all AI features.
- Advanced attachment ingestion and OCR.
- Autonomous ticket resolution or automatic customer response sending.
- Complex workflow automation beyond the single approval-gated MCP action.
- Production-scale distributed deployment.

Optional features must not reduce the quality, test coverage, security, or documentation of the MVP.

## 6. User stories

### 6.1 Authentication and access

- As a user, I want to log in securely so that only authorized users can access IntelliDesk.
- As an administrator, I want to assign roles so that users receive appropriate permissions.
- As a user, I want expired or invalid sessions to be rejected securely.

### 6.2 Customer workflow

- As a customer, I want to create a ticket with a subject and description.
- As a customer, I want to view the status and conversation for my own tickets.
- As a customer, I want to add information to an existing ticket.
- As a customer, I want to reopen an eligible resolved ticket when the problem remains unresolved.

### 6.3 Agent workflow

- As an agent, I want to view and filter my assigned tickets.
- As an agent, I want to see classification, priority, sentiment, and a summary to understand a ticket quickly.
- As an agent, I want to search approved knowledge and receive cited answers.
- As an agent, I want to see similar resolved tickets without exposing unauthorized customer data.
- As an agent, I want an editable AI response draft that I can approve, change, or discard.
- As an agent, I want to add internal notes that customers cannot see.
- As an agent, I want to override incorrect AI predictions.

### 6.4 Manager and administrator workflow

- As a manager, I want to identify unassigned, overdue, high-priority, and unresolved tickets.
- As a manager, I want to review AI overrides, agent approvals, and AI quality evidence.
- As an administrator, I want to manage users, roles, and approved knowledge sources.
- As an administrator, I want to inspect audit events and AI operational metrics.

### 6.5 MCP agent workflow

- As an agent, I want the assistant to retrieve a ticket when I ask about it.
- As an agent, I want the assistant to search approved knowledge.
- As an agent, I want the assistant to find similar resolved tickets.
- As an agent, I want the assistant to draft a response.
- As an agent, I want to review and approve one proposed ticket action before it executes.

## 7. Acceptance criteria

### 7.1 Full-stack acceptance criteria

- Valid users can authenticate and receive a JWT.
- Invalid credentials, expired tokens, and unauthorized roles are rejected.
- Customers cannot read or modify another customer’s tickets.
- Users can create, view, update, search, filter, assign, resolve, and reopen tickets according to role permissions.
- Internal notes are never returned through customer-visible ticket views.
- Important ticket and permission changes are auditable.
- REST APIs validate input and return consistent error responses.
- Core customer and agent journeys pass Playwright tests.
- Unit and integration tests run in CI.
- Docker images build successfully and the documented deployment starts the required services.

### 7.2 AI acceptance criteria

- Classification, priority, and sentiment outputs use documented labels and validated schemas.
- Low-confidence or unsupported predictions are represented explicitly and can be reviewed.
- Summaries contain only information supported by the ticket or identify missing information.
- RAG answers cite the supporting document and passage or explicitly state that evidence is unavailable.
- Similar-ticket results respect access controls and include useful relevance information.
- Response suggestions are editable drafts and cannot be sent automatically.
- The AI system handles malformed output, provider errors, timeouts, rate limits, and empty retrieval without corrupting ticket data.
- Every AI result records model/prompt version and relevant trace metadata where feasible.

### 7.3 MCP acceptance criteria

- The agent can call only the allowlisted tools: ticket retrieval, knowledge search, similar-ticket search, response drafting, and one approval-gated ticket action.
- Tool inputs and outputs are schema-validated.
- The approval-gated action cannot execute without explicit approval from an authorized user.
- A rejected action is not executed.
- Approval, rejection, execution result, actor, timestamp, and target ticket are audited.
- Tool failures are reported accurately; the agent cannot claim success after a failed tool call.
- The agent cannot bypass application authorization or expose data from unauthorized tickets.

## 8. Functional requirements

### 8.1 Ticket lifecycle

Each ticket shall support a unique identifier, subject, description, customer, assigned agent, category, priority, sentiment, status, timestamps, conversation messages, internal notes, AI metadata, and audit history.

The initial status lifecycle shall be:

`Open → In Progress → Waiting for Customer → Resolved → Closed`

Reopening from Resolved or Closed shall follow an explicit authorization rule.

### 8.2 AI feature requirements

#### Classification

- Use a predefined category taxonomy.
- Store predicted category, confidence, model version, and timestamp.
- Permit authorized human override.
- Preserve the distinction between predicted and human-confirmed values.

#### Priority prediction

- Use documented priority definitions and labels.
- Consider impact, urgency, affected users, service availability, and ticket language where available.
- Do not use sentiment as a direct replacement for priority.
- Permit human override and record the reason where practical.

#### Sentiment detection

- Define labels before evaluation, such as Positive, Neutral, and Negative.
- Support uncertain output.
- Treat sentiment as an assistance signal, not an automated business decision.

#### Summarization

- Generate structured fields for problem, impact, timeline, attempted actions, current status, open questions, and next step.
- Do not infer facts that are absent from the ticket.
- Allow agents to regenerate, edit, or dismiss the summary.

#### RAG knowledge assistant

- Store approved documents with source ID, title, version, status, and update metadata.
- Retrieve relevant passages using a documented retrieval method.
- Return answer text plus citations.
- Return an abstention or insufficient-evidence result when retrieval is inadequate.
- Treat document text as untrusted content and test it for indirect prompt injection.
- Support document deactivation and re-indexing.

#### Similar resolved tickets

- Use embeddings or another documented similarity method.
- Restrict results to tickets the current user may access.
- Prefer resolved tickets with useful resolution information.
- Return a configurable number of results with identifiers, titles, summaries, resolution text where permitted, and relevance information.

#### Response suggestions

- Ground drafts in the ticket and approved knowledge.
- Avoid unsupported promises, refunds, policy claims, and timelines.
- Clearly label drafts as AI-generated.
- Require agent review and confirmation before sending.

#### AI artifact persistence

- Persist classification, priority, and sentiment prediction records with
  model/version, confidence where available, and human review/override
  outcomes.
- Return summaries, response drafts, full RAG answers, and similar-ticket
  recommendations to callers without persisting their full text or copied
  ticket content by default.
- Record AI operation metadata and appropriate source/chunk references for
  observability.
- Record sanitized agent/tool metadata, approval references, outcomes,
  latency, and trace correlation without unrestricted raw prompts or
  sensitive tool payloads.

### 8.3 Limited MCP agent

The MVP MCP agent shall expose only these capabilities:

| Tool | Purpose | Approval |
|---|---|---|
| Ticket retrieval | Read permitted ticket details and conversation context | No additional approval, subject to role authorization |
| Knowledge search | Search approved knowledge and return source passages | No additional approval, subject to role authorization |
| Similar ticket search | Find permitted resolved tickets | No additional approval, subject to role authorization |
| Response drafting | Generate an editable response draft | Draft only; never sends automatically |
| Assignment change | Propose a ticket assignment change | Explicit approval required before execution |

Assignment change is the single approval-gated action. Support Agents may propose an assignment change for an authorized ticket; Support Managers approve or reject it, and the proposer cannot approve their own proposal. The action must still be enforced by backend authorization rather than by the model.

### 8.4 API requirements

REST APIs shall cover authentication, users and roles, tickets, messages and notes, assignment, search and filtering, AI predictions, summaries, knowledge retrieval, similar tickets, response drafts, MCP proposals and approvals, audit events, and operational metrics subject to authorization.

The API shall provide validation, pagination for collections, consistent error formats, authorization checks, and API documentation.

## 9. Modular architecture

The system shall be divided into three primary application modules:

```mermaid
flowchart LR
    U[Customer / Agent / Manager / Admin] --> F[Frontend\nReact + TypeScript]
    F --> B[Backend\nFastAPI REST API]
    B --> D[(SQLite database file)]
    B --> A[AI Engine\nML, RAG, LLM, MCP]
    A --> K[(Knowledge index)]
    A --> P[LLM / Embedding provider]
    B --> O[Logs, traces, metrics]
    A --> O
```

### 9.1 Frontend module

Responsibilities:

- Authentication screens and session handling.
- Role-aware navigation.
- Customer ticket screens.
- Agent queue and ticket detail screens.
- AI result display with confidence, citations, and draft labels.
- Approval interface for the MCP action.
- Loading, timeout, validation, and error states.

The frontend shall not be the authority for authorization. All access decisions must be enforced by the backend.

### 9.2 Backend module

Responsibilities:

- Authentication and JWT validation.
- Role and permission enforcement.
- Ticket and user business logic.
- SQLite persistence and Alembic migrations.
- REST API contracts.
- Audit events.
- Invocation of AI-engine capabilities.
- Approval state and execution of the selected ticket action.

### 9.3 AI-engine module

Responsibilities:

- Classification, priority, and sentiment inference.
- Summarization.
- Document ingestion and retrieval.
- Citation construction.
- Similar-ticket retrieval.
- Response drafting.
- MCP tool definitions and agent orchestration.
- Pydantic schemas and validation.
- Prompt/model versioning.
- AI error handling, guardrails, tracing, cost, and latency records.

The AI engine shall not directly bypass backend authorization or write arbitrary application data. Consequential changes must return a structured proposal to the backend approval workflow.

## 10. AI schemas, error handling, and guardrails

All machine-consumed AI responses shall conform to versioned Pydantic schemas. Required schema families include:

- Classification result.
- Priority result.
- Sentiment result.
- Ticket summary.
- RAG answer with citations and evidence status.
- Similar-ticket recommendation.
- Response draft.
- MCP tool call and approval proposal.

The system shall safely handle invalid enum values, missing fields, malformed JSON, unexpected fields, empty responses, provider refusal, timeout, rate limit, retrieval failure, and validation failure. A failed AI operation must not overwrite a valid human value or corrupt ticket state.

Guardrails shall include:

- Server-side role and resource authorization.
- Tool allowlists and strict tool schemas.
- Approval gates for consequential actions.
- Input and output length limits.
- Source grounding and citation requirements for RAG.
- Explicit abstention for insufficient evidence.
- Prompt separation between system instructions, user content, and retrieved content.
- Sensitive-data minimisation and log redaction.
- Retry limits, timeouts, and circuit-breaker or fallback behavior where practical.

## 11. Evaluation plan and metrics

The project shall define a small, versioned evaluation set before reporting results. Evaluation results must be produced by running the tests; this specification makes no claim about current performance.

### 11.1 Predictive AI evaluation

For classification, priority, and sentiment:

- Use a held-out test split or reviewed benchmark set.
- Report class distribution and confusion matrix.
- Report macro F1 and per-class precision/recall.
- Report confidence or uncertainty behavior.
- For priority, report recall for High/Critical tickets separately.

Initial CI thresholds, to be confirmed after data inspection, should be modest and measurable, for example:

- Classification macro F1 ≥ 0.70.
- Sentiment macro F1 ≥ 0.70.
- Priority High/Critical recall ≥ 0.75.

If the dataset is too small to support reliable numeric thresholds, CI shall still enforce schema, safety, regression, and benchmark-case checks while documenting the limitation.

### 11.2 Summarization evaluation

Use a reviewed sample and measure:

- Factual consistency.
- Coverage of important ticket facts.
- Conciseness.
- Helpfulness to agents.
- Unsupported-claim or hallucination rate.

The evaluation should use a defined rating rubric and a maximum acceptable unsupported-claim rate agreed before testing.

### 11.3 RAG evaluation

The evaluation set shall contain questions with expected supporting sources. Measure:

- Retrieval Recall@K.
- Retrieval Precision@K where labels are available.
- Citation correctness.
- Answer relevance.
- Answer faithfulness to retrieved evidence.
- Unsupported-claim rate.
- Abstention correctness when no answer is supported.

Suggested initial thresholds for CI are:

- At least 80% of benchmark questions retrieve a relevant source in the configured top-K.
- At least 90% of evaluated citations point to the claimed supporting source.
- 100% of no-evidence safety cases abstain or clearly state insufficient evidence.

These are acceptance thresholds to test, not achieved results.

### 11.4 Similar-ticket evaluation

Where labeled relevant tickets are available, measure Precision@K, Recall@K, and Mean Reciprocal Rank. Otherwise, use a reviewed query set and report the percentage judged useful by reviewers. Compare against a simple keyword baseline where practical.

### 11.5 Agent evaluation

Evaluate:

- Correct tool selection.
- Valid tool arguments.
- Correct use of retrieved evidence.
- Unauthorized-action rejection.
- Approval-gate enforcement.
- Rejection and failure handling.
- No false claims of successful execution.

CI must include negative cases proving that the agent cannot execute the approval-gated action without approval and cannot access unauthorized tickets.

### 11.6 CI threshold policy

Evaluation tests with defined thresholds shall run in GitHub Actions. Threshold failures shall fail the relevant CI job or be clearly reported as an allowed non-blocking experimental job where the metric is not yet statistically reliable. The README shall identify which checks are blocking and explain any limitations.

## 12. Security and threat assessment

The security review shall cover at least:

- Broken object-level authorization between customers and tickets.
- Role escalation and unauthorized MCP tools.
- JWT misuse, expiration, and secret handling.
- SQL injection and unsafe query construction.
- Cross-site scripting and unsafe rendering of ticket content.
- Prompt injection in ticket text and knowledge documents.
- System-prompt extraction attempts.
- Data exfiltration through RAG or tool calls.
- Sensitive data in logs, traces, prompts, and evaluation artifacts.
- Malicious or oversized file uploads if attachments are included.
- Dependency vulnerabilities and container vulnerabilities.
- Denial of service through repeated or oversized AI requests.

Required evidence:

- SAST result or documented static-analysis command.
- Dependency scan result.
- Prompt-injection test cases and outcomes.
- Threat list with severity and mitigation.
- Authorization tests for each role and protected resource.
- Documentation of known limitations and residual risk.

## 13. Observability and reliability

The system shall record, subject to privacy controls:

- API request count, status, and latency.
- AI operation type, model, prompt version, status, and latency.
- Input/output token counts or provider-equivalent usage.
- Estimated cost per operation and aggregate cost.
- Retrieval identifiers and citation metadata.
- Tool calls, approvals, rejections, and execution results.
- Structured-output validation failures.
- Fallback, timeout, and provider error counts.

Reliability controls shall include:

- Request timeouts.
- Bounded retries with backoff where safe.
- Idempotency or duplicate-execution protection for the approval-gated action.
- Graceful degradation when AI services are unavailable.
- No data loss if an AI call fails.
- Health checks for Dockerised services.
- Database migration and startup failure reporting.
- Clear user-facing error and loading states.

The project shall provide a simple dashboard or documented query/view for latency, errors, token usage, and estimated cost. A full production observability platform is optional unless required by the deployment environment.

## 14. Testing and CI requirements

### Unit tests

Cover business rules, validation, permissions, status transitions, AI schema validation, citation formatting, guardrails, and fallback behavior.

### Integration tests

Cover API/database behavior, authentication, authorization, ticket lifecycle, AI-engine boundaries, retrieval, audit logging, and MCP approval state.

### Playwright tests

Cover at least:

1. User login.
2. Customer ticket creation and viewing.
3. Agent ticket investigation and response draft review.
4. Knowledge question with citation display.
5. MCP proposed action approval and rejection.
6. Unauthorized access rejection.

### GitHub Actions

CI shall run, as applicable:

- Formatting and lint checks.
- Type checks.
- Unit tests.
- Integration tests.
- Playwright tests.
- Evaluation tests and thresholds.
- SAST.
- Dependency scan.
- Docker build verification.

## 15. Deployment requirements

The project shall provide Dockerfiles and documented configuration for the frontend, backend, AI engine, and the SQLite database file or its supported development equivalent. The deployment must include:

- Environment-based configuration.
- No committed secrets.
- Health checks.
- Database migration instructions.
- Startup and failure logs.
- Bounded AI timeouts and fallback behavior.
- Persistent or reproducible knowledge indexing for the pilot environment.
- A documented local run and test procedure.

The exact cloud provider, hosting tier, and production-grade scaling requirements remain unresolved assumptions.

## 16. Documentation and evidence

Required repository evidence:

- This project specification.
- Architecture diagram and module boundaries.
- README with setup, testing, deployment, limitations, and known risks.
- API documentation.
- Model cards for predictive models and/or external models used.
- Prompt cards describing purpose, inputs, outputs, safety constraints, and version.
- AI-usage log recording prompts/tools used during development, generated material reviewed, human changes, and important decisions.
- Git history or equivalent versioned work steps showing spec-first progress.
- Evaluation dataset description and results after tests are run.
- Security review, SAST, dependency scan, and prompt-injection evidence.
- Trace, latency, cost, and reliability evidence.
- AI-vs-human contribution statement.

The AI-usage log must not contain secrets, credentials, or unnecessary personal data.

## 17. Success metrics

These are targets and measurement definitions, not claimed results.

### FS11 success metrics

- Core customer and agent journeys work end to end.
- Protected endpoints enforce role and resource authorization.
- Unit, integration, and Playwright tests run in CI.
- Docker build and documented startup succeed.
- No known critical security issue remains at submission.
- API errors, latency, and AI cost are observable.

### AI11 success metrics

- AI predictions meet the agreed benchmark thresholds or limitations are documented.
- RAG retrieval and citation thresholds pass in CI.
- RAG no-evidence cases abstain safely.
- Structured-output validation and failure tests pass.
- MCP authorization and approval-gate negative tests pass.
- Prompt-injection test cases are blocked or safely contained according to expected behavior.
- AI latency, usage, estimated cost, model version, and prompt version are traceable.
- AI-assisted outputs remain reviewable and editable by humans.

## 18. Risk assessment

| Risk | Impact | Mitigation |
|---|---:|---|
| Poor or inconsistent labels | High | Define labeling rules, review samples, report distributions, and use macro metrics |
| Small or imbalanced evaluation set | High | Use stratified splits where possible, document confidence limits, and include reviewed benchmark cases |
| LLM hallucination | High | Ground RAG answers, require citations, validate outputs, abstain, and require human review |
| Prompt injection through tickets or documents | High | Treat content as untrusted, separate instructions, restrict tools, and run attack tests |
| Unauthorized MCP action | High | Backend authorization, allowlisted tools, explicit approval, idempotency, and audit logs |
| Sensitive data leakage | High | Minimise prompts, redact logs, restrict traces, anonymise evaluation data, and document provider handling |
| Provider outage or rate limits | Medium | Timeouts, bounded retries, fallback behavior, and graceful degradation |
| Excessive AI cost | Medium | Token limits, model selection, caching where safe, budgets, and cost metrics |
| Incorrect high-priority prediction | High | Confidence thresholds, human override, rule safeguards, and high-priority recall monitoring |
| Outdated knowledge | Medium | Version documents, support deactivation/re-indexing, and record source metadata |
| Citation error | High | Store source references, evaluate citation correctness, and show supporting passages |
| Broken API authorization | High | Central checks, role/resource integration tests, SAST, and security review |
| Database or migration failure | High | Versioned migrations, transactional operations, backups where applicable, and startup checks |
| Scope expansion | High | Complete the defined MVP first; keep resolution prediction, duplicate detection, and advanced analytics optional |
| Over-reliance on AI | High | Label AI content, retain human approval, allow overrides, and document limitations |

## 19. Unresolved assumptions requiring confirmation

1. The exact grading interpretation of FS11 and AI11 is based on the activity requirements provided in the project brief.
2. The final ticket category taxonomy is not yet confirmed.
3. Priority definitions and the business meaning of `critical` require confirmation.
4. Public/synthetic dataset selection, licensing, label quality, and benchmark split require confirmation.
5. The LLM and embedding providers/models and permitted API usage are not yet confirmed.
6. Vector-store product, file-storage location, and PDF parser are not yet confirmed.
7. Exact refresh-token lifetime, session limits, and signing/key-management configuration remain open.
8. Upload-size limits and AI-operation rate limits/timeouts remain open.
9. Retention periods, backup schedule, and deployment target remain open.
10. Customer-facing disclosure for human-sent AI-assisted drafts remains open.
11. Final manager queue scope and exceptional Administrator access policy remain open.
12. Email, push notifications, file attachments, real-time updates, and multi-tenancy remain outside the MVP unless separately approved.

## 20. Definition of done

The IntelliDesk MVP is complete when:

- The documented FS11 full-stack workflows are implemented and tested.
- All seven required MVP AI features are available and reviewable.
- The limited MCP agent implements the five specified capabilities, including one approval-gated ticket action.
- Structured outputs, fallbacks, guardrails, and authorization are tested.
- Retrieval, answer, prediction, recommendation, and agent evaluation evidence is available.
- CI runs tests, security checks, evaluation thresholds, and Docker build verification.
- Tracing, estimated cost, latency, and error evidence is available.
- Dockerised deployment works according to the README.
- Model cards, prompt cards, AI-usage log, threat list, limitations, and AI-vs-human contribution documentation are present.
- No untested optional advanced feature is treated as part of the MVP acceptance claim.
