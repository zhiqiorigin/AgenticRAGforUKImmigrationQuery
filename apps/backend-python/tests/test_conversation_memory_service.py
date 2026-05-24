import pytest

from app.core.memory.conversation_memory import (
    ConversationMemory,
    ConversationMemoryService,
    ConversationNotFoundError,
    InvalidConversationIdError,
)
from app.models.message import Message
from app.schemas.chat import AgentState, RAGQueryResponse


def test_conversation_memory_service_persists_and_loads_agent_state(db_session):
    service = ConversationMemoryService()
    response = RAGQueryResponse(
        question="How much does a family visa cost?",
        answer="I need a little more information before I can answer this reliably.",
        citations=[],
        retrieval_count=0,
        agent_state=AgentState(
            mode="agentic",
            needs_clarification=True,
            intent="fees",
            selected_categories=["family-visas"],
            selected_namespace="family-visas",
            selected_tool="clarification",
            extracted_facts={"relationship": "spouse"},
            asked_missing_facts=["What is your relationship to the person you want to join in the UK?"],
            asked_missing_fact_keys=["relationship"],
        ),
    )

    memory = ConversationMemory()
    service.persist(db_session, memory, response)

    loaded_memory = service.load(db_session, response.conversation_id)
    messages = db_session.query(Message).filter(Message.conversation_id == response.conversation_id).all()

    assert response.conversation_id
    assert len(messages) == 2
    assert loaded_memory.category == "family-visas"
    assert loaded_memory.prior_intent == "fees"
    assert loaded_memory.known_facts == {"relationship": "spouse"}
    assert loaded_memory.asked_missing_facts == [
        "What is your relationship to the person you want to join in the UK?"
    ]
    assert loaded_memory.asked_missing_fact_keys == ["relationship"]


def test_conversation_memory_service_returns_empty_memory_without_db():
    memory = ConversationMemoryService().load(db=None, conversation_id="conversation-1")

    assert memory.conversation is None
    assert memory.category is None
    assert memory.prior_intent is None
    assert memory.known_facts == {}
    assert memory.asked_missing_facts == []
    assert memory.asked_missing_fact_keys == []


def test_conversation_memory_service_rejects_invalid_conversation_id(db_session):
    with pytest.raises(InvalidConversationIdError):
        ConversationMemoryService().load(db_session, "not-a-uuid")


def test_conversation_memory_service_rejects_missing_conversation_id(db_session):
    with pytest.raises(ConversationNotFoundError):
        ConversationMemoryService().load(db_session, "00000000-0000-0000-0000-000000000000")
