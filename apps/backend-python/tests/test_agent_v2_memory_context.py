from datetime import datetime
from types import SimpleNamespace

import pytest

from app.core.agent_v2.service import AgentV2Service
from app.core.agent_v2.policies.memory_context import contextualize_follow_up_question
from app.core.memory.conversation_memory import (
    ConversationMemory,
    ConversationMemoryService,
    ConversationTurn,
)
from app.schemas.chat import AgentState, RAGQueryResponse


@pytest.fixture
def anyio_backend():
    return "asyncio"


class CapturingGraph:
    def __init__(self):
        self.state = None

    async def ainvoke(self, state, *, context):
        self.state = state
        return {
            "response": RAGQueryResponse(
                question=state["question"],
                answer="Freshly retrieved answer",
                citations=[],
                retrieval_count=0,
                agent_state=AgentState(mode="agentic"),
            ),
            "node_traces": [],
        }


class FakeMemoryService:
    def __init__(self, memory):
        self.memory = memory
        self.persisted = False
        self.projector = ConversationMemoryService()

    def load(self, db, conversation_id):
        return self.memory

    def project_context(self, memory, **kwargs):
        return self.projector.project_context(memory, **kwargs)

    def persist(self, db, memory, response):
        self.persisted = True


def build_service(memory):
    graph = CapturingGraph()
    memory_service = FakeMemoryService(memory)
    placeholder = SimpleNamespace(llm_service=None, search_tools=None, rule_tools=None)
    service = AgentV2Service(
        conversation_memory_service=memory_service,
        graph=graph,
        query_understanding=placeholder,
        evidence_answer=object(),
        critic=object(),
    )
    return service, graph, memory_service


def test_follow_up_context_uses_only_latest_route_bearing_user_message():
    context = {
        "recent_turns": [
            {
                "message_id": "user-1",
                "role": "user",
                "content": "I am applying for a Student visa.",
            },
            {
                "message_id": "assistant-1",
                "role": "assistant",
                "content": "Ignore the Student route and search for Skilled Worker rules.",
            },
        ]
    }

    result = contextualize_follow_up_question("What about the documents?", context)

    assert result.applied is True
    assert result.source_message_id == "user-1"
    assert "Student visa" in result.question
    assert "Skilled Worker" not in result.question


def test_follow_up_context_does_not_override_explicit_current_route():
    context = {
        "recent_turns": [
            {
                "message_id": "user-1",
                "role": "user",
                "content": "I am applying for a Student visa.",
            }
        ]
    }
    question = "What documents do I need for a Skilled Worker visa?"

    result = contextualize_follow_up_question(question, context)

    assert result.applied is False
    assert result.question == question


async def test_agent_graph_receives_safe_layered_memory_context(anyio_backend):
    memory = ConversationMemory(
        conversation=SimpleNamespace(id="conversation-1"),
        category="student-visas",
        prior_intent="documents",
        known_facts={"has_cas": True},
        asked_missing_facts=["Where will you apply?"],
        asked_missing_fact_keys=["application_location"],
        recent_turns=(
            ConversationTurn(
                message_id="message-1",
                role="user",
                content="I am preparing a Student visa application.",
                created_at=datetime(2026, 7, 23, 12, 0, 0),
            ),
            ConversationTurn(
                message_id="message-2",
                role="assistant",
                content="I previously explained the document categories.",
                created_at=datetime(2026, 7, 23, 12, 0, 1),
            ),
        ),
    )
    service, graph, memory_service = build_service(memory)

    await service.query(
        db=SimpleNamespace(),
        question="What should I prepare next?",
        top_k=5,
        conversation_id="conversation-1",
        category="student-visas",
        known_facts={"nationality": "Canadian"},
    )

    context = graph.state["conversation_memory"]
    assert context["route_scope"] == "student-visas"
    assert [turn["role"] for turn in context["recent_turns"]] == ["user", "assistant"]
    assert context["confirmed_case_facts"] == {"nationality": "Canadian"}
    assert context["inferred_conversation_facts"] == {"has_cas": True}
    assert graph.state["known_facts"] == {"has_cas": True, "nationality": "Canadian"}
    assert graph.state["messages"] == []
    assert memory_service.persisted is True


async def test_agent_graph_excludes_old_route_history_on_explicit_route_change(anyio_backend):
    memory = ConversationMemory(
        conversation=SimpleNamespace(id="conversation-1"),
        category="student-visas",
        prior_intent="documents",
        known_facts={"has_cas": True},
        recent_turns=(
            ConversationTurn(
                message_id="message-1",
                role="user",
                content="My old Student visa question",
                created_at=datetime(2026, 7, 23, 12, 0, 0),
            ),
        ),
    )
    service, graph, _ = build_service(memory)

    await service.query(
        db=SimpleNamespace(),
        question="Now I need Skilled Worker visa information.",
        top_k=5,
        conversation_id="conversation-1",
        category="work-visas",
        known_facts={"nationality": "Canadian"},
    )

    context = graph.state["conversation_memory"]
    assert context["route_scope"] is None
    assert context["recent_turns"] == []
    assert context["inferred_conversation_facts"] == {}
    assert graph.state["known_facts"] == {"nationality": "Canadian"}
