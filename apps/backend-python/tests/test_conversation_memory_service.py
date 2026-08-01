import pytest
from datetime import datetime, timedelta

from app.core.memory.conversation_memory import (
    ConversationMemory,
    ConversationMemoryService,
    ConversationNotFoundError,
    InvalidConversationIdError,
)
from app.models.conversation import Conversation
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
    assert [(turn.role, turn.content) for turn in loaded_memory.recent_turns] == [
        ("user", response.question),
        ("assistant", response.answer),
    ]


def test_memory_projection_only_includes_user_and_published_final_answer(db_session):
    conversation = Conversation(mode="agentic", visa_category="student-visas")
    db_session.add(conversation)
    db_session.flush()
    started_at = datetime.utcnow()
    db_session.add_all(
        [
            Message(
                conversation_id=conversation.id,
                role="user",
                content="I have a Student visa question.",
                created_at=started_at,
            ),
            Message(
                conversation_id=conversation.id,
                role="assistant",
                content="Unpublished candidate answer",
                citations=[{"snippet": "retrieval evidence must not enter memory"}],
                agent_state=None,
                created_at=started_at + timedelta(seconds=1),
            ),
            Message(
                conversation_id=conversation.id,
                role="tool",
                content="raw tool result",
                created_at=started_at + timedelta(seconds=2),
            ),
            Message(
                conversation_id=conversation.id,
                role="assistant",
                content="Published final answer",
                citations=[{"snippet": "display-only citation"}],
                agent_state={"intent": "documents", "selected_categories": ["student-visas"]},
                created_at=started_at + timedelta(seconds=3),
            ),
        ]
    )
    db_session.flush()

    memory = ConversationMemoryService().load(db_session, str(conversation.id))
    context = ConversationMemoryService().project_context(memory).to_graph_payload()

    assert [(turn["role"], turn["content"]) for turn in context["recent_turns"]] == [
        ("user", "I have a Student visa question."),
        ("assistant", "Published final answer"),
    ]
    assert "citations" not in context["recent_turns"][1]
    assert "agent_state" not in context["recent_turns"][1]
    assert "raw tool result" not in str(context)
    assert "Unpublished candidate answer" not in str(context)


def test_memory_projection_bounds_turn_count_and_content_budget(db_session):
    conversation = Conversation(mode="agentic")
    db_session.add(conversation)
    db_session.flush()
    for index in range(6):
        db_session.add(
            Message(
                conversation_id=conversation.id,
                role="user",
                content=f"message-{index}-" + ("x" * 30),
                created_at=datetime.utcnow() + timedelta(seconds=index),
            )
        )
    db_session.flush()

    service = ConversationMemoryService(
        max_recent_turns=3,
        max_turn_content_chars=20,
        max_recent_content_chars=45,
    )
    memory = service.load(db_session, str(conversation.id))

    assert len(memory.recent_turns) == 3
    assert sum(len(turn.content) for turn in memory.recent_turns) == 45
    assert memory.recent_turns[-1].content.startswith("message-5-")


def test_project_context_can_isolate_previous_route_memory():
    memory = ConversationMemory(
        category="student-visas",
        known_facts={"has_cas": True},
        asked_missing_facts=["Where will you apply?"],
        asked_missing_fact_keys=["application_location"],
    )

    context = ConversationMemoryService().project_context(
        memory,
        confirmed_case_facts={"nationality": "Canadian"},
        include_conversation_memory=False,
    )

    assert context.route_scope is None
    assert context.recent_turns == ()
    assert context.inferred_conversation_facts == {}
    assert context.asked_missing_facts == ()
    assert context.confirmed_case_facts == {"nationality": "Canadian"}


def test_conversation_memory_service_returns_empty_memory_without_db():
    memory = ConversationMemoryService().load(db=None, conversation_id="conversation-1")

    assert memory.conversation is None
    assert memory.category is None
    assert memory.prior_intent is None
    assert memory.known_facts == {}
    assert memory.asked_missing_facts == []
    assert memory.asked_missing_fact_keys == []
    assert memory.recent_turns == ()


def test_conversation_memory_service_rejects_invalid_conversation_id(db_session):
    with pytest.raises(InvalidConversationIdError):
        ConversationMemoryService().load(db_session, "not-a-uuid")


def test_conversation_memory_service_rejects_missing_conversation_id(db_session):
    with pytest.raises(ConversationNotFoundError):
        ConversationMemoryService().load(db_session, "00000000-0000-0000-0000-000000000000")
