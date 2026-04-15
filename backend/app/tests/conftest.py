from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.routers.assessments import assessments_store


@pytest.fixture
async def app_client() -> AsyncGenerator[AsyncClient, None]:
    assessments_store.clear()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
def sample_request() -> dict:
    return {
        "title": "Migrate billing service to cloud",
        "description": "Move the legacy billing service from on-prem servers to Azure cloud infrastructure with full CI/CD pipeline setup.",
        "category": "INFRASTRUCTURE",
        "requested_by": "engineering-team",
        "tags": ["cloud", "migration", "billing"],
    }
