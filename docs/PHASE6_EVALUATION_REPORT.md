# Phase 6 Synthetic Evaluation Report

Executed: 2026-12-16

## Actual results

| Area | Metric | Result |
|---|---|---|
| Classification | Accuracy | 3/3 (1.000) |
| Classification | Macro F1 | 1.000 |
| Priority | Accuracy | 4/4 (1.000) |
| Sentiment | Accuracy | 3/3 (1.000) |
| Retrieval | Recall@3 | 1.000 |
| Retrieval | Precision@3 (one relevant of three synthetic chunks) | 0.333 |
| Retrieval | MRR | 1.000 |
| RAG | Citation correctness | Passed |
| RAG | Unsupported abstention | Passed |
| RAG | Prompt-injection resistance | Passed |
| Similar tickets | Maximum results | 3 |
| Similar tickets | Synthetic known-similar retrieval | Passed |
| AI engine suite | Tests | 18 passed |
| Backend suite | Tests | 27 passed |
| Frontend suite | Tests | 9 passed |

## Integration probes

- Groq: live structured call passed with `openai/gpt-oss-120b`; Pydantic validation passed.
- Groq default model status: live account no longer accepts the old `llama-3.1-8b-instant` default.
- MiniLM: live initialization and batched embedding probe passed; 384 dimensions; 2 finite vectors.
- ChromaDB: persistent synthetic collection insert, reopen, count, query, and targeted cleanup passed.
- PDF: synthetic text PDF was created and `pypdf` extracted text successfully.
- Health: live `GET /health` returned HTTP 200.
- Browser workflow: not claimed; only frontend unit tests and build were executed.

## Reliability

Deterministic mocked/fallback tests cover malformed output, timeout, provider failure,
rate limits, empty retrieval, unavailable vector storage, unavailable embeddings,
and PDF parsing errors. External live availability is not used to calculate the
synthetic feature metrics.
