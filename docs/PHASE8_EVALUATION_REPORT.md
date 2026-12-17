# Phase 8 Evaluation, Security and Performance Report

Executed: 2026-12-16

## Dataset

The suite uses deterministic synthetic tickets and documents. It does not call
Groq or download/host external model services. The AI fallback and routing
implementations are evaluated directly.

## AI metrics

| Area | Sample | Metric | Result |
|---|---:|---|---|
| Classification | 3 | Accuracy | 1.000 |
| Classification | 3 | Macro F1 | 1.000 |
| Priority | 4 | Accuracy | 1.000 |
| Sentiment | 3 | Accuracy | 1.000 |
| RAG retrieval | 2 | Recall@3 | 1.000 |
| RAG retrieval | 2 | Precision@3 | 0.333 |
| RAG retrieval | 2 | MRR | 1.000 |
| RAG answer | 4 cases | Supported citation, abstention, and injection checks | Passed |
| Similar ticket ranking | 2 queries | Recall@3 | 1.000 |
| Similar ticket ranking | 2 queries | Precision@3 | 0.333 |
| Similar ticket ranking | 2 queries | MRR | 1.000 |
| Agent routing | 1 suite | Knowledge, draft, and proposal tool selection | Passed |

These are small synthetic smoke metrics, not production quality estimates.
Deterministic checks are used for citations and abstention; no model-based
judge is used.

## Test and coverage results

| Suite | Result |
|---|---|
| Backend | 30 passed |
| AI engine | 20 passed |
| Frontend Vitest | 10 passed |
| Playwright Chromium | 6 passed |
| Backend and AI Ruff | Passed |
| Frontend lint/format/build | Passed |

Combined backend and AI statement coverage measured: **69%**. Coverage was
measured across `backend/app` and `ai_engine/src/intellidesk_ai`. Excluded
areas include live-provider branches, local MiniLM/Chroma downloads, MCP stdio
transport internals, and browser-only visual behavior.

## Performance

Local ASGI health benchmark, 100 requests:

- Average: 7.73 ms
- P50: 2.70 ms
- P95: 9.88 ms
- P99: 18.50 ms

Environment: Windows local Python 3.11 virtual environment, in-process ASGI.
This does not represent deployed network latency or Groq/model latency.

## Reliability

Mocked deterministic tests cover provider failures, malformed JSON, timeouts,
rate limits, unavailable embeddings/vector storage, PDF parsing failures,
empty retrieval, duplicate approvals, rejection, and self-approval.
