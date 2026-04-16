from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

logger = logging.getLogger(__name__)

# Lazy-initialised Cosmos client and container references
_cosmos_client = None
_conversations_container = None
_initialised = False
_available = False


def _init_cosmos() -> bool:
    """Initialise the Cosmos DB client lazily. Returns True if available."""
    global _cosmos_client, _conversations_container, _initialised, _available

    if _initialised:
        return _available

    _initialised = True

    from app.config import settings

    if not settings.COSMOS_ENDPOINT:
        logger.warning("COSMOS_ENDPOINT not configured — conversations will not be persisted")
        return False

    try:
        from azure.cosmos import CosmosClient, PartitionKey

        if settings.COSMOS_KEY:
            _cosmos_client = CosmosClient(settings.COSMOS_ENDPOINT, settings.COSMOS_KEY)
        else:
            from azure.identity import DefaultAzureCredential

            _cosmos_client = CosmosClient(
                settings.COSMOS_ENDPOINT, credential=DefaultAzureCredential()
            )

        db_name = settings.COSMOS_DATABASE or "impact-assessment"
        database = _cosmos_client.get_database_client(db_name)

        # Create container if it doesn't exist (for local emulator / first run)
        try:
            _conversations_container = database.get_container_client("conversations")
            _conversations_container.read()
        except Exception:
            database.create_container_if_not_exists(
                id="conversations",
                partition_key=PartitionKey(path="/assessment_id"),
            )
            _conversations_container = database.get_container_client("conversations")

        _available = True
        logger.info("Cosmos DB conversations container ready (db=%s)", db_name)
    except Exception:
        logger.warning("Failed to initialise Cosmos DB — falling back to in-memory", exc_info=True)
        _available = False

    return _available


def _container():
    """Return the conversations container, or None if Cosmos is not available."""
    if not _initialised:
        _init_cosmos()
    return _conversations_container if _available else None


def save_conversation(
    assessment_id: str,
    messages: list[dict[str, str]],
) -> bool:
    """Upsert conversation messages to Cosmos DB.

    Args:
        assessment_id: The assessment this conversation belongs to.
        messages: List of message dicts with role, author, content.

    Returns:
        True if persisted, False if Cosmos is not available.
    """
    container = _container()
    if container is None:
        return False

    now = datetime.now(timezone.utc).isoformat()
    doc: dict[str, Any] = {
        "id": assessment_id,
        "assessment_id": assessment_id,
        "messages": messages,
        "updated_at": now,
    }

    try:
        # Try to read existing doc to preserve created_at
        existing = container.read_item(item=assessment_id, partition_key=assessment_id)
        doc["created_at"] = existing.get("created_at", now)
    except Exception:
        doc["created_at"] = now

    try:
        container.upsert_item(doc)
        logger.debug(
            "Saved conversation for assessment %s (%d messages)",
            assessment_id, len(messages),
        )
        return True
    except Exception:
        logger.exception("Failed to save conversation for assessment %s", assessment_id)
        return False


def load_conversation(assessment_id: str) -> list[dict[str, str]] | None:
    """Load conversation messages from Cosmos DB.

    Returns:
        List of message dicts, or None if not found / Cosmos not available.
    """
    container = _container()
    if container is None:
        return None

    try:
        doc = container.read_item(item=assessment_id, partition_key=assessment_id)
        return doc.get("messages", [])
    except Exception:
        # CosmosResourceNotFoundError or other — treat as no conversation
        return None


def delete_conversation(assessment_id: str) -> bool:
    """Delete a conversation from Cosmos DB.

    Returns:
        True if deleted (or didn't exist), False if Cosmos not available.
    """
    container = _container()
    if container is None:
        return False

    try:
        container.delete_item(item=assessment_id, partition_key=assessment_id)
        logger.debug("Deleted conversation for assessment %s", assessment_id)
    except Exception:
        # Not found is fine — treat as success
        pass

    return True
