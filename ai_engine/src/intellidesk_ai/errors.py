"""Safe, normalized AI operation errors."""

from enum import StrEnum


class ErrorCategory(StrEnum):
    INVALID_INPUT = "invalid_input"
    VALIDATION = "validation"
    TIMEOUT = "timeout"
    RATE_LIMIT = "rate_limit"
    PROVIDER = "provider"
    UNAVAILABLE = "unavailable"
    INTERNAL = "internal"


class AIError(Exception):
    """An operational error safe to expose without provider details or secrets."""

    def __init__(self, category: ErrorCategory, message: str, *, retryable: bool = False):
        super().__init__(message)
        self.category = category
        self.retryable = retryable
