from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class AssessmentCategory(str, Enum):
    INFRASTRUCTURE = "INFRASTRUCTURE"
    APPLICATION = "APPLICATION"
    SECURITY = "SECURITY"
    COMPLIANCE = "COMPLIANCE"
    DATA = "DATA"
    OTHER = "OTHER"


class AssessmentRequest(BaseModel):
    title: str
    description: str
    category: AssessmentCategory
    requested_by: str
    tags: list[str] = []


class HistoricalRecord(BaseModel):
    category: AssessmentCategory
    title: str
    actual_cost: float
    duration_days: int
    complexity: int = Field(ge=1, le=5)
    completed_date: str


class CostEstimate(BaseModel):
    estimated_cost: float
    confidence: float = Field(ge=0, le=1)
    breakdown: dict[str, float]
    similar_projects: list[str]
    estimation_method: str


class Assessment(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    request: AssessmentRequest
    estimate: CostEstimate | None = None
    status: str = "pending"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
