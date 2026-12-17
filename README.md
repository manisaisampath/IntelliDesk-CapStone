# IntelliDesk

IntelliDesk is a support-ticket platform for the FS11 and AI11 capstone requirements. The repository now includes the Phase 2 identity API, Phase 3 ticket-management API, and a Phase 4 responsive React frontend for their current contracts. AI, RAG, MCP, knowledge administration, and dedicated evaluator/administrator tools remain future work.

## Project documentation

- [Project specification](docs/PROJECT_SPEC.md)
- [Phase decisions](docs/DECISIONS.md)
- [System architecture](docs/ARCHITECTURE.md)
- [Database design](docs/DATABASE_DESIGN.md)
- [API design](docs/API_DESIGN.md)
- [Development plan](docs/DEVELOPMENT_PLAN.md)

## Frontend setup

The frontend uses the existing React 19, TypeScript, and Vite dependencies. From `frontend/`:

```powershell
Copy-Item .env.example .env.local
npm run dev
```

Set `VITE_API_BASE_URL` in `.env.local` to the backend API root. The default is `http://localhost:8000/api/v1`. Vite variables are public browser configuration; do not put secrets in them. The API must allow the frontend origin through its CORS configuration.

Frontend checks available in `frontend/` are `npm run lint`, `npm run format:check`, `npm test`, and `npm run build`. No additional frontend packages are required.

## Supported frontend roles and workflows

- **Customer:** register, sign in, create tickets, search/filter/paginate own tickets, view ticket details and customer-visible conversation, and send customer-visible replies.
- **Support Agent:** view the backend-authorized ticket list scoped with `assigned_to_me`, inspect tickets, send replies or internal notes, change status/priority where permitted, and view audit history when authorized.
- **Support Manager:** inspect the permitted queue, manage ticket status/priority, assign or unassign, and view audit history when authorized. Since there is no agent-directory API, assignment requires an existing support agent ID entered by the manager.
- **Administrator and Evaluator:** authenticated role-aware landing pages only. Dedicated administration and evaluation APIs are not implemented.

Backend authorization remains authoritative. The customer UI filters out internal notes even if a response unexpectedly includes them. No AI, RAG, embedding, MCP, or fabricated administrative API is called.

## Authentication and browser session limitation

The backend returns access and refresh tokens in JSON. This frontend keeps them in memory, rotates the refresh token after a `401`, and revokes the active refresh session on logout. Tokens are not written to localStorage or sessionStorage. Reloading the browser clears the in-memory session and requires the user to sign in again. The backend does not currently provide an HttpOnly-cookie session flow.

## Backend setup

The application database is local SQLite. The configured development URL is `sqlite+aiosqlite:///./data/intellidesk.db`; database files are excluded from Git. Authentication uses a configurable 15-minute JWT access-token lifetime and refresh sessions. Set `JWT_SECRET_KEY` to a strong local secret before non-test use. From `backend/`, apply migrations with `alembic upgrade head` before using registration, login, or tickets.

Backend checks include Ruff and Pytest. Use public or synthetic ticket data only.

## AI engine foundation and Phase 6 AI features

Phase 5 adds a provider-independent, dependency-light AI foundation under `ai_engine/`. Phase 6 adds offline-safe classification, priority, sentiment, structured summaries, cited active-source knowledge retrieval, similar resolved-ticket suggestions, and editable response drafts through authorized `/api/v1/tickets/{id}/ai/*` routes. Optional Phase 6 extras enable Groq, MiniLM, ChromaDB, and PDF parsing through `GROQ_API_KEY`, `GROQ_MODEL`, `EMBEDDING_MODEL`, and `CHROMA_PERSIST_DIRECTORY`. These features never auto-send drafts or overwrite human priority. See [the AI engine README](ai_engine/README.md).

## Phase 6 verification summary

The synthetic evaluation report is [docs/PHASE6_EVALUATION_REPORT.md](docs/PHASE6_EVALUATION_REPORT.md).
Backend: 27 tests passed. AI engine: 18 tests passed. Frontend: lint, format check,
build, and 9 tests passed. Groq live structured output passed with `openai/gpt-oss-120b`,
the MiniLM probe produced 384-dimensional finite vectors, ChromaDB persistence passed,
and synthetic PDF text extraction passed. No live browser verification was performed.

Use only synthetic data for Phase 6 verification. Privileged test users must be
created locally with existing role seeding or the development utility; do not
create privileged accounts automatically.

## Phase 7 MCP and approval workflow

Phase 7 adds a separate MCP server, bounded tool allowlist, controlled agent
endpoint, database-backed assignment proposals, manager approval/rejection,
auditing, and frontend approval controls. Run and test it only with synthetic
users and tickets.

Set `MCP_INTERNAL_SERVICE_TOKEN` to a local random secret before starting the
MCP server. It must be supplied only to the server and internal tool caller,
never to browser code.

```powershell
cd C:\IntelliDesk_Codex_Test\backend
$env:MCP_INTERNAL_SERVICE_TOKEN = "<random-local-service-secret>"
..\.venv\Scripts\python.exe mcp_server.py
```

See [docs/MCP_PHASE7.md](docs/MCP_PHASE7.md) for tool permissions and approval
lifecycle. Live privileged accounts must be configured manually; this project
does not create them automatically.

## Docker deployment

The project includes production backend/frontend Dockerfiles and
[docker-compose.yml](docker-compose.yml). The backend entrypoint applies
Alembic migrations before Uvicorn starts. SQLite and ChromaDB persist through
the `backend/data` bind mount.

See [docs/DEPLOYMENT_GUIDE.md](docs/DEPLOYMENT_GUIDE.md) for environment
configuration, backup/restore, health checks, MCP startup, and limitations.

## Phase 8 quality and testing

Phase 8 adds deterministic AI evaluation, backend coverage reporting,
Playwright journeys, structured API/MCP observability, performance benchmarks,
security reporting, and CI quality gates.

See [the testing guide](docs/TESTING_GUIDE.md),
[the Phase 8 evaluation report](docs/PHASE8_EVALUATION_REPORT.md), and
[the Phase 8 security report](docs/PHASE8_SECURITY_REPORT.md).
