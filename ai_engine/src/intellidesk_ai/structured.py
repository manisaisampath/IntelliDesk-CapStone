"""Versioned shared AI result schemas and validation helpers."""

from typing import Any, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from .errors import AIError, ErrorCategory

T = TypeVar("T", bound=BaseModel)


class AIModel(BaseModel):
    model_config = ConfigDict(extra="forbid")
    schema_version: str = "1"


class Prediction(AIModel):
    label: str
    confidence: float | None = Field(default=None, ge=0, le=1)
    model_version: str
    abstained: bool = False
    reason: str | None = None


class ClassificationResult(Prediction):
    label: str = "unknown"


class PriorityResult(Prediction):
    label: Literal["low", "medium", "high", "critical", "unknown"] = "unknown"


class SentimentResult(Prediction):
    label: Literal["positive", "neutral", "negative", "unknown"] = "unknown"


class TicketSummary(AIModel):
    model_version: str = "local-heuristic-v1"
    problem: str
    impact: str
    timeline: str
    attempted_actions: list[str]
    current_status: str
    open_questions: list[str]
    next_step: str


class Citation(AIModel):
    source_id: str
    source_title: str
    chunk_id: str
    quote: str | None = None


class RAGAnswer(AIModel):
    answer: str
    evidence_status: Literal["supported", "insufficient_evidence", "abstained"]
    citations: list[Citation] = Field(default_factory=list)


class SimilarTicket(AIModel):
    ticket_id: str
    relevance: float = Field(ge=0, le=1)
    summary: str


class ResponseDraft(AIModel):
    draft: str
    ai_generated: bool = True
    citations: list[Citation] = Field(default_factory=list)


class AssignmentProposal(AIModel):
    ticket_id: str
    proposed_assignee_id: str | None
    rationale: str
    requires_approval: Literal[True] = True


def validate_output(model: type[T], value: Any) -> T:
    """Validate an untrusted provider value and expose a stable validation error."""
    try:
        return model.model_validate(value)
    except ValidationError as error:
        raise AIError(
            ErrorCategory.VALIDATION,
            "Provider output failed schema validation",
        ) from error
