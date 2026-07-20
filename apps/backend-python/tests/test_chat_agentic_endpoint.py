import pytest
from fastapi.testclient import TestClient

from app.api import chat as chat_api
from app.core.memory.conversation_memory import ConversationNotFoundError, InvalidConversationIdError
from app.database import get_db
from app.main import app
from app.schemas.chat import AgentState, RAGQueryResponse


@pytest.fixture
def client(monkeypatch):
    class FakeAgentV2Service:
        def __init__(self):
            self.calls = []

        async def query(self, **kwargs):
            self.calls.append(kwargs)
            if kwargs.get("conversation_id"):
                return RAGQueryResponse(
                    question=kwargs["question"],
                    answer="The current GOV.UK application fee is GBP 2,064.",
                    citations=[],
                    retrieval_count=1,
                    conversation_id=kwargs["conversation_id"],
                    agent_state=AgentState(
                        mode="agentic",
                        needs_clarification=False,
                        intent="fees",
                        selected_categories=["family-visas"],
                        selected_namespace="family-visas",
                        selected_tool="fee_rule",
                        matched_rule_id="family_partner_parent_child_outside_uk",
                        extracted_facts={
                            "relationship": "spouse",
                            "application_location": "outside_uk",
                        },
                    ),
                )
            return RAGQueryResponse(
                question=kwargs["question"],
                answer="I need a little more information before I can answer this reliably.",
                citations=[],
                retrieval_count=0,
                conversation_id="conversation-1",
                agent_state=AgentState(
                    mode="agentic",
                    needs_clarification=True,
                    intent="fees",
                    selected_categories=["family-visas"],
                    selected_namespace="family-visas",
                    selected_tool="clarification",
                    missing_facts=[
                        "What is your relationship to the person you want to join in the UK?",
                        "Are you applying from inside or outside the UK?",
                    ],
                    next_question="What is your relationship to the person you want to join in the UK?",
                ),
            )

    fake_agent_service = FakeAgentV2Service()

    class FakeDb:
        def __init__(self):
            self.committed = False
            self.rolled_back = False

        def commit(self):
            self.committed = True

        def rollback(self):
            self.rolled_back = True

    fake_db = FakeDb()

    def fake_get_db():
        yield fake_db

    app.dependency_overrides[get_db] = fake_get_db
    monkeypatch.setattr(chat_api, "get_agent_v2_service", lambda: fake_agent_service)

    yield TestClient(app), fake_agent_service, fake_db

    app.dependency_overrides.clear()


def test_agentic_endpoint_returns_and_reuses_conversation_id(client):
    test_client, fake_agent_service, fake_db = client

    first_response = test_client.post(
        "/api/chat/agentic",
        json={"question": "How much does a family visa cost?"},
    )

    assert first_response.status_code == 200
    first_body = first_response.json()
    assert first_body["conversation_id"] == "conversation-1"
    assert first_body["agent_state"]["selected_tool"] == "clarification"

    second_response = test_client.post(
        "/api/chat/agentic",
        json={
            "conversation_id": first_body["conversation_id"],
            "question": "I am a spouse applying from outside the UK.",
        },
    )

    assert second_response.status_code == 200
    second_body = second_response.json()
    assert second_body["conversation_id"] == "conversation-1"
    assert second_body["agent_state"]["selected_tool"] == "fee_rule"
    assert fake_agent_service.calls[1]["conversation_id"] == "conversation-1"
    assert fake_db.committed is True


def test_agentic_endpoint_passes_explicit_multi_turn_context(client):
    test_client, fake_agent_service, _fake_db = client

    response = test_client.post(
        "/api/chat/agentic",
        json={
            "conversation_id": "conversation-1",
            "question": "I am applying from outside the UK.",
            "category": "family-visas",
            "prior_intent": "fees",
            "known_facts": {"relationship": "spouse"},
            "user_id": "00000000-0000-4000-8000-000000000001",
        },
    )

    assert response.status_code == 200
    call = fake_agent_service.calls[0]
    assert call["conversation_id"] == "conversation-1"
    assert call["category"] == "family-visas"
    assert call["prior_intent"] == "fees"
    assert call["known_facts"] == {"relationship": "spouse"}
    assert call["user_id"] == "00000000-0000-4000-8000-000000000001"


def test_agentic_endpoint_returns_400_for_invalid_conversation_id(client, monkeypatch):
    test_client, _fake_agent_service, fake_db = client

    class ErrorAgentV2Service:
        async def query(self, **kwargs):
            raise InvalidConversationIdError("not-a-uuid")

    monkeypatch.setattr(chat_api, "get_agent_v2_service", lambda: ErrorAgentV2Service())

    response = test_client.post(
        "/api/chat/agentic",
        json={"conversation_id": "not-a-uuid", "question": "Hello"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Invalid conversation_id"
    assert fake_db.rolled_back is True


def test_agentic_endpoint_returns_404_for_missing_conversation_id(client, monkeypatch):
    test_client, _fake_agent_service, fake_db = client

    class ErrorAgentV2Service:
        async def query(self, **kwargs):
            raise ConversationNotFoundError("00000000-0000-0000-0000-000000000000")

    monkeypatch.setattr(chat_api, "get_agent_v2_service", lambda: ErrorAgentV2Service())

    response = test_client.post(
        "/api/chat/agentic",
        json={
            "conversation_id": "00000000-0000-0000-0000-000000000000",
            "question": "Hello",
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Conversation not found"
    assert fake_db.rolled_back is True
