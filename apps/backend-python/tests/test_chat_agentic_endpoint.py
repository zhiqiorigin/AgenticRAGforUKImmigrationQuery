import asyncio
import json

import pytest
from fastapi.testclient import TestClient

from app.api import chat as chat_api
from app.core.memory.conversation_memory import ConversationNotFoundError, InvalidConversationIdError
from app.core.agent_core.runtime.events import (
    AgentRunEventEmitter,
    PublicEventStore,
    current_agent_event_emitter,
)
from app.schemas.agent_events import PublicActivityStatus
from app.schemas.chat import RAGQueryRequest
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
            emitter = current_agent_event_emitter()
            if emitter:
                activity_id = emitter.start_stage("query_understanding")
                emitter.finish_stage(
                    node_name="query_understanding",
                    activity_id=activity_id,
                    status=PublicActivityStatus.COMPLETED,
                )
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
    monkeypatch.setattr(chat_api, "get_agent_core_service", lambda: fake_agent_service)

    yield TestClient(app), fake_agent_service, fake_db

    app.dependency_overrides.clear()


def stream_events(response):
    return [
        json.loads(line.removeprefix("data: "))
        for line in response.text.splitlines()
        if line.startswith("data: ")
    ]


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


def test_agentic_endpoint_rejects_client_supplied_agent_decisions(client):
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

    assert response.status_code == 422
    assert fake_agent_service.calls == []


def test_agentic_endpoint_returns_400_for_invalid_conversation_id(client, monkeypatch):
    test_client, _fake_agent_service, fake_db = client

    class ErrorAgentV2Service:
        async def query(self, **kwargs):
            raise InvalidConversationIdError("not-a-uuid")

    monkeypatch.setattr(chat_api, "get_agent_core_service", lambda: ErrorAgentV2Service())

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

    monkeypatch.setattr(chat_api, "get_agent_core_service", lambda: ErrorAgentV2Service())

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


def test_agentic_stream_emits_real_lifecycle_and_commits_before_final(client, monkeypatch):
    test_client, fake_agent_service, fake_db = client
    sleep_delays = []
    original_sleep = asyncio.sleep

    async def tracked_sleep(delay):
        sleep_delays.append(delay)
        await original_sleep(0)

    monkeypatch.setattr(chat_api.asyncio, "sleep", tracked_sleep)

    response = test_client.post(
        "/api/chat/agentic/stream",
        json={"question": "How much does a family visa cost?"},
    )

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = stream_events(response)
    assert [event["type"] for event in events[:3]] == [
        "run_started",
        "activity",
        "activity",
    ]
    assert events[-1]["type"] == "final"
    answer_deltas = [
        event["delta"]
        for event in events
        if event["type"] == "answer_delta"
    ]
    assert answer_deltas
    assert "".join(answer_deltas) == events[-1]["response"]["answer"]
    assert sleep_delays.count(chat_api.PUBLIC_ANSWER_DELTA_INTERVAL_SECONDS) == len(answer_deltas)
    assert [event["sequence"] for event in events] == list(range(len(events)))
    assert events[1]["name"] == "understanding_question"
    assert events[1]["status"] == "started"
    assert events[2]["status"] == "completed"
    assert events[-1]["response"]["conversation_id"] == "conversation-1"
    assert fake_agent_service.calls[0]["run_id"] == events[0]["runId"]
    assert fake_db.committed is True
    assert fake_db.rolled_back is False


def test_agentic_stream_replays_only_events_after_client_cursor(client, monkeypatch):
    test_client, _fake_agent_service, _fake_db = client
    store = PublicEventStore()
    emitter = AgentRunEventEmitter(run_id="resume-run", store=store)
    emitter.emit_run_started()
    emitter.emit_status(phase="planning", label="Already delivered")
    monkeypatch.setattr(chat_api, "get_public_event_store", lambda: store)

    response = test_client.post(
        "/api/chat/agentic/stream",
        json={
            "question": "How much does a family visa cost?",
            "run_id": "resume-run",
            "after_sequence": 0,
        },
    )

    events = stream_events(response)
    assert events[0]["sequence"] == 1
    assert events[0]["type"] == "agent.status"
    assert all(event["sequence"] > 0 for event in events)
    assert all(event["type"] != "run_started" for event in events)


def test_agentic_stream_rolls_back_and_returns_safe_error(client, monkeypatch):
    test_client, _fake_agent_service, fake_db = client

    class ErrorAgentV2Service:
        async def query(self, **kwargs):
            raise RuntimeError("database-password=must-not-leak")

    monkeypatch.setattr(chat_api, "get_agent_core_service", lambda: ErrorAgentV2Service())

    response = test_client.post(
        "/api/chat/agentic/stream",
        json={"question": "Hello"},
    )

    events = stream_events(response)
    assert [event["type"] for event in events] == ["run_started", "error"]
    assert events[-1]["error"] == {
        "status": "failed",
        "code": "internal_error",
        "message": "The assistant could not complete this request.",
        "retryable": True,
    }
    assert "database-password" not in response.text
    assert fake_db.committed is False
    assert fake_db.rolled_back is True


def test_agentic_stream_cancels_background_run_and_rolls_back(client, monkeypatch):
    _test_client, _fake_agent_service, fake_db = client
    entered = asyncio.Event()
    cancelled = asyncio.Event()

    class SlowAgentV2Service:
        async def query(self, **kwargs):
            entered.set()
            try:
                await asyncio.sleep(60)
            except asyncio.CancelledError:
                cancelled.set()
                raise

    monkeypatch.setattr(chat_api, "get_agent_core_service", lambda: SlowAgentV2Service())

    async def close_stream():
        stream = chat_api._stream_agentic_query(
            request=RAGQueryRequest(question="Hello"),
            db=fake_db,
        )
        first_frame = await anext(stream)
        await entered.wait()
        await stream.aclose()
        return first_frame

    first_frame = asyncio.run(close_stream())

    assert '"type":"run_started"' in first_frame
    assert cancelled.is_set()
    assert fake_db.committed is False
    assert fake_db.rolled_back is True
