from __future__ import annotations

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_health_check(app_client: AsyncClient) -> None:
    resp = await app_client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "healthy"}


@pytest.mark.asyncio
async def test_create_assessment(app_client: AsyncClient, sample_request: dict) -> None:
    resp = await app_client.post("/api/assessments", json=sample_request)
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "estimated"
    assert data["estimate"] is not None
    assert data["estimate"]["estimated_cost"] > 0
    assert 0 <= data["estimate"]["confidence"] <= 1
    assert "base_cost" in data["estimate"]["breakdown"]


@pytest.mark.asyncio
async def test_list_assessments(app_client: AsyncClient, sample_request: dict) -> None:
    await app_client.post("/api/assessments", json=sample_request)
    resp = await app_client.get("/api/assessments")
    assert resp.status_code == 200
    data = resp.json()
    assert len(data) == 1
    assert data[0]["request"]["title"] == sample_request["title"]


@pytest.mark.asyncio
async def test_get_assessment(app_client: AsyncClient, sample_request: dict) -> None:
    create_resp = await app_client.post("/api/assessments", json=sample_request)
    assessment_id = create_resp.json()["id"]
    resp = await app_client.get(f"/api/assessments/{assessment_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == assessment_id


@pytest.mark.asyncio
async def test_create_assessment_invalid(app_client: AsyncClient) -> None:
    resp = await app_client.post("/api/assessments", json={"title": "incomplete"})
    assert resp.status_code == 422


@pytest.mark.asyncio
async def test_estimate_with_category(app_client: AsyncClient, sample_request: dict) -> None:
    # Create an INFRASTRUCTURE assessment
    resp_infra = await app_client.post("/api/assessments", json=sample_request)
    infra_cost = resp_infra.json()["estimate"]["estimated_cost"]

    # Create a DATA assessment with same description length
    data_request = {**sample_request, "category": "DATA", "title": "Data lake setup"}
    resp_data = await app_client.post("/api/assessments", json=data_request)
    data_cost = resp_data.json()["estimate"]["estimated_cost"]

    # Different categories should produce different estimates
    assert infra_cost != data_cost
