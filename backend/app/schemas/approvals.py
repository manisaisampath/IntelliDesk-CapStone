"""Schemas for approval-gated assignment workflows."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AssignmentApprovalCreateRequest(BaseModel):
    ticket_id: str = Field(min_length=1, max_length=36)
    proposed_assignee_id: str = Field(min_length=1, max_length=36)
    reason: str = Field(min_length=1, max_length=1000)

    @field_validator("ticket_id", "proposed_assignee_id", "reason")
    @classmethod
    def require_clean_text(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Value must not be empty")
        return value


class AssignmentApprovalReviewRequest(BaseModel):
    comment: str | None = Field(default=None, max_length=1000)

    @field_validator("comment")
    @classmethod
    def normalize_comment(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class AssignmentApprovalResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    ticket_id: str
    ticket_number: int | None = None
    ticket_subject: str | None = None
    proposer_id: str
    proposer_name: str | None = None
    current_assignee_id: str | None
    proposed_assignee_id: str
    reason: str
    status: Literal["pending", "approved", "rejected", "expired"]
    reviewer_id: str | None
    review_comment: str | None
    execution_result: str | None
    created_at: datetime
    reviewed_at: datetime | None
