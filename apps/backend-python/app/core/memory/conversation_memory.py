from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.schemas.chat import RAGQueryResponse


class ConversationMemoryError(Exception):
    """Base error for conversation memory failures."""


class InvalidConversationIdError(ConversationMemoryError):
    """Raised when conversation_id is not a valid UUID."""


class ConversationNotFoundError(ConversationMemoryError):
    """Raised when a supplied conversation_id does not exist."""


@dataclass
class ConversationMemory:
    conversation: Conversation | None = None
    category: str | None = None
    prior_intent: str | None = None
    known_facts: dict[str, Any] = field(default_factory=dict)
    asked_missing_facts: list[str] = field(default_factory=list)
    asked_missing_fact_keys: list[str] = field(default_factory=list)


class ConversationMemoryService:
    """Persistence adapter for agentic multi-turn memory."""

    def load(self, db: Session | None, conversation_id: str | None) -> ConversationMemory:
        if db is None or not conversation_id:
            return ConversationMemory()

        from app.models.conversation import Conversation
        from app.models.message import Message

        try:
            conversation_uuid = UUID(str(conversation_id))
        except ValueError as exc:
            raise InvalidConversationIdError(str(conversation_id)) from exc

        conversation = db.get(Conversation, conversation_uuid)
        if conversation is None:
            raise ConversationNotFoundError(str(conversation_id))

        latest_agent_message = (
            db.query(Message)
            .filter(Message.conversation_id == conversation.id)
            .filter(Message.role == "assistant")
            .filter(Message.agent_state.isnot(None))
            .order_by(Message.created_at.desc(), Message.id.desc())
            .first()
        )
        if latest_agent_message is None or not latest_agent_message.agent_state:
            return ConversationMemory(conversation=conversation, category=conversation.visa_category)

        agent_state = latest_agent_message.agent_state
        selected_categories = agent_state.get("selected_categories") or []
        category = selected_categories[0] if selected_categories else conversation.visa_category
        return ConversationMemory(
            conversation=conversation,
            category=category,
            prior_intent=agent_state.get("intent"),
            known_facts=agent_state.get("extracted_facts") or {},
            asked_missing_facts=agent_state.get("asked_missing_facts") or [],
            asked_missing_fact_keys=agent_state.get("asked_missing_fact_keys") or [],
        )

    def persist(
        self,
        db: Session | None,
        memory: ConversationMemory,
        response: RAGQueryResponse,
    ) -> None:
        if db is None:
            return

        from app.models.conversation import Conversation
        from app.models.message import Message

        conversation = memory.conversation
        if conversation is None:
            conversation = Conversation(mode="agentic")
            db.add(conversation)
            db.flush()

        category = response.agent_state.selected_categories[0] if response.agent_state.selected_categories else None
        conversation.mode = "agentic"
        conversation.visa_category = category or conversation.visa_category

        db.add(
            Message(
                conversation_id=conversation.id,
                role="user",
                content=response.question,
            )
        )
        db.add(
            Message(
                conversation_id=conversation.id,
                role="assistant",
                content=response.answer,
                citations=[citation.model_dump() for citation in response.citations],
                agent_state=response.agent_state.model_dump(),
            )
        )
        db.flush()
        response.conversation_id = str(conversation.id)
