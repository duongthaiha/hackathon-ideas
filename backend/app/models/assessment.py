from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum

from pydantic import BaseModel, Field


class AssessmentCategory(str, Enum):
    """HMRC Tax Information and Impact Note (TIIN) categories."""

    EXCHEQUER = "EXCHEQUER"
    ECONOMIC = "ECONOMIC"
    BUSINESS = "BUSINESS"
    INDIVIDUALS = "INDIVIDUALS"
    EQUALITIES = "EQUALITIES"
    OPERATIONAL = "OPERATIONAL"
    OTHER = "OTHER"


class KnownCosts(BaseModel):
    """Actual/expected HMRC TIIN cost figures for an assessment."""

    exchequer_impact_gbp: float = 0
    business_cost_oneoff_gbp: float = 0
    business_cost_ongoing_gbp: float = 0
    hmrc_operational_cost_gbp: float = 0


class AssessmentRequest(BaseModel):
    title: str
    description: str
    category: AssessmentCategory
    requested_by: str
    affected_population: str = ""
    tags: list[str] = []
    known_costs: KnownCosts | None = None


class HistoricalRecord(BaseModel):
    category: AssessmentCategory
    title: str
    exchequer_impact_gbp: float
    business_cost_oneoff_gbp: float = 0
    business_cost_ongoing_gbp: float = 0
    hmrc_operational_cost_gbp: float = 0
    duration_days: int
    complexity: int = Field(ge=1, le=5)
    affected_businesses: int = 0
    affected_individuals: int = 0
    completed_date: str
    policy_reference: str = ""


class CostEstimate(BaseModel):
    estimated_cost_gbp: float
    confidence: float = Field(ge=0, le=1)
    breakdown: dict[str, float]
    similar_policies: list[str]
    estimation_method: str
    affected_population_estimate: int = 0
    notes: str = ""


class Assessment(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    request: AssessmentRequest
    estimate: CostEstimate | None = None
    status: str = "pending"
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
