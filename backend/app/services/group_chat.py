from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from typing import Any

# Clear stale env vars that would override our explicit AOAI config
os.environ.pop("AZURE_OPENAI_API_KEY", None)
os.environ.pop("AZURE_OPENAI_ENDPOINT", None)

from agent_framework.orchestrations import GroupChatBuilder

from app.agents.definitions import create_impact_manager, create_sme_agents
from app.models.assessment import Assessment
from app.services import cosmos_service

logger = logging.getLogger(__name__)


@dataclass
class ChatMessage:
    """A single message in the assessment chat."""

    role: str  # "user", "agent", "system"
    author: str
    content: str

    def to_dict(self) -> dict[str, str]:
        return {"role": self.role, "author": self.author, "content": self.content}

    @classmethod
    def from_dict(cls, d: dict[str, str]) -> ChatMessage:
        return cls(role=d["role"], author=d["author"], content=d["content"])


@dataclass
class ChatSession:
    """Tracks a group chat session for one assessment."""

    assessment_id: str
    messages: list[ChatMessage] = field(default_factory=list)
    is_running: bool = False
    workflow: Any = None
    initial_round_done: bool = False


# In-memory session store
_sessions: dict[str, ChatSession] = {}


def _get_chat_client():
    """Create the Azure OpenAI / Foundry chat client from config."""
    from app.config import settings

    # Hardcoded to avoid stale env var overrides from pydantic-settings
    endpoint = "https://oai-tmzt46cyr5omq.openai.azure.com"
    model = "gpt-4o-mini"

    logger.info("Creating chat client with endpoint=%s, model=%s", endpoint, model)

    if settings.FOUNDRY_PROJECT_ENDPOINT:
        from agent_framework.foundry import FoundryChatClient
        from azure.identity import DefaultAzureCredential

        return FoundryChatClient(
            project_endpoint=settings.FOUNDRY_PROJECT_ENDPOINT,
            model=model,
            credential=DefaultAzureCredential(),
        )

    if endpoint:
        from agent_framework.openai import OpenAIChatClient
        from azure.identity import DefaultAzureCredential, get_bearer_token_provider
        from openai import AsyncAzureOpenAI

        # Always use DefaultAzureCredential (az login / managed identity)
        token_provider = get_bearer_token_provider(
            DefaultAzureCredential(),
            "https://cognitiveservices.azure.com/.default",
        )
        azure_client = AsyncAzureOpenAI(
            azure_endpoint=endpoint,
            azure_ad_token_provider=token_provider,
            api_version="2025-03-01-preview",
        )

        return OpenAIChatClient(model=model, async_client=azure_client)

    # Fallback: use OpenAI directly if OPENAI_API_KEY is set
    from agent_framework.openai import OpenAIChatClient

    return OpenAIChatClient(model=model)


def _build_assessment_prompt(assessment: Assessment) -> str:
    """Format an assessment as a prompt for the group chat."""
    req = assessment.request
    costs_info = ""
    if req.known_costs:
        costs_info = f"""
Known/expected costs for reference:
- Exchequer impact: £{req.known_costs.exchequer_impact_gbp:,.0f}
- Business one-off: £{req.known_costs.business_cost_oneoff_gbp:,.0f}
- Business ongoing: £{req.known_costs.business_cost_ongoing_gbp:,.0f}
- HMRC operational: £{req.known_costs.hmrc_operational_cost_gbp:,.0f}
"""
    return f"""NEW IMPACT ASSESSMENT REQUEST

Title: {req.title}
Category: {req.category.value}
Description: {req.description}
Requested by: {req.requested_by}
Affected population: {req.affected_population}
Tags: {', '.join(req.tags)}
{costs_info}
Please assess the costs of implementing this policy change. Each SME should evaluate
the impact from their domain perspective and provide a cost estimate.
"""


def _build_conversation_context(messages: list[ChatMessage]) -> str:
    """Summarise prior conversation for follow-up rounds."""
    lines = []
    for m in messages:
        if m.role == "system":
            continue
        prefix = f"[{m.author}]"
        # Truncate very long messages to keep context manageable
        content = m.content[:500] + "..." if len(m.content) > 500 else m.content
        lines.append(f"{prefix}: {content}")
    return "\n".join(lines)


def _persist_session(session: ChatSession) -> None:
    """Persist session messages to Cosmos DB (fire-and-forget)."""
    msg_dicts = [m.to_dict() for m in session.messages]
    cosmos_service.save_conversation(session.assessment_id, msg_dicts)


def get_session(assessment_id: str) -> ChatSession | None:
    """Get an existing chat session."""
    return _sessions.get(assessment_id)


def get_or_create_session(assessment_id: str) -> ChatSession:
    """Get or create a chat session for an assessment.

    If no in-memory session exists, tries to load from Cosmos DB.
    """
    if assessment_id not in _sessions:
        session = ChatSession(assessment_id=assessment_id)

        # Try to restore from Cosmos DB
        saved = cosmos_service.load_conversation(assessment_id)
        if saved:
            session.messages = [ChatMessage.from_dict(m) for m in saved]
            session.initial_round_done = True
            logger.info(
                "Restored %d messages from Cosmos for assessment %s",
                len(session.messages),
                assessment_id,
            )

        _sessions[assessment_id] = session
    return _sessions[assessment_id]


def _extract_agent_messages(
    result: Any,
    session: ChatSession,
    on_message: Any,
) -> list[ChatMessage]:
    """Extract agent messages from workflow result and append to session.

    Returns the list of new messages extracted this round.
    """
    new_messages: list[ChatMessage] = []
    for evt in result:
        if evt.type == "output" and isinstance(evt.data, list):
            for m in evt.data:
                author = getattr(m, "author_name", None) or "Agent"
                role_val = getattr(m, "role", "assistant")
                content = getattr(m, "text", None) or getattr(m, "content", None)
                if content and str(role_val) == "assistant":
                    text = str(content) if not isinstance(content, str) else content
                    if text.strip():
                        msg = ChatMessage(role="agent", author=author, content=text.strip())
                        new_messages.append(msg)
    return new_messages


async def run_group_chat(
    assessment: Assessment,
    on_message: Any = None,
) -> list[ChatMessage]:
    """Start a group chat for an assessment.

    Args:
        assessment: The assessment to discuss.
        on_message: Optional async callback(ChatMessage) for streaming messages.

    Returns:
        List of all chat messages.
    """
    session = get_or_create_session(assessment.id)

    if session.is_running:
        raise RuntimeError("Chat session is already running")

    session.is_running = True

    try:
        client = _get_chat_client()
        sme_agents = create_sme_agents(client)
        impact_manager = create_impact_manager(client)

        # All agents participate: Impact Manager + 5 SMEs
        all_agents = [impact_manager] + list(sme_agents.values())

        def speaker_selector(state) -> str:
            """Route conversation through SMEs then back to Impact Manager."""
            round_idx = state.current_round
            order = [
                "ImpactManager",
                "FinanceSME",
                "NetworkSME",
                "DataSME",
                "SecuritySME",
                "LegalSME",
                "ImpactManager",
            ]
            if round_idx < len(order):
                return order[round_idx]
            return "ImpactManager"

        workflow = GroupChatBuilder(
            participants=all_agents,
            selection_func=speaker_selector,
            termination_condition=lambda msgs: len(msgs) >= 8,
        ).build()

        session.workflow = workflow

        prompt = _build_assessment_prompt(assessment)

        # Add system message
        sys_msg = ChatMessage(
            role="system",
            author="System",
            content=f"Group chat started for assessment: {assessment.request.title}",
        )
        session.messages.append(sys_msg)
        if on_message:
            await on_message(sys_msg)

        # Run the workflow
        result = await workflow.run(prompt)

        # Extract and stream messages
        new_msgs = _extract_agent_messages(result, session, on_message)
        for msg in new_msgs:
            session.messages.append(msg)
            if on_message:
                await on_message(msg)

        done_msg = ChatMessage(
            role="system",
            author="System",
            content=(
                "Initial assessment round complete. "
                "You can ask follow-up questions and the team will respond."
            ),
        )
        session.messages.append(done_msg)
        if on_message:
            await on_message(done_msg)

        session.initial_round_done = True
        _persist_session(session)

    except Exception as e:
        error_text = str(e)
        if "Connection error" in error_text or "getaddrinfo" in error_text:
            error_text = (
                "Connection error: cannot reach Azure OpenAI endpoint "
                "'https://oai-tmzt46cyr5omq.openai.azure.com'. "
                "Check that the endpoint is valid and reachable."
            )
        err_msg = ChatMessage(
            role="system",
            author="System",
            content=f"Error during group chat: {error_text}",
        )
        session.messages.append(err_msg)
        if on_message:
            await on_message(err_msg)
        logger.exception("Group chat error for assessment %s", assessment.id)
    finally:
        session.is_running = False

    return session.messages


async def continue_group_chat(
    assessment: Assessment,
    user_message: str,
    on_message: Any = None,
) -> list[ChatMessage]:
    """Continue an existing group chat with a user follow-up message.

    The user's message is added, then a new agent round is run with
    conversation context so agents can respond to the follow-up.

    Args:
        assessment: The assessment being discussed.
        user_message: The user's follow-up question or comment.
        on_message: Optional async callback(ChatMessage) for streaming.

    Returns:
        List of all chat messages (full history).
    """
    session = get_or_create_session(assessment.id)

    if session.is_running:
        raise RuntimeError("Chat session is already running")

    session.is_running = True

    try:
        # Add user message
        user_msg = ChatMessage(role="user", author="User", content=user_message)
        session.messages.append(user_msg)
        if on_message:
            await on_message(user_msg)

        client = _get_chat_client()
        sme_agents = create_sme_agents(client)
        impact_manager = create_impact_manager(client)

        all_agents = [impact_manager] + list(sme_agents.values())

        # For follow-up rounds, the ImpactManager coordinates a shorter response
        def followup_speaker_selector(state) -> str:
            """For follow-ups: ImpactManager routes to relevant SMEs."""
            round_idx = state.current_round
            # ImpactManager first to triage, then let a few SMEs respond, then summarise
            order = [
                "ImpactManager",
                "FinanceSME",
                "NetworkSME",
                "DataSME",
                "SecuritySME",
                "LegalSME",
                "ImpactManager",
            ]
            if round_idx < len(order):
                return order[round_idx]
            return "ImpactManager"

        workflow = GroupChatBuilder(
            participants=all_agents,
            selection_func=followup_speaker_selector,
            termination_condition=lambda msgs: len(msgs) >= 5,
        ).build()

        # Build prompt with conversation context + user's follow-up
        context = _build_conversation_context(session.messages[:-1])  # exclude the just-added msg
        prompt = f"""FOLLOW-UP DISCUSSION

The team has been assessing: {assessment.request.title}

Previous conversation:
{context}

The user has a follow-up question/comment:
"{user_message}"

Please respond to the user's question. Only the SMEs with relevant expertise need to respond.
The Impact Manager should coordinate and provide a consolidated update.
"""

        sys_msg = ChatMessage(
            role="system",
            author="System",
            content="Follow-up round started — agents are responding to your question...",
        )
        session.messages.append(sys_msg)
        if on_message:
            await on_message(sys_msg)

        result = await workflow.run(prompt)

        new_msgs = _extract_agent_messages(result, session, on_message)
        for msg in new_msgs:
            session.messages.append(msg)
            if on_message:
                await on_message(msg)

        done_msg = ChatMessage(
            role="system",
            author="System",
            content="Follow-up round complete. You can continue asking questions.",
        )
        session.messages.append(done_msg)
        if on_message:
            await on_message(done_msg)

        _persist_session(session)

    except Exception as e:
        error_text = str(e)
        if "Connection error" in error_text or "getaddrinfo" in error_text:
            error_text = (
                "Connection error: cannot reach Azure OpenAI endpoint. "
                "Check that the endpoint is valid and reachable."
            )
        err_msg = ChatMessage(
            role="system",
            author="System",
            content=f"Error during follow-up: {error_text}",
        )
        session.messages.append(err_msg)
        if on_message:
            await on_message(err_msg)
        logger.exception("Follow-up chat error for assessment %s", assessment.id)
    finally:
        session.is_running = False

    return session.messages


def reset_session(assessment_id: str) -> None:
    """Reset (clear) a chat session so a new group chat can start fresh."""
    session = _sessions.get(assessment_id)
    if session:
        session.messages.clear()
        session.is_running = False
        session.workflow = None
        session.initial_round_done = False

    # Also delete from Cosmos
    cosmos_service.delete_conversation(assessment_id)


async def send_user_message(
    assessment_id: str,
    message: str,
    on_message: Any = None,
) -> ChatMessage:
    """Send a user message into an existing chat session (without triggering agents)."""
    session = get_session(assessment_id)
    if not session:
        raise ValueError(f"No chat session for assessment {assessment_id}")

    user_msg = ChatMessage(role="user", author="User", content=message)
    session.messages.append(user_msg)
    if on_message:
        await on_message(user_msg)

    return user_msg
