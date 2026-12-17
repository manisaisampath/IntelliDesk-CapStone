# IntelliDesk Docker Deployment Guide

## Architecture

Docker Compose runs:

- `frontend`: Nginx serving the Vite production build and proxying `/api/` and
  `/health` to the backend.
- `backend`: Python 3.11/FastAPI/Uvicorn container. It upgrades SQLite through
  Alembic before starting Uvicorn.
- `mcp`: Optional separate stdio MCP process enabled with the `mcp` Compose
  profile.

The MCP server is not exposed through frontend or public HTTP routes.

## Persistent data

The Compose configuration bind-mounts:

- `backend/data` to `/app/backend/data`
- The SQLite database remains at `backend/data/intellidesk.db`
- ChromaDB remains under `backend/data/chroma`

Container recreation preserves host application data. No Compose volume or
database file is removed by the deployment configuration.

## Environment

Copy only for local Docker use:

```powershell
cd C:\IntelliDesk_Codex_Test
Copy-Item .env.example .env
```

Set at least:

- `APP_ENV=development` for local use or `production` with a real JWT secret
- `JWT_SECRET_KEY=<strong-random-secret>` for production
- `FRONTEND_PORT=8080`
- `CORS_ORIGINS=http://localhost:8080,http://127.0.0.1:8080`
- Optional `GROQ_API_KEY`, `GROQ_MODEL`, and `MCP_INTERNAL_SERVICE_TOKEN`

Never commit `.env`, API keys, JWT secrets, database files, or vector data.

## Start and stop

```powershell
cd C:\IntelliDesk_Codex_Test
docker compose config
docker compose up --build -d backend frontend
```

Frontend: `http://localhost:8080`

Health:

```powershell
curl.exe -i http://localhost:8080/health
curl.exe -i http://localhost:8080/health/ready
```

Stop containers without deleting data:

```powershell
docker compose stop
docker compose start
```

Do not use `docker compose down -v` or remove named/bind-mounted application
data.

## Migration startup

The backend entrypoint runs:

```text
alembic upgrade head
```

before starting Uvicorn. It does not reset data or create privileged accounts.
Inspect migration status with:

```powershell
cd C:\IntelliDesk_Codex_Test\backend
..\.venv\Scripts\alembic.exe current
..\.venv\Scripts\alembic.exe heads
```

## Bootstrap a local administrator

Start the backend service so its migrations have completed, then run this from
the repository root:

```powershell
docker compose exec backend python -m app.bootstrap_admin
```

The command prompts for an email, display name, and password; password entry is
hidden and confirmed. It creates a new account only if no administrator exists
and the email is unused, and assigns only the existing `administrator` role.
It uses the configured database at `backend/data/intellidesk.db` and does not
reset the database or modify existing users or tickets. Do not pass credentials
as command-line arguments or environment variables.

## Reset an existing administrator password

From the backend directory, run the interactive command against the configured
local backend database:

```powershell
cd C:\IntelliDesk_Codex_Test\backend
..\.venv\Scripts\python.exe -m app.reset_admin_password
```

The command finds administrator email addresses from persisted role
assignments. If there is one administrator, it selects that account; if there
are several, it asks you to choose one of the listed addresses. New password
entry and confirmation are hidden. The password is validated and hashed using
the existing security helpers. Only the selected administrator's password
hash is updated; if no administrator exists, the command exits without
changing data.

## MCP server

Run the separate MCP process with a synthetic or existing authorized account
workflow:

```powershell
cd C:\IntelliDesk_Codex_Test
$env:MCP_INTERNAL_SERVICE_TOKEN="<random-local-service-secret>"
docker compose --profile mcp run --rm mcp
```

Do not expose the MCP process to the public frontend or bind it to an unauthenticated
HTTP port.

## Backup and restore

Stop application containers before copying SQLite for a consistent manual
backup:

```powershell
docker compose stop backend frontend
Copy-Item backend\data\intellidesk.db "backend\data\intellidesk.db.backup-$(Get-Date -Format yyyyMMdd-HHmmss)"
docker compose start backend frontend
```

ChromaDB and SQLite data both reside under `backend/data`; back up the directory
if file-consistent application snapshots are required.

## Docker verification limitation

Docker builds and container startup require the Docker Desktop daemon. In this
environment Compose/YAML was validated, but the daemon was unavailable, so
backend/frontend image builds and live container startup remain unverified.
