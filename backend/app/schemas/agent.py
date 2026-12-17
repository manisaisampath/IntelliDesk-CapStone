"""Schemas for the bounded Phase 7 agent endpoint."""

from pydantic import BaseModel, Field, field_validator


class AgentRunRequest(BaseModel):
    request: str = Field(min_length=1, max_length=2000)
    ticket_id: str | None = Field(default=None, max_length=36)
    proposed_assignee_id: str | None = Field(default=None, max_length=36)

    @field_validator("request")
    @classmethod
    def normalize_request(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Request must not be empty")
        return value


class AgentRunResponse(BaseModel):
    response: str
    tool_activity: list[str]
    result: dict | list[dict] | None = None
