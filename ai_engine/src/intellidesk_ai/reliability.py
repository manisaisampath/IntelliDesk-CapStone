"""Timeout and bounded retry orchestration."""

import asyncio
from collections.abc import Awaitable, Callable
from typing import TypeVar

from .errors import AIError, ErrorCategory

T = TypeVar("T")


async def run_reliably(
    operation: Callable[[], Awaitable[T]],
    *,
    timeout_seconds: float,
    max_retries: int,
    backoff_seconds: float = 0.1,
) -> T:
    attempts = max_retries + 1
    for attempt in range(attempts):
        try:
            return await asyncio.wait_for(operation(), timeout=timeout_seconds)
        except TimeoutError as error:
            if attempt + 1 == attempts:
                raise AIError(
                    ErrorCategory.TIMEOUT, "AI operation timed out", retryable=False
                ) from error
        except AIError as error:
            if not error.retryable or attempt + 1 == attempts:
                raise
        except ConnectionError as error:
            if attempt + 1 == attempts:
                raise AIError(
                    ErrorCategory.PROVIDER, "AI provider request failed", retryable=False
                ) from error
        except Exception as error:
            raise AIError(
                ErrorCategory.PROVIDER, "AI provider request failed", retryable=False
            ) from error
        if backoff_seconds:
            await asyncio.sleep(backoff_seconds * (2**attempt))
    raise AIError(ErrorCategory.INTERNAL, "AI operation failed")
