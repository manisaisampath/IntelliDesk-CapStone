"""Provider-independent async interfaces and a callable adapter for tests."""

from collections.abc import Awaitable, Callable, Sequence
from dataclasses import dataclass
from typing import Any, Protocol, TypeVar

from .errors import AIError, ErrorCategory

T = TypeVar("T")


class ChatProvider(Protocol):
    provider_name: str

    async def complete(self, messages: Sequence[dict[str, str]], *, model: str) -> str: ...


class StructuredProvider(Protocol):
    provider_name: str

    async def generate_structured(
        self, messages: Sequence[dict[str, str]], *, model: str
    ) -> Any: ...


class EmbeddingProvider(Protocol):
    provider_name: str

    async def embed(self, texts: Sequence[str], *, model: str) -> list[list[float]]: ...


@dataclass
class CallableChatProvider:
    """Small adapter that keeps provider SDKs outside the business boundary."""

    callback: Callable[[Sequence[dict[str, str]], str], Awaitable[str]]
    provider_name: str = "callable"

    async def complete(self, messages: Sequence[dict[str, str]], *, model: str) -> str:
        return await self.callback(messages, model)


async def require_nonempty_texts(texts: Sequence[str]) -> list[str]:
    if not texts:
        raise AIError(ErrorCategory.INVALID_INPUT, "At least one text input is required")
    if any(not isinstance(text, str) or not text.strip() for text in texts):
        raise AIError(ErrorCategory.INVALID_INPUT, "Embedding inputs must be non-empty text")
    return [text.strip() for text in texts]
