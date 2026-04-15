from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.models.assessment import Assessment, AssessmentRequest
from app.services.estimation_agent import EstimationAgent

router = APIRouter(tags=["assessments"])

# In-memory storage for hackathon simplicity
assessments_store: list[Assessment] = []

agent = EstimationAgent()

SAMPLE_DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "sample_assessments.json"


@router.post("/assessments/seed", response_model=list[Assessment])
async def seed_sample_data() -> list[Assessment]:
    """Load sample HMRC-style assessments and run estimation on each."""
    with open(SAMPLE_DATA_PATH) as f:
        samples = json.load(f)

    created = []
    for sample in samples:
        request = AssessmentRequest(**sample)
        estimate = agent.estimate(request)
        assessment = Assessment(request=request, estimate=estimate, status="estimated")
        assessments_store.append(assessment)
        created.append(assessment)
    return created


@router.post("/assessments", response_model=Assessment)
async def create_assessment(request: AssessmentRequest) -> Assessment:
    estimate = agent.estimate(request)
    assessment = Assessment(request=request, estimate=estimate, status="estimated")
    assessments_store.append(assessment)
    return assessment


@router.get("/assessments", response_model=list[Assessment])
async def list_assessments() -> list[Assessment]:
    return assessments_store


@router.get("/assessments/{assessment_id}", response_model=Assessment)
async def get_assessment(assessment_id: str) -> Assessment:
    for assessment in assessments_store:
        if assessment.id == assessment_id:
            return assessment
    raise HTTPException(status_code=404, detail="Assessment not found")


@router.post("/assessments/{assessment_id}/estimate", response_model=Assessment)
async def rerun_estimate(assessment_id: str) -> Assessment:
    for assessment in assessments_store:
        if assessment.id == assessment_id:
            assessment.estimate = agent.estimate(assessment.request)
            assessment.status = "estimated"
            assessment.updated_at = datetime.now(timezone.utc)
            return assessment
    raise HTTPException(status_code=404, detail="Assessment not found")
