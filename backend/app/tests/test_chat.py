from __future__ import annotations

from unittest.mock import patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app
from app.routers.assessments import assessments_store
from app.services.group_chat import (
    ChatMessage,
    ChatSession,
    _sessions,
    get_or_create_session,
    reset_session,
)


@pytest.fixture
async def app_client():
    assessments_store.clear()
    _sessions.clear()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client


@pytest.fixture
def sample_request() -> dict:
    return {
        "title": "Digital Services Tax rate adjustment",
        "description": "Adjust the Digital Services Tax rate from 2% to 3%.",
        "category": "EXCHEQUER",
        "requested_by": "hmrc-tax-policy",
        "affected_population": "Large multinational technology companies",
        "tags": ["digital-services"],
    }


class TestChatMessage:
    def test_to_dict(self):
        msg = ChatMessage(role="agent", author="FinanceSME", content="Hello")
        d = msg.to_dict()
        assert d == {"role": "agent", "author": "FinanceSME", "content": "Hello"}

    def test_from_dict(self):
        d = {"role": "user", "author": "User", "content": "Question?"}
        msg = ChatMessage.from_dict(d)
        assert msg.role == "user"
        assert msg.author == "User"
        assert msg.content == "Question?"

    def test_roundtrip(self):
        original = ChatMessage(role="system", author="System", content="Test")
        restored = ChatMessage.from_dict(original.to_dict())
        assert restored.role == original.role
        assert restored.author == original.author
        assert restored.content == original.content


class TestSessionManagement:
    def test_get_or_create_new_session(self):
        _sessions.clear()
        session = get_or_create_session("test-id")
        assert session.assessment_id == "test-id"
        assert session.messages == []
        assert session.is_running is False
        assert session.initial_round_done is False

    def test_get_or_create_returns_existing(self):
        _sessions.clear()
        s1 = get_or_create_session("test-id")
        s1.messages.append(ChatMessage("agent", "Test", "Hello"))
        s2 = get_or_create_session("test-id")
        assert s2 is s1
        assert len(s2.messages) == 1

    @patch("app.services.group_chat.cosmos_service")
    def test_get_or_create_loads_from_cosmos(self, mock_cosmos):
        _sessions.clear()
        mock_cosmos.load_conversation.return_value = [
            {"role": "agent", "author": "FinanceSME", "content": "Prior message"},
        ]
        session = get_or_create_session("cosmos-test")
        assert len(session.messages) == 1
        assert session.messages[0].author == "FinanceSME"
        assert session.initial_round_done is True

    @patch("app.services.group_chat.cosmos_service")
    def test_reset_session_clears_and_deletes(self, mock_cosmos):
        _sessions.clear()
        session = get_or_create_session("reset-test")
        session.messages.append(ChatMessage("agent", "Test", "Hello"))
        session.initial_round_done = True

        reset_session("reset-test")

        session = _sessions.get("reset-test")
        assert session is not None
        assert session.messages == []
        assert session.initial_round_done is False
        mock_cosmos.delete_conversation.assert_called_once_with("reset-test")


class TestChatHistoryEndpoint:
    @pytest.mark.asyncio
    async def test_chat_history_empty(self, app_client, sample_request):
        resp = await app_client.post("/api/assessments", json=sample_request)
        assessment_id = resp.json()["id"]

        resp = await app_client.get(f"/api/assessments/{assessment_id}/chat/history")
        assert resp.status_code == 200
        assert resp.json() == []

    @pytest.mark.asyncio
    async def test_chat_history_with_messages(self, app_client, sample_request):
        resp = await app_client.post("/api/assessments", json=sample_request)
        assessment_id = resp.json()["id"]

        # Manually add messages to session
        session = get_or_create_session(assessment_id)
        session.messages.append(ChatMessage("system", "System", "Chat started"))
        session.messages.append(ChatMessage("agent", "FinanceSME", "My analysis..."))

        resp = await app_client.get(f"/api/assessments/{assessment_id}/chat/history")
        assert resp.status_code == 200
        history = resp.json()
        assert len(history) == 2
        assert history[0]["author"] == "System"
        assert history[1]["author"] == "FinanceSME"

    @pytest.mark.asyncio
    async def test_chat_history_not_found(self, app_client):
        resp = await app_client.get("/api/assessments/nonexistent/chat/history")
        assert resp.status_code == 404
