"""Provider-neutral chat and structured-generation orchestration."""

from collections.abc import Sequence
from typing import Any, TypeVar

from pydantic import BaseModel

from .config import AISettings
from .observability import observe
from .providers import ChatProvider, StructuredProvider
from .reliability import run_reliably
from .structured import validate_output

T = TypeVar("T", bound=BaseModel)


async def complete_chat(
    provider: ChatProvider,
    messages: Sequence[dict[str, str]],
    *,
    model: str,
    settings: AISettings | None = None,
) -> str:
    settings = settings or AISettings()
    async with observe("chat_completion", provider.provider_name):
        return await run_reliably(
            lambda: provider.complete(messages, model=model),
            timeout_seconds=settings.ai_timeout_seconds,
            max_retries=settings.ai_max_retries,
            backoff_seconds=settings.ai_retry_backoff_seconds,
        )


async def generate_structured(
    provider: StructuredProvider,
    schema: type[T],
    messages: Sequence[dict[str, str]],
    *,
    model: str,
    settings: AISettings | None = None,
) -> T:
    settings = settings or AISettings()
    async with observe("structured_generation", provider.provider_name):
        raw: Any = await run_reliably(
            lambda: provider.generate_structured(messages, model=model),
            timeout_seconds=settings.ai_timeout_seconds,
            max_retries=settings.ai_max_retries,
            backoff_seconds=settings.ai_retry_backoff_seconds,
        )
        return validate_output(schema, raw)
