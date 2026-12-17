"""Optional Groq adapter kept behind the provider protocols."""

from __future__ import annotations

import asyncio
import json
from collections.abc import Sequence

from .errors import AIError, ErrorCategory


class GroqProvider:
    provider_name = "groq"

    def __init__(self, api_key: str, *, timeout: float = 30.0) -> None:
        if not api_key.strip():
            raise AIError(ErrorCategory.UNAVAILABLE, "Groq credentials are not configured")
        try:
            from groq import AsyncGroq
        except ImportError as error:
            raise AIError(
                ErrorCategory.PROVIDER,
                "The optional Groq SDK is not installed",
            ) from error
        self._client = AsyncGroq(api_key=api_key, timeout=timeout)

    async def complete(self, messages: Sequence[dict[str, str]], *, model: str) -> str:
        try:
            response = await self._client.chat.completions.create(
                model=model,
                messages=list(messages),
            )
            return response.choices[0].message.content or ""
        except Exception as error:  # SDK exception classes vary by release.
            raise self._safe_error(error) from error

    async def generate_structured(
        self,
        messages: Sequence[dict[str, str]],
        *,
        model: str,
    ) -> object:
        try:
            response = await self._client.chat.completions.create(
                model=model,
                messages=list(messages),
                response_format={"type": "json_object"},
            )
            content = response.choices[0].message.content or "{}"
            return json.loads(content)
        except json.JSONDecodeError as error:
            raise AIError(ErrorCategory.VALIDATION, "Groq returned malformed JSON") from error
        except Exception as error:
            raise self._safe_error(error) from error

    @staticmethod
    def _safe_error(error: Exception) -> AIError:
        status = getattr(error, "status_code", None)
        if status is None:
            status = getattr(error, "status", None)
        if status == 429:
            return AIError(ErrorCategory.RATE_LIMIT, "Groq rate limit reached", retryable=True)
        if status in {401, 403}:
            return AIError(ErrorCategory.UNAVAILABLE, "Groq authentication failed")
        if isinstance(error, (TimeoutError, asyncio.TimeoutError)):
            return AIError(ErrorCategory.TIMEOUT, "Groq request timed out", retryable=True)
        return AIError(ErrorCategory.PROVIDER, "Groq provider request failed", retryable=True)
