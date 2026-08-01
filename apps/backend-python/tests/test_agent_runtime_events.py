import asyncio
from types import SimpleNamespace

import pytest

from app.core.agent_core.runtime.events import (
    AgentRunEventEmitter,
    PublicEventStore,
    bind_agent_event_emitter,
    chunk_public_thinking,
    chunk_verified_answer,
    trace_public_tool,
)
from app.core.agent_v2.runtime.tracing import trace_node
from app.schemas.agent_events import PublicAgentTool
from app.schemas.chat import AgentState, RAGQueryResponse


def test_trace_node_emits_started_and_completed_for_real_execution_boundary():
    async def run():
        emitter = AgentRunEventEmitter(run_id="run-1")

        @trace_node("query_understanding")
        async def node(_state):
            return {}

        with bind_agent_event_emitter(emitter):
            await node({})

        started = await emitter.next_event()
        completed = await emitter.next_event()
        assert started.type == "activity"
        assert started.kind == "stage"
        assert started.name == "understanding_question"
        assert started.status == "started"
        assert completed.activity_id == started.activity_id
        assert completed.status == "completed"

    asyncio.run(run())


def test_trace_node_emits_failed_without_exposing_exception():
    async def run():
        emitter = AgentRunEventEmitter(run_id="run-1")

        @trace_node("critic")
        async def node(_state):
            raise RuntimeError("private failure details")

        with bind_agent_event_emitter(emitter):
            with pytest.raises(RuntimeError):
                await node({})

        started = await emitter.next_event()
        failed = await emitter.next_event()
        assert started.status == "started"
        assert failed.status == "failed"
        assert failed.detail is None
        assert "private failure details" not in failed.label

    asyncio.run(run())


def test_tool_decorator_emits_allowlisted_lifecycle_without_arguments():
    async def run():
        emitter = AgentRunEventEmitter(run_id="run-1")
        runtime = SimpleNamespace(tool_call_id="tool-call-1")

        @trace_public_tool(PublicAgentTool.ROUTE_SEARCH)
        async def run_tool(*, query, runtime):
            return f"found:{query}:{runtime.tool_call_id}"

        with bind_agent_event_emitter(emitter):
            result = await run_tool(query="private user query", runtime=runtime)

        started = await emitter.next_event()
        completed = await emitter.next_event()
        assert result == "found:private user query:tool-call-1"
        assert started.kind == "tool"
        assert started.name == "route_search"
        assert started.activity_id == "tool-call-1"
        assert completed.activity_id == "tool-call-1"
        assert "private user query" not in started.model_dump_json()
        assert "private user query" not in completed.model_dump_json()

    asyncio.run(run())


def test_tool_decorator_emits_failed_and_reraises():
    async def run():
        emitter = AgentRunEventEmitter(run_id="run-1")

        @trace_public_tool(PublicAgentTool.SECTION_LOOKUP)
        async def run_tool(*, runtime):
            raise ValueError("private tool error")

        with bind_agent_event_emitter(emitter):
            with pytest.raises(ValueError):
                await run_tool(runtime=SimpleNamespace(tool_call_id="tool-call-2"))

        started = await emitter.next_event()
        failed = await emitter.next_event()
        assert started.status == "started"
        assert failed.status == "failed"
        assert failed.activity_id == "tool-call-2"
        assert "private tool error" not in failed.model_dump_json()

    asyncio.run(run())


def test_chunk_verified_answer_preserves_canonical_markdown():
    answer = (
        "## Always required\n\n"
        "- A current passport or other valid travel documentation\n"
        "- A Confirmation of Acceptance for Studies from your course provider\n\n"
        "## Depending on your circumstances\n\n"
        "- Proof of funds\n"
        "- A valid ATAS certificate"
    )

    chunks = chunk_verified_answer(answer, max_chars=80)

    assert len(chunks) > 1
    assert "".join(chunks) == answer
    assert chunks[0].endswith("\n")
    assert all(chunk for chunk in chunks)


def test_public_thinking_summary_is_split_into_visible_deltas():
    summary = (
        "The current evidence does not yet cover the requested Student visa "
        "financial requirement, so another targeted search is needed."
    )

    chunks = chunk_public_thinking(summary, max_chars=36)

    assert len(chunks) > 1
    assert "".join(chunks) == summary


def test_emitter_streams_verified_answer_before_canonical_final():
    async def run():
        emitter = AgentRunEventEmitter(run_id="run-verified")
        response = RAGQueryResponse(
            question="What documents do I need?",
            answer=(
                "## Always required\n\n"
                "- A current passport\n"
                "- A Confirmation of Acceptance for Studies"
            ),
            citations=[],
            retrieval_count=0,
            agent_state=AgentState(),
        )

        emitter.emit_verified_answer(response, max_chunk_chars=32)

        events = []
        while True:
            event = await emitter.next_event()
            events.append(event)
            if event.type == "final":
                break

        assert events[-1].type == "final"
        assert all(event.type == "answer_delta" for event in events[:-1])
        assert "".join(event.delta for event in events[:-1]) == response.answer
        assert events[-1].response.answer == response.answer
        assert [event.sequence for event in events] == list(range(len(events)))

    asyncio.run(run())


def test_default_verified_answer_stream_has_multiple_deltas_for_short_answer():
    async def run():
        emitter = AgentRunEventEmitter(run_id="run-visible-stream")
        response = RAGQueryResponse(
            question="How much is the visa fee?",
            answer="The application fee depends on where and how you apply.",
            citations=[],
            retrieval_count=0,
            agent_state=AgentState(),
        )

        emitter.emit_verified_answer_stream(response)
        events = emitter.replay()
        deltas = [event for event in events if event.type == "answer_delta"]

        assert len(deltas) > 1
        assert "".join(event.delta for event in deltas) == response.answer
        assert [event.offset for event in deltas] == [
            sum(len(previous.delta) for previous in deltas[:index])
            for index in range(len(deltas))
        ]

    asyncio.run(run())


def test_provider_stream_is_not_duplicated_when_canonical_result_is_published():
    async def run():
        emitter = AgentRunEventEmitter(run_id="run-provider-stream")
        answer = "Direct provider token stream."
        response = RAGQueryResponse(
            question="What evidence is required?",
            answer=answer,
            citations=[],
            retrieval_count=0,
            agent_state=AgentState(),
        )

        emitter.begin_answer_stream()
        emitter.stream_answer_delta("Direct provider ")
        emitter.stream_answer_delta("token stream.")
        emitter.complete_answer_stream(answer)
        emitter.emit_verified_answer_stream(response)

        events = emitter.replay()
        assert [event.type for event in events] == [
            "answer.started",
            "answer_delta",
            "answer_delta",
            "answer.completed",
            "citations.updated",
            "final",
        ]
        assert "".join(
            event.delta for event in events if event.type == "answer_delta"
        ) == answer

    asyncio.run(run())


def test_event_store_replays_canonical_answer_without_regeneration():
    async def run():
        store = PublicEventStore()
        response = RAGQueryResponse(
            question="What documents do I need?",
            answer="A current passport is required.",
            citations=[],
            retrieval_count=0,
            agent_state=AgentState(),
        )
        first = AgentRunEventEmitter(run_id="replay-run", store=store)
        first.emit_run_started()
        first.emit_verified_answer_stream(response, max_chunk_chars=32)

        resumed = AgentRunEventEmitter(run_id="replay-run", store=store)
        events = resumed.replay()

        assert events[0].type == "run_started"
        assert events[-1].type == "final"
        deltas = [event for event in events if event.type == "answer_delta"]
        assert "".join(event.delta for event in deltas) == response.answer
        assert [event.offset for event in deltas] == [0]
        assert resumed._sequence == events[-1].sequence + 1

    asyncio.run(run())
