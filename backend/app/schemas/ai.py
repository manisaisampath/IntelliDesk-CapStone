"""API schemas for Phase 6 AI features and knowledge administration."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AIRequest(BaseModel):
    text: str | None = Field(default=None, max_length=20000)


class KnowledgeQuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)


class KnowledgeSourceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: str
    title: str
    format: str
    version: str
    status: Literal["pending", "indexed", "active", "inactive", "failed"]
    uploaded_by: str
    failure_reason: str | None
    created_at: datetime
    updated_at: datetime


class KnowledgeSourceListResponse(BaseModel):
    items: list[KnowledgeSourceResponse]
    total: int
    page: int
    page_size: int


class PredictionResponse(BaseModel):
    prediction_type: Literal["classification", "priority", "sentiment"]
    label: str
    confidence: float | None
    model_version: str
    abstained: bool = False
    reason: str | None = None
    prediction_id: str | None = None
    review_status: str = "pending"


class AIResultEnvelope(BaseModel):
    result: dict
    model_version: str
    operation: str


class ReviewPredictionRequest(BaseModel):
    review_status: Literal["accepted", "rejected", "overridden"]
    value: str | None = Field(default=None, max_length=100)
