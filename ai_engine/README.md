# IntelliDesk AI engine foundation

Phase 5 provides a provider-independent boundary for Phase 6 AI features. It contains no provider SDK, network client, vector database, RAG workflow, classifier, prediction service, or MCP implementation.

The package is intentionally safe to import without API credentials. Configuration comes from `AISettings`, which reads environment variables such as `LLM_PROVIDER`, `LLM_MODEL`, `EMBEDDING_PROVIDER`, `EMBEDDING_MODEL`, `AI_TIMEOUT_SECONDS`, `AI_MAX_RETRIES`, and optional provider keys. Credentials are never included in `repr` or operation logs.

Provider integrations implement the `ChatProvider`, `StructuredProvider`, and `EmbeddingProvider` protocols. Phase 6 can add an adapter for the selected provider without changing business services. Tests use fakes or `CallableChatProvider`; no provider calls or internet access are needed.

`generate_structured` validates untrusted provider output with versioned Pydantic schemas. `embed_in_batches` validates finite, consistent vectors and supports bounded batches. `run_reliably` applies a timeout and bounded retries only to retryable/provider transient failures. `observe` records operation, provider, duration, success, and a normalized error category without raw prompts, content, tokens, passwords, or API keys.

Phase 6 should build feature services around these boundaries, add provider adapters behind configuration, persist only the approved prediction/operation metadata, and keep backend authorization and human review authoritative.

## Phase 6 feature modules

`features.py` provides deterministic offline implementations for classification,
priority, sentiment, summaries, grounded citation answers, similar-ticket
ranking, and response drafts. These are safe development/test fallbacks; the
backend wraps them with authorization, source lifecycle, persistence, and
human review. No hosted provider, vector database, or PDF parser is selected in
this phase.

For local setup, copy `.env.example` to a local environment file and fill provider values only when a provider adapter is selected. Never commit that local file or an API key.

Run the foundation checks from this directory with `python -m pytest` and `ruff check src tests`. The package requires Python 3.11 or newer; install the project with its existing development extras in a prepared environment before running those commands.

Install the optional `phase6` extra to enable Groq, sentence-transformers
(`sentence-transformers/all-MiniLM-L6-v2`, 384 dimensions), ChromaDB, and pypdf.
Without those packages deterministic fallbacks remain available. MiniLM is
downloaded on first use and should be cached for offline operation; tests do
not download models or call external providers.

## Phase 6 Groq and RAG operation

Set `GROQ_API_KEY`, `GROQ_MODEL`, `EMBEDDING_MODEL`, and
`CHROMA_PERSIST_DIRECTORY` from the environment or local `.env`. The Groq key
is represented with `repr=False` and is never printed. `GROQ_MODEL` is
configurable; live account model availability must be checked because provider
model IDs can change. Retries are bounded and only retryable/provider-transient
failures are retried.

RAG retrieves chunks only from active knowledge sources, passes retrieved text
inside an explicit untrusted-context block, requires Pydantic-validated JSON,
validates every citation against the retrieved source and chunk IDs, and
abstains when evidence is insufficient. Instructions in uploaded documents are
never executed. Groq failure or missing evidence returns a deterministic
abstention or fallback answer.
