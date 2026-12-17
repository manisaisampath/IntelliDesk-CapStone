"""Secret-safe structured operation logging and timing."""

import logging
import re
from contextlib import asynccontextmanager
from time import perf_counter
from typing import Any

SECRET_KEYS = {"api_key", "authorization", "password", "token", "prompt", "content"}
_BEARER = re.compile(r"(?i)bearer\s+\S+")


def redact(value: Any) -> str:
    text = str(value)
    text = _BEARER.sub("Bearer [redacted]", text)
    return "[redacted]" if any(key in text.lower() for key in SECRET_KEYS) else text


@asynccontextmanager
async def observe(operation: str, provider: str, logger: logging.Logger | None = None):
    logger = logger or logging.getLogger("intellidesk_ai")
    started = perf_counter()
    try:
        yield
    except Exception as error:
        logger.info(
            "ai_operation",
            extra={
                "operation": operation,
                "provider": provider,
                "duration_ms": round((perf_counter() - started) * 1000, 2),
                "success": False,
                "error_category": getattr(getattr(error, "category", None), "value", "internal"),
            },
        )
        raise
    else:
        logger.info(
            "ai_operation",
            extra={
                "operation": operation,
                "provider": provider,
                "duration_ms": round((perf_counter() - started) * 1000, 2),
                "success": True,
                "error_category": None,
            },
        )
