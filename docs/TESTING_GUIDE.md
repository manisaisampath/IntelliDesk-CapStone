# IntelliDesk Testing Guide

## Backend

```powershell
cd C:\IntelliDesk_Codex_Test
.\.venv\Scripts\python.exe -m ruff format backend/app tests scripts
.\.venv\Scripts\python.exe -m ruff check backend/app tests scripts
.\.venv\Scripts\python.exe -m pytest tests -q
.\.venv\Scripts\python.exe -m pytest tests -q --cov=backend/app --cov=ai_engine/src/intellidesk_ai --cov-report=term-missing
```

Coverage includes backend and AI package code exercised by the root test suite.
It is an automated measurement, not a claim that every live provider or UI
branch is production-tested.

## AI engine

```powershell
cd C:\IntelliDesk_Codex_Test\ai_engine
..\.venv\Scripts\python.exe -m ruff check src tests
..\.venv\Scripts\python.exe -m pytest tests -q
```

Ordinary tests use deterministic providers and synthetic records. They do not
require Groq credentials.

## Frontend

```powershell
cd C:\IntelliDesk_Codex_Test\frontend
npm run lint
npm run format:check
npm run test -- --run
npm run build
npm run test:e2e
```

## Playwright

The Playwright suite uses mocked API responses and synthetic UI data. It
does not seed privileged accounts or write application records. Traces and
screenshots are retained for failed tests.

## Performance

```powershell
cd C:\IntelliDesk_Codex_Test
.\.venv\Scripts\python.exe scripts\phase8_benchmarks.py
```

## Security

Do not run `npm audit fix --force`. Review findings and apply surgical dependency
updates only. Keep API keys and JWT secrets in local environment configuration,
never in browser code or documentation.

## Docker validation

```powershell
cd C:\IntelliDesk_Codex_Test
docker compose config
docker build -f backend/Dockerfile -t intellidesk-backend:phase9 .
docker build -f frontend/Dockerfile -t intellidesk-frontend:phase9 ./frontend
docker compose up --build -d backend frontend
curl.exe -i http://localhost:8080/health
curl.exe -i http://localhost:8080/health/ready
```

Do not remove existing containers or volumes with `down -v`.
