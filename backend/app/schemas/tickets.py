"""Pydantic schemas for ticket workflows."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

TicketStatus = Literal["open", "in_progress", "waiting_for_customer", "resolved", "closed"]
TicketPriority = Literal["low", "medium", "high", "critical"]
TicketSentiment = Literal["positive", "neutral", "negative"]
MessageVisibility = Literal["customer_visible", "internal"]


class TicketCreateRequest(BaseModel):
    subject: str = Field(min_length=1, max_length=200)
    description: str = Field(min_length=1)

    @field_validator("subject", "description")
    @classmethod
    def require_nonempty_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Text must not be empty")
        return value


class TicketUpdateRequest(BaseModel):
    subject: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, min_length=1)
    category: str | None = Field(default=None, max_length=80)
    priority: TicketPriority | None = None

    @field_validator("subject", "description", "category")
    @classmethod
    def normalize_optional_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Text must not be empty")
        return value


class TicketAssignRequest(BaseModel):
    assignee_id: str | None = None


class TicketStatusRequest(BaseModel):
    status: TicketStatus
    reason: str | None = Field(default=None, max_length=500)


class TicketMessageRequest(BaseModel):
    body: str = Field(min_length=1)
    visibility: MessageVisibility

    @field_validator("body")
    @classmethod
    def normalize_body(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message body must not be empty")
        return value


class TicketMessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ticket_id: str
    author_id: str
    body: str
    visibility: MessageVisibility
    created_at: datetime
    updated_at: datetime
    edited_at: datetime | None


class TicketResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ticket_number: int
    customer_id: str
    assigned_agent_id: str | None
    subject: str
    description: str
    category: str | None
    priority: TicketPriority
    status: TicketStatus
    sentiment: TicketSentiment | None
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
    closed_at: datetime | None
    messages: list[TicketMessageResponse] = []


class TicketListResponse(BaseModel):
    items: list[TicketResponse]
    total: int
    page: int
    page_size: int


class TicketAuditResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    actor_user_id: str | None
    event_type: str
    entity_type: str
    entity_id: str | None
    ticket_id: str | None
    outcome: str
    field_changed: str | None
    previous_value: str | None
    new_value: str | None
    details: dict | None
    request_id: str | None
    created_at: datetime
