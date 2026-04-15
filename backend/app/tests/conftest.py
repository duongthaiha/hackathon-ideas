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
        "title": "Digital Services Tax rate adjustment",
        "description": (
            "Adjust the Digital Services Tax rate from 2% to 3% on revenues from UK users. "
            "This will affect large multinational tech companies with global revenues over £500m "
            "and UK revenues over £25m. Requires system changes to tax calculation engines "
            "and updated guidance for affected businesses."
        ),
        "category": "EXCHEQUER",
        "requested_by": "hmrc-tax-policy",
        "affected_population": "Large multinational technology companies",
        "tags": ["digital-services", "tax-rate", "multinational"],
    }
