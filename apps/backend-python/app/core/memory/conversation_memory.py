from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any, Literal
from uuid import UUID

from sqlalchemy import case, or_
from sqlalchemy.orm import Session

from app.schemas.chat import RAGQueryResponse

if TYPE_CHECKING:
    from app.models.conversation import Conversation

MAX_RECENT_TURNS = 8
MAX_TURN_CONTENT_CHARS = 2_000
MAX_RECENT_CONTENT_CHARS = 8_000


class ConversationMemoryError(Exception):
    """Base error for conversation memory failures."""


class InvalidConversationIdError(ConversationMemoryError):
    """Raised when conversation_id is not a valid UUID."""


class ConversationNotFoundError(ConversationMemoryError):
    """Raised when a supplied conversation_id does not exist."""


@dataclass(frozen=True)
class ConversationTurn:
    message_id: str
    role: Literal["user", "assistant"]
    content: str
    created_at: datetime

    def to_graph_payload(self) -> dict[str, str]:
        return {
            "message_id": self.message_id,
            "role": self.role,
            "content": self.content,
            "created_at": self.created_at.isoformat(),
        }


@dataclass(frozen=True)
class ConversationMemoryContext:
    """Safe, bounded memory data supplied to one Agent graph run."""

    conversation_id: str | None = None
    route_scope: str | None = None
    recent_turns: tuple[ConversationTurn, ...] = ()
    confirmed_case_facts: dict[str, Any] = field(default_factory=dict)
    inferred_conversation_facts: dict[str, Any] = field(default_factory=dict)
    asked_missing_facts: tuple[str, ...] = ()
    asked_missing_fact_keys: tuple[str, ...] = ()

    def to_graph_payload(self) -> dict[str, Any]:
        return {
            "conversation_id": self.conversation_id,
            "route_scope": self.route_scope,
            "recent_turns": [turn.to_graph_payload() for turn in self.recent_turns],
            "confirmed_case_facts": dict(self.confirmed_case_facts),
            "inferred_conversation_facts": dict(self.inferred_conversation_facts),
            "asked_missing_facts": list(self.asked_missing_facts),
            "asked_missing_fact_keys": list(self.asked_missing_fact_keys),
        }


@dataclass
class ConversationMemory:
    conversation: Conversation | None = None
    category: str | None = None
    prior_intent: str | None = None
    known_facts: dict[str, Any] = field(default_factory=dict)
    asked_missing_facts: list[str] = field(default_factory=list)
    asked_missing_fact_keys: list[str] = field(default_factory=list)
    recent_turns: tuple[ConversationTurn, ...] = ()


class ConversationMemoryService:
    """Persistence adapter for agentic multi-turn memory."""

    def __init__(
        self,
        *,
        max_recent_turns: int = MAX_RECENT_TURNS,
        max_turn_content_chars: int = MAX_TURN_CONTENT_CHARS,
        max_recent_content_chars: int = MAX_RECENT_CONTENT_CHARS,
    ):
        self.max_recent_turns = max(1, max_recent_turns)
        self.max_turn_content_chars = max(1, max_turn_content_chars)
        self.max_recent_content_chars = max(1, max_recent_content_chars)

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

        recent_turns = self._load_recent_turns(db, conversation.id)
        latest_agent_message = (
            db.query(Message)
            .filter(Message.conversation_id == conversation.id)
            .filter(Message.role == "assistant")
            .filter(Message.agent_state.isnot(None))
            .order_by(Message.created_at.desc(), Message.id.desc())
            .first()
        )
        if latest_agent_message is None or not latest_agent_message.agent_state:
            return ConversationMemory(
                conversation=conversation,
                category=conversation.visa_category,
                recent_turns=recent_turns,
            )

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
            recent_turns=recent_turns,
        )

    def project_context(
        self,
        memory: ConversationMemory,
        *,
        confirmed_case_facts: dict[str, Any] | None = None,
        include_conversation_memory: bool = True,
    ) -> ConversationMemoryContext:
        conversation_id = str(memory.conversation.id) if memory.conversation is not None else None
        return ConversationMemoryContext(
            conversation_id=conversation_id,
            route_scope=memory.category if include_conversation_memory else None,
            recent_turns=memory.recent_turns if include_conversation_memory else (),
            confirmed_case_facts=dict(confirmed_case_facts or {}),
            inferred_conversation_facts=(
                dict(memory.known_facts) if include_conversation_memory else {}
            ),
            asked_missing_facts=(
                tuple(memory.asked_missing_facts) if include_conversation_memory else ()
            ),
            asked_missing_fact_keys=(
                tuple(memory.asked_missing_fact_keys) if include_conversation_memory else ()
            ),
        )

    def _load_recent_turns(self, db: Session, conversation_id: UUID) -> tuple[ConversationTurn, ...]:
        from app.models.message import Message

        messages = (
            db.query(Message)
            .filter(Message.conversation_id == conversation_id)
            .filter(
                or_(
                    Message.role == "user",
                    Message.role == "assistant",
                )
            )
            .order_by(
                Message.created_at.desc(),
                case((Message.role == "assistant", 1), else_=0).desc(),
                Message.id.desc(),
            )
            .limit(self.max_recent_turns * 3)
            .all()
        )

        selected: list[ConversationTurn] = []
        remaining_chars = self.max_recent_content_chars
        for message in messages:
            if len(selected) >= self.max_recent_turns:
                break
            if message.role == "assistant" and not message.agent_state:
                continue
            content = (message.content or "").strip()
            if not content or remaining_chars <= 0:
                continue
            content = content[: min(self.max_turn_content_chars, remaining_chars)]
            remaining_chars -= len(content)
            selected.append(
                ConversationTurn(
                    message_id=str(message.id),
                    role=message.role,
                    content=content,
                    created_at=message.created_at,
                )
            )
        return tuple(reversed(selected))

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
        user_created_at = datetime.now(UTC).replace(tzinfo=None)

        db.add(
            Message(
                conversation_id=conversation.id,
                role="user",
                content=response.question,
                created_at=user_created_at,
            )
        )
        db.add(
            Message(
                conversation_id=conversation.id,
                role="assistant",
                content=response.answer,
                citations=[citation.model_dump() for citation in response.citations],
                agent_state=response.agent_state.model_dump(),
                created_at=user_created_at + timedelta(microseconds=1),
            )
        )
        db.flush()
        response.conversation_id = str(conversation.id)
