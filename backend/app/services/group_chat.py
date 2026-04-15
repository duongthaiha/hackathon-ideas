from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from typing import Any

from agent_framework import Agent, AgentResponseUpdate, Message
from agent_framework.orchestrations import GroupChatBuilder

from app.agents.definitions import create_impact_manager, create_sme_agents
from app.models.assessment import Assessment, AssessmentRequest

logger = logging.getLogger(__name__)


@dataclass
class ChatMessage:
    """A single message in the assessment chat."""

    role: str  # "user", "agent", "system"
    author: str
    content: str

    def to_dict(self) -> dict[str, str]:
        return {"role": self.role, "author": self.author, "content": self.content}


@dataclass
class ChatSession:
    """Tracks a group chat session for one assessment."""

    assessment_id: str
    messages: list[ChatMessage] = field(default_factory=list)
    is_running: bool = False
    workflow: Any = None


# In-memory session store
_sessions: dict[str, ChatSession] = {}


def _get_chat_client():
    """Create the Azure OpenAI / Foundry chat client from config."""
    from app.config import settings

    if settings.FOUNDRY_PROJECT_ENDPOINT:
        from agent_framework.foundry import FoundryChatClient
        from azure.identity import DefaultAzureCredential

        return FoundryChatClient(
            project_endpoint=settings.FOUNDRY_PROJECT_ENDPOINT,
            model=settings.AZURE_OPENAI_DEPLOYMENT,
            credential=DefaultAzureCredential(),
        )

    if settings.AZURE_OPENAI_ENDPOINT:
        from agent_framework.openai import OpenAIChatClient
        from azure.identity import DefaultAzureCredential

        if settings.AZURE_OPENAI_API_KEY:
            # Use API key if explicitly provided (local dev)
            return OpenAIChatClient(
                azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
                api_key=settings.AZURE_OPENAI_API_KEY,
                model=settings.AZURE_OPENAI_DEPLOYMENT,
            )

        # Use managed identity (Azure deployment) or az login (local dev)
        credential = DefaultAzureCredential()
        return OpenAIChatClient(
            azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
            credential=credential,
            model=settings.AZURE_OPENAI_DEPLOYMENT,
        )

    # Fallback: use OpenAI directly if OPENAI_API_KEY is set
    from agent_framework.openai import OpenAIChatClient

    return OpenAIChatClient(model=settings.AZURE_OPENAI_DEPLOYMENT)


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


def get_session(assessment_id: str) -> ChatSession | None:
    """Get an existing chat session."""
    return _sessions.get(assessment_id)


def get_or_create_session(assessment_id: str) -> ChatSession:
    """Get or create a chat session for an assessment."""
    if assessment_id not in _sessions:
        _sessions[assessment_id] = ChatSession(assessment_id=assessment_id)
    return _sessions[assessment_id]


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
        agent_names = [a.name for a in all_agents]

        def speaker_selector(state) -> str:
            """Route conversation through SMEs then back to Impact Manager."""
            round_idx = state.current_round
            # Round 0: ImpactManager introduces
            # Round 1: FinanceSME
            # Round 2: NetworkSME
            # Round 3: DataSME
            # Round 4: SecuritySME
            # Round 5: LegalSME
            # Round 6+: ImpactManager synthesises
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
            termination_condition=lambda msgs: sum(
                1 for m in msgs if m.role == "assistant"
            ) >= 8,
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

        last_author: str | None = None

        async for event in workflow.run(prompt, stream=True):
            if event.type == "output" and isinstance(event.data, AgentResponseUpdate):
                author = event.data.author_name or "Agent"
                text = event.data.text or ""
                if text.strip():
                    msg = ChatMessage(role="agent", author=author, content=text)
                    session.messages.append(msg)
                    if on_message:
                        await on_message(msg)

            elif event.type == "output" and isinstance(event.data, list):
                # Workflow completed — final conversation
                for m in event.data:
                    if hasattr(m, "author_name") and hasattr(m, "text"):
                        if m.text and m.text.strip():
                            msg = ChatMessage(
                                role="agent",
                                author=m.author_name or "Agent",
                                content=m.text,
                            )
                            # Avoid duplicates
                            if not session.messages or session.messages[-1].content != msg.content:
                                session.messages.append(msg)
                                if on_message:
                                    await on_message(msg)

        done_msg = ChatMessage(
            role="system",
            author="System",
            content="Group chat completed. The Impact Manager has synthesised the final estimate.",
        )
        session.messages.append(done_msg)
        if on_message:
            await on_message(done_msg)

    except Exception as e:
        err_msg = ChatMessage(
            role="system",
            author="System",
            content=f"Error during group chat: {e!s}",
        )
        session.messages.append(err_msg)
        if on_message:
            await on_message(err_msg)
        logger.exception("Group chat error for assessment %s", assessment.id)
    finally:
        session.is_running = False

    return session.messages


async def send_user_message(
    assessment_id: str,
    message: str,
    on_message: Any = None,
) -> ChatMessage:
    """Send a user message into an existing chat session."""
    session = get_session(assessment_id)
    if not session:
        raise ValueError(f"No chat session for assessment {assessment_id}")

    user_msg = ChatMessage(role="user", author="User", content=message)
    session.messages.append(user_msg)
    if on_message:
        await on_message(user_msg)

    return user_msg
