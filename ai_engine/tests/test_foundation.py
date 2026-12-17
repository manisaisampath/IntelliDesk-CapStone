import asyncio
import logging

import pytest
from pydantic import ValidationError

from intellidesk_ai.agent import route_agent_request
from intellidesk_ai.config import AISettings
from intellidesk_ai.embeddings import embed_in_batches, validate_embeddings
from intellidesk_ai.errors import AIError, ErrorCategory
from intellidesk_ai.llm import generate_structured
from intellidesk_ai.observability import redact
from intellidesk_ai.providers import EmbeddingProvider
from intellidesk_ai.reliability import run_reliably
from intellidesk_ai.structured import PriorityResult, validate_output


def test_settings_allow_missing_credentials_and_read_provider_configuration(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "fake")
    monkeypatch.setenv("AI_TIMEOUT_SECONDS", "4")
    settings = AISettings()
    assert settings.llm_provider == "fake"
    assert settings.llm_api_key is None
    assert settings.ai_timeout_seconds == 4
    assert "api_key" not in repr(settings)

    with pytest.raises(ValueError):
        AISettings(ai_timeout_seconds=0)


def test_structured_validation_accepts_and_rejects_untrusted_output() -> None:
    result = validate_output(PriorityResult, {"label": "high", "model_version": "test"})
    assert result.label == "high"
    with pytest.raises(AIError) as error:
        validate_output(PriorityResult, {"label": "invalid", "model_version": "test"})
    assert error.value.category == ErrorCategory.VALIDATION


def test_embedding_validation_rejects_empty_nan_and_wrong_dimensions() -> None:
    with pytest.raises(AIError):
        validate_embeddings([])
    with pytest.raises(AIError):
        validate_embeddings([[1.0, float("nan")]])
    with pytest.raises(AIError):
        validate_embeddings([[1.0], [1.0, 2.0]])


class FakeEmbedding:
    provider_name = "fake"

    async def embed(self, texts, *, model):
        return [[float(len(text)), 1.0] for text in texts]


@pytest.mark.asyncio
async def test_embeddings_batch_and_empty_input() -> None:
    vectors = await embed_in_batches(
        FakeEmbedding(), ["one", "two", "three"], model="test", batch_size=2
    )
    assert vectors == [[3.0, 1.0], [3.0, 1.0], [5.0, 1.0]]
    with pytest.raises(AIError) as error:
        await embed_in_batches(FakeEmbedding(), [], model="test")
    assert error.value.category == ErrorCategory.INVALID_INPUT


class FakeStructured:
    provider_name = "fake"

    async def generate_structured(self, messages, *, model):
        return {"label": "high", "model_version": model}


@pytest.mark.asyncio
async def test_structured_provider_contract() -> None:
    result = await generate_structured(
        FakeStructured(), PriorityResult, [{"role": "user", "content": "x"}], model="test"
    )
    assert result.label == "high"


@pytest.mark.asyncio
async def test_timeout_and_bounded_retry() -> None:
    attempts = 0

    async def transient():
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise ConnectionError("provider unavailable")
        return "ok"

    assert await run_reliably(transient, timeout_seconds=1, max_retries=2) == "ok"
    assert attempts == 3

    async def slow():
        await asyncio.sleep(0.05)

    with pytest.raises(AIError) as error:
        await run_reliably(slow, timeout_seconds=0.001, max_retries=0)
    assert error.value.category == ErrorCategory.TIMEOUT

    async def rate_limited():
        raise AIError(ErrorCategory.RATE_LIMIT, "retry later", retryable=True)

    with pytest.raises(AIError) as error:
        await run_reliably(rate_limited, timeout_seconds=1, max_retries=1)
    assert error.value.category == ErrorCategory.RATE_LIMIT

    async def permanent_failure():
        raise AIError(ErrorCategory.PROVIDER, "provider rejected request", retryable=False)

    with pytest.raises(AIError) as error:
        await run_reliably(permanent_failure, timeout_seconds=1, max_retries=3)
    assert error.value.category == ErrorCategory.PROVIDER
    assert error.value.retryable is False

    async def unexpected_provider_failure():
        raise RuntimeError("provider details must not escape")

    with pytest.raises(AIError) as error:
        await run_reliably(unexpected_provider_failure, timeout_seconds=1, max_retries=3)
    assert error.value.category == ErrorCategory.PROVIDER


def test_sensitive_values_are_redacted() -> None:
    assert redact("Bearer secret-token") == "Bearer [redacted]"
    assert redact({"password": "secret"}) == "[redacted]"


def test_protocol_import_is_dependency_free_at_runtime() -> None:
    assert EmbeddingProvider is not None
    assert logging.getLogger("intellidesk_ai")


def test_pydantic_rejects_extra_structured_fields() -> None:
    with pytest.raises(ValidationError):
        PriorityResult.model_validate({"label": "high", "model_version": "test", "secret": "x"})


def test_controlled_agent_router_uses_allowlist_and_never_assignment_execution() -> None:
    knowledge = route_agent_request("What is the password reset policy?")
    assert knowledge.tool == "search_knowledge"

    draft = route_agent_request("Draft a response", ticket_id="ticket-1")
    assert draft.tool == "draft_response"

    proposal = route_agent_request(
        "Assign ticket 10001 to an agent",
        ticket_id="ticket-1",
        proposed_assignee_id="agent-1",
    )
    assert proposal.tool == "propose_assignment_change"
    assert "approve" not in proposal.model_dump()


@pytest.mark.parametrize(
    ("user_request", "ticket_id", "expected_tool"),
    [
        ("Draft a response for ticket 10001", "ticket-uuid-10001", "draft_response"),
        (
            "Draft a response for ticket 10001 using approved knowledge sources",
            "ticket-uuid-10001",
            "draft_response",
        ),
        ("Search approved knowledge for Wi-Fi troubleshooting", None, "search_knowledge"),
        ("Find similar resolved tickets", "ticket-uuid-10001", "find_similar_tickets"),
    ],
)
def test_agent_router_prioritizes_explicit_supported_intents(
    user_request: str,
    ticket_id: str | None,
    expected_tool: str,
) -> None:
    action = route_agent_request(user_request, ticket_id=ticket_id)

    assert action.tool == expected_tool
    if expected_tool in {"draft_response", "find_similar_tickets"}:
        assert action.arguments["ticket_id"] == ticket_id


def test_agent_router_requires_proposed_agent_for_assignment_intent() -> None:
    missing_agent = route_agent_request(
        "Assign ticket 10001 to a support agent",
        ticket_id="ticket-uuid-10001",
    )
    assert missing_agent.tool == "none"
    assert missing_agent.arguments["validation_error"] is True
    assert missing_agent.arguments["reason"] == "A proposed support agent ID is required"

    proposal = route_agent_request(
        "Please propose assignment for ticket 10001",
        ticket_id="ticket-uuid-10001",
        proposed_assignee_id=" support-agent-2 ",
    )
    assert proposal.tool == "propose_assignment_change"
    assert proposal.arguments["proposed_assignee_id"] == "support-agent-2"
