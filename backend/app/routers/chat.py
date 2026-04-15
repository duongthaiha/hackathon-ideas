from __future__ import annotations

import asyncio
import json

from fastapi import APIRouter, HTTPException, WebSocket, WebSocketDisconnect

from app.models.assessment import Assessment
from app.routers.assessments import assessments_store
from app.services.group_chat import (
    ChatMessage,
    get_or_create_session,
    get_session,
    run_group_chat,
    send_user_message,
)

router = APIRouter(tags=["chat"])


def _find_assessment(assessment_id: str) -> Assessment:
    for a in assessments_store:
        if a.id == assessment_id:
            return a
    raise HTTPException(status_code=404, detail="Assessment not found")


@router.get("/assessments/{assessment_id}/chat/history")
async def get_chat_history(assessment_id: str) -> list[dict]:
    """Get the chat history for an assessment."""
    _find_assessment(assessment_id)  # verify it exists
    session = get_session(assessment_id)
    if not session:
        return []
    return [m.to_dict() for m in session.messages]


@router.post("/assessments/{assessment_id}/chat/start")
async def start_chat(assessment_id: str) -> dict:
    """Start a group chat for an assessment (non-streaming, returns when done)."""
    assessment = _find_assessment(assessment_id)
    session = get_or_create_session(assessment_id)

    if session.is_running:
        raise HTTPException(status_code=409, detail="Chat is already running")

    messages = await run_group_chat(assessment)
    return {
        "assessment_id": assessment_id,
        "message_count": len(messages),
        "messages": [m.to_dict() for m in messages],
    }


@router.websocket("/ws/assessments/{assessment_id}/chat")
async def websocket_chat(websocket: WebSocket, assessment_id: str):
    """WebSocket endpoint for real-time group chat streaming.

    Protocol:
    - Server sends JSON messages: {"role": "agent"|"system", "author": "...", "content": "..."}
    - Client sends JSON messages: {"type": "start"} to begin chat, {"type": "message", "content": "..."} for user input
    """
    await websocket.accept()

    # Verify assessment exists
    assessment = None
    for a in assessments_store:
        if a.id == assessment_id:
            assessment = a
            break

    if not assessment:
        await websocket.send_json({"role": "system", "author": "System", "content": "Assessment not found"})
        await websocket.close()
        return

    session = get_or_create_session(assessment_id)

    # Send existing history
    for msg in session.messages:
        await websocket.send_json(msg.to_dict())

    async def on_message(msg: ChatMessage):
        """Callback to stream messages to the WebSocket client."""
        try:
            await websocket.send_json(msg.to_dict())
        except Exception:
            pass

    try:
        while True:
            data = await websocket.receive_json()
            msg_type = data.get("type", "")

            if msg_type == "start":
                if session.is_running:
                    await websocket.send_json({
                        "role": "system",
                        "author": "System",
                        "content": "Chat is already running",
                    })
                    continue

                # Run group chat in background so we can still receive messages
                asyncio.create_task(run_group_chat(assessment, on_message=on_message))

            elif msg_type == "message":
                content = data.get("content", "").strip()
                if content:
                    user_msg = await send_user_message(
                        assessment_id, content, on_message=on_message
                    )

            elif msg_type == "ping":
                await websocket.send_json({"role": "system", "author": "System", "content": "pong"})

    except WebSocketDisconnect:
        pass
    except Exception:
        try:
            await websocket.close()
        except Exception:
            pass
