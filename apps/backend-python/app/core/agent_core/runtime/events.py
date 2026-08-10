from __future__ import annotations

import asyncio
import hashlib
import re
from contextlib import contextmanager
from contextvars import ContextVar
from datetime import datetime, timezone
from functools import wraps
from inspect import isawaitable
from threading import Lock
from typing import Callable, Iterator
from uuid import uuid4
from pydantic import BaseModel

from app.schemas.agent_events import (
    PublicActivityEvent,
    PublicActivityKind,
    PublicActivityStatus,
    PublicAgentError,
    PublicAgentEvent,
    PublicAgentStage,
    PublicAgentTool,
    PublicAnswerCompletedEvent,
    PublicAnswerDeltaEvent,
    PublicAnswerStartedEvent,
    PublicEvidenceUpdatedEvent,
    PublicCitationsUpdatedEvent,
    PublicErrorEvent,
    PublicFinalEvent,
    PublicRunErrorCode,
    PublicRunErrorStatus,
    PublicRunStartedEvent,
    PublicRetrievalStageEvent,
    PublicStatusEvent,
    PublicThinkingEvent,
    PublicVerificationEvent,
)
from app.schemas.chat import RAGQueryResponse


_STAGE_DESCRIPTORS: dict[str, tuple[PublicAgentStage, str]] = {
    "scope_decision": (PublicAgentStage.SCOPE_CHECK, "Checking the request scope"),
    "scope_response": (PublicAgentStage.GENERATING_ANSWER, "Preparing a safe response"),
    "query_understanding": (
        PublicAgentStage.UNDERSTANDING_QUESTION,
        "Understanding your question",
    ),
    "tool_dispatch": (PublicAgentStage.PLANNING_RESPONSE, "Planning the next evidence check"),
    "evidence_review": (
        PublicAgentStage.REVIEWING_EVIDENCE,
        "Reviewing the available GOV.UK evidence",
    ),
    "retrieval_reflection": (
        PublicAgentStage.REVIEWING_EVIDENCE,
        "Checking whether more evidence is needed",
    ),
    "evidence_answer": (
        PublicAgentStage.GENERATING_ANSWER,
        "Preparing an evidence-grounded answer",
    ),
    "critic": (PublicAgentStage.CHECKING_ANSWER, "Checking the answer"),
    "final_response": (
        PublicAgentStage.PREPARING_CITATIONS,
        "Preparing the final answer and citations",
    ),
}

class PublicToolPresentation(BaseModel):
    display_name: str
    started_label: str
    completed_label: str
    failed_label: str


_TOOL_LABELS: dict[PublicAgentTool, PublicToolPresentation] = {
    PublicAgentTool.ROUTE_SEARCH: PublicToolPresentation(
        display_name="Guidance search",
        started_label="Searching relevant GOV.UK guidance",
        completed_label="Relevant GOV.UK guidance was checked",
        failed_label="The GOV.UK guidance search could not be completed",
    ),
    PublicAgentTool.SECTION_LOOKUP: PublicToolPresentation(
        display_name="Guidance section",
        started_label="Checking a relevant GOV.UK section",
        completed_label="The relevant GOV.UK section was checked",
        failed_label="The GOV.UK section could not be checked",
    ),
    PublicAgentTool.FEE_RULE_LOOKUP: PublicToolPresentation(
        display_name="Fee checker",
        started_label="Checking the applicable fee rule",
        completed_label="The applicable fee rule was checked",
        failed_label="The fee rule could not be checked",
    ),
    PublicAgentTool.KNOWLEDGE_BASE_SEARCH: PublicToolPresentation(
        display_name="Policy search",
        started_label="Searching GOV.UK guidance",
        completed_label="GOV.UK guidance was checked",
        failed_label="The GOV.UK guidance search could not be completed",
    ),
    PublicAgentTool.APPLICATION_CASE_SEARCH: PublicToolPresentation(
        display_name="Application finder",
        started_label="Finding your application",
        completed_label="Application context was found",
        failed_label="An application could not be found",
    ),
    PublicAgentTool.APPLICATION_CONTEXT_READ: PublicToolPresentation(
        display_name="Application review",
        started_label="Reviewing your application",
        completed_label="Application details were reviewed",
        failed_label="The application could not be reviewed",
    ),
    PublicAgentTool.APPLICATION_CHANGE_PROPOSE: PublicToolPresentation(
        display_name="Suggested changes",
        started_label="Preparing suggested changes",
        completed_label="Suggested changes were prepared",
        failed_label="Suggested changes could not be prepared",
    ),
    PublicAgentTool.APPLICATION_TEMPLATE_RESOLVE: PublicToolPresentation(
        display_name="Template check",
        started_label="Checking the application template",
        completed_label="Application template was checked",
        failed_label="The application template could not be checked",
    ),
    PublicAgentTool.SUCCESS_PATTERN_SEARCH: PublicToolPresentation(
        display_name="Reference patterns",
        started_label="Checking approved reference patterns",
        completed_label="Approved reference patterns were checked",
        failed_label="Reference patterns could not be checked",
    ),
    PublicAgentTool.TEMPLATE_COMPARE: PublicToolPresentation(
        display_name="Form comparison",
        started_label="Comparing structured form information",
        completed_label="Structured form information was compared",
        failed_label="Structured form information could not be compared",
    ),
}

DEFAULT_VERIFIED_ANSWER_CHUNK_CHARS = 18
DEFAULT_PUBLIC_THINKING_CHUNK_CHARS = 36


class PublicEventStore:
    """Bounded process-local outbox used for replay and idempotent delivery."""

    def __init__(self, *, max_events_per_run: int = 512):
        self.max_events_per_run = max_events_per_run
        self._events: dict[str, list[PublicAgentEvent]] = {}
        self._lock = Lock()

    def append(self, event: PublicAgentEvent) -> None:
        with self._lock:
            events = self._events.setdefault(event.run_id, [])
            if events and event.sequence <= events[-1].sequence:
                raise ValueError("Public event sequence must be strictly increasing")
            events.append(event)
            if len(events) > self.max_events_per_run:
                del events[: len(events) - self.max_events_per_run]

    def replay(self, run_id: str, *, after_sequence: int = -1) -> list[PublicAgentEvent]:
        with self._lock:
            return [
                event
                for event in self._events.get(run_id, [])
                if event.sequence > after_sequence
            ]

    def next_sequence(self, run_id: str) -> int:
        with self._lock:
            events = self._events.get(run_id, [])
            return events[-1].sequence + 1 if events else 0


_PUBLIC_EVENT_STORE = PublicEventStore()


def get_public_event_store() -> PublicEventStore:
    return _PUBLIC_EVENT_STORE


def configure_public_event_store(store) -> None:
    """Install the process-wide durable store during application startup."""

    global _PUBLIC_EVENT_STORE
    _PUBLIC_EVENT_STORE = store


class PublicEventProjector:
    """Only projection boundary from internal summaries to public event text."""

    _allowed_summary_kinds = {
        "goal",
        "action_reason",
        "evidence_gap",
        "observation",
        "next_step",
    }
    _forbidden_markers = (
        "chain-of-thought",
        "chain of thought",
        "system prompt",
        "skill instruction",
        "tool arguments",
        "api key",
        "credential",
    )

    def thinking_summary(self, *, summary_kind: str, value: str) -> str | None:
        if summary_kind not in self._allowed_summary_kinds:
            return None
        normalized = " ".join(value.split())
        if any(marker in normalized.lower() for marker in self._forbidden_markers):
            return None
        normalized = re.sub(
            r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
            "[redacted]",
            normalized,
            flags=re.IGNORECASE,
        )
        return normalized[:600] or None


def chunk_verified_answer(
    answer: str,
    *,
    max_chars: int = DEFAULT_VERIFIED_ANSWER_CHUNK_CHARS,
) -> list[str]:
    """Split an approved answer without changing its canonical Markdown text."""

    if not answer:
        return []
    if max_chars < 16:
        raise ValueError("max_chars must be at least 16")

    chunks: list[str] = []
    remaining = answer
    while len(remaining) > max_chars:
        split_at = _preferred_chunk_boundary(remaining, max_chars=max_chars)
        chunks.append(remaining[:split_at])
        remaining = remaining[split_at:]
    if remaining:
        chunks.append(remaining)
    return chunks


def chunk_public_thinking(
    summary: str,
    *,
    max_chars: int = DEFAULT_PUBLIC_THINKING_CHUNK_CHARS,
) -> list[str]:
    """Split a projected public summary into visible, replayable deltas."""

    return chunk_verified_answer(summary, max_chars=max_chars)


def _preferred_chunk_boundary(value: str, *, max_chars: int) -> int:
    minimum_useful_chunk = max_chars // 2
    for separator in ("\n\n", "\n", " "):
        boundary = value.rfind(separator, 0, max_chars + 1)
        if boundary >= minimum_useful_chunk:
            return boundary + len(separator)
    return max_chars


class AgentRunEventEmitter:
    """Request-scoped producer for strictly public Agent events."""

    def __init__(
        self,
        *,
        run_id: str | None = None,
        store: PublicEventStore | None = None,
        projector: PublicEventProjector | None = None,
    ):
        self.run_id = run_id or str(uuid4())
        self._store = store or PublicEventStore()
        self._projector = projector or PublicEventProjector()
        self._sequence = self._store.next_sequence(self.run_id)
        self._queue: asyncio.Queue[PublicAgentEvent] = asyncio.Queue()
        self._terminal_emitted = False
        self._active_answer_id: str | None = None
        self._published_answer_offset = 0
        self._answer_completed = False

    def emit_run_started(self) -> None:
        self._emit(
            PublicRunStartedEvent(
                run_id=self.run_id,
                sequence=self._next_sequence(),
                timestamp=self._now(),
            )
        )

    def emit_status(self, *, phase: str, label: str) -> None:
        self._emit(
            PublicStatusEvent(
                run_id=self.run_id,
                sequence=self._next_sequence(),
                timestamp=self._now(),
                phase=PublicAgentStage(phase),
                label=label,
            )
        )

    def emit_thinking_summary(
        self,
        *,
        iteration: int,
        summary_kind: str,
        summary: str,
    ) -> None:
        safe_summary = self._projector.thinking_summary(
            summary_kind=summary_kind,
            value=summary,
        )
        if safe_summary is None:
            return
        step_id = f"thinking-{iteration}-{summary_kind}-{uuid4()}"
        common = {
            "run_id": self.run_id,
            "timestamp": self._now(),
            "step_id": step_id,
            "iteration": iteration,
            "summary_kind": summary_kind,
        }
        self._emit(
            PublicThinkingEvent(
                **common,
                sequence=self._next_sequence(),
                type="thinking.started",
                delta="",
                is_final=False,
            )
        )
        for delta in chunk_public_thinking(safe_summary):
            self._emit(
                PublicThinkingEvent(
                    **common,
                    sequence=self._next_sequence(),
                    type="thinking.delta",
                    delta=delta,
                    is_final=False,
                )
            )
        self._emit(
            PublicThinkingEvent(
                **common,
                sequence=self._next_sequence(),
                type="thinking.completed",
                delta="",
                is_final=True,
            )
        )

    def emit_retrieval_trace(self, trace: dict) -> None:
        stages = trace.get("stages") if isinstance(trace, dict) else None
        if not isinstance(stages, dict):
            return
        for stage in ("dense", "sparse", "fusion", "neural_rerank", "selection"):
            if stage in {"dense", "sparse"}:
                payload = (stages.get("parallel") or {}).get(stage, {})
            else:
                payload = stages.get(stage, {})
            if not isinstance(payload, dict):
                continue
            self._emit(
                PublicRetrievalStageEvent(
                    run_id=self.run_id,
                    sequence=self._next_sequence(),
                    timestamp=self._now(),
                    stage=stage,
                    status="degraded" if payload.get("degraded") else "completed",
                    candidate_count=int(
                        payload.get("candidate_count", payload.get("selected_count", 0))
                    ),
                )
            )

    def emit_evidence_updated(
        self,
        *,
        accepted_source_count: int,
        remaining_gap_count: int = 0,
    ) -> None:
        self._emit(
            PublicEvidenceUpdatedEvent(
                run_id=self.run_id,
                sequence=self._next_sequence(),
                timestamp=self._now(),
                accepted_source_count=accepted_source_count,
                remaining_gap_count=remaining_gap_count,
            )
        )

    def emit_verification(self, *, status: str) -> None:
        self._emit(
            PublicVerificationEvent(
                run_id=self.run_id,
                sequence=self._next_sequence(),
                timestamp=self._now(),
                type=f"verification.{status}",
            )
        )

    def start_stage(self, node_name: str) -> str | None:
        descriptor = _STAGE_DESCRIPTORS.get(node_name)
        if descriptor is None:
            return None
        name, label = descriptor
        activity_id = f"stage-{node_name}-{uuid4()}"
        self._emit_activity(
            activity_id=activity_id,
            kind=PublicActivityKind.STAGE,
            name=name,
            status=PublicActivityStatus.STARTED,
            label=label,
        )
        return activity_id

    def finish_stage(
        self,
        *,
        node_name: str,
        activity_id: str | None,
        status: PublicActivityStatus,
    ) -> None:
        if activity_id is None:
            return
        descriptor = _STAGE_DESCRIPTORS.get(node_name)
        if descriptor is None:
            return
        name, label = descriptor
        self._emit_activity(
            activity_id=activity_id,
            kind=PublicActivityKind.STAGE,
            name=name,
            status=status,
            label=label,
        )

    def start_tool(self, tool_name: str, *, activity_id: str | None = None) -> str | None:
        try:
            public_name = PublicAgentTool(tool_name)
        except ValueError:
            return None
        activity_id = activity_id or f"tool-{public_name.value}-{uuid4()}"
        self._emit_activity(
            activity_id=activity_id,
            kind=PublicActivityKind.TOOL,
            name=public_name,
            status=PublicActivityStatus.STARTED,
            label=_TOOL_LABELS[public_name].started_label,
            display_name=_TOOL_LABELS[public_name].display_name,
        )
        return activity_id

    def finish_tool(
        self,
        *,
        tool_name: str,
        activity_id: str | None,
        status: PublicActivityStatus,
    ) -> None:
        if activity_id is None:
            return
        try:
            public_name = PublicAgentTool(tool_name)
        except ValueError:
            return
        labels = _TOOL_LABELS[public_name]
        label = (
            labels.failed_label
            if status == PublicActivityStatus.FAILED
            else labels.completed_label
        )
        self._emit_activity(
            activity_id=activity_id,
            kind=PublicActivityKind.TOOL,
            name=public_name,
            status=status,
            label=label,
            display_name=labels.display_name,
        )

    def emit_final(self, response: RAGQueryResponse) -> None:
        self._emit_terminal(
            PublicFinalEvent(
                run_id=self.run_id,
                sequence=self._next_sequence(),
                timestamp=self._now(),
                response=response,
            )
        )

    def emit_answer_delta(
        self,
        delta: str,
        *,
        offset: int | None = None,
    ) -> None:
        if not delta:
            return
        self._emit(
            PublicAnswerDeltaEvent(
                run_id=self.run_id,
                sequence=self._next_sequence(),
                timestamp=self._now(),
                delta=delta,
                offset=offset,
            )
        )

    def begin_answer_stream(self) -> str:
        if self._active_answer_id is not None:
            raise RuntimeError("An answer stream is already active")
        self._active_answer_id = str(uuid4())
        self._published_answer_offset = 0
        self._emit(
            PublicAnswerStartedEvent(
                run_id=self.run_id,
                sequence=self._next_sequence(),
                timestamp=self._now(),
                answer_id=self._active_answer_id,
            )
        )
        return self._active_answer_id

    def stream_answer_delta(self, delta: str) -> None:
        if not delta:
            return
        if self._active_answer_id is None or self._answer_completed:
            raise RuntimeError("No active answer stream")
        self.emit_answer_delta(
            delta,
            offset=self._published_answer_offset,
        )
        self._published_answer_offset += len(delta)

    def complete_answer_stream(self, answer: str) -> None:
        if self._active_answer_id is None or self._answer_completed:
            raise RuntimeError("No active answer stream")
        if self._published_answer_offset != len(answer):
            raise ValueError("Published answer offset does not match canonical answer")
        self._emit(
            PublicAnswerCompletedEvent(
                run_id=self.run_id,
                sequence=self._next_sequence(),
                timestamp=self._now(),
                answer_id=self._active_answer_id,
                answer_hash=hashlib.sha256(answer.encode("utf-8")).hexdigest(),
                character_count=len(answer),
            )
        )
        self._answer_completed = True

    def emit_verified_answer(
        self,
        response: RAGQueryResponse,
        *,
        max_chunk_chars: int = DEFAULT_VERIFIED_ANSWER_CHUNK_CHARS,
    ) -> None:
        """Publish the canonical answer returned by the active Agent runtime."""

        for delta in chunk_verified_answer(
            response.answer,
            max_chars=max_chunk_chars,
        ):
            self.emit_answer_delta(delta)
        self.emit_final(response)

    def emit_verified_answer_stream(
        self,
        response: RAGQueryResponse,
        *,
        max_chunk_chars: int = DEFAULT_VERIFIED_ANSWER_CHUNK_CHARS,
    ) -> None:
        """Finish an evidence-approved answer stream and publish its canonical result."""

        if not self._answer_completed:
            self.begin_answer_stream()
            for delta in chunk_verified_answer(response.answer, max_chars=max_chunk_chars):
                self.stream_answer_delta(delta)
            self.complete_answer_stream(response.answer)
        self._emit(
            PublicCitationsUpdatedEvent(
                run_id=self.run_id,
                sequence=self._next_sequence(),
                timestamp=self._now(),
                source_ids=[citation.source_id for citation in response.citations],
            )
        )
        self.emit_final(response)

    def emit_error(
        self,
        *,
        status: PublicRunErrorStatus,
        code: PublicRunErrorCode,
        message: str,
        retryable: bool,
    ) -> None:
        self._emit_terminal(
            PublicErrorEvent(
                run_id=self.run_id,
                sequence=self._next_sequence(),
                timestamp=self._now(),
                error=PublicAgentError(
                    status=status,
                    code=code,
                    message=message,
                    retryable=retryable,
                ),
            )
        )

    async def next_event(self) -> PublicAgentEvent:
        return await self._queue.get()

    def replay(self, *, after_sequence: int = -1) -> list[PublicAgentEvent]:
        return self._store.replay(self.run_id, after_sequence=after_sequence)

    def _emit_activity(
        self,
        *,
        activity_id: str,
        kind: PublicActivityKind,
        name: PublicAgentStage | PublicAgentTool,
        status: PublicActivityStatus,
        label: str,
        display_name: str | None = None,
    ) -> None:
        self._emit(
            PublicActivityEvent(
                run_id=self.run_id,
                sequence=self._next_sequence(),
                timestamp=self._now(),
                activity_id=activity_id,
                kind=kind,
                name=name,
                status=status,
                label=label,
                display_name=display_name or label,
            )
        )

    def _emit(self, event: PublicAgentEvent) -> None:
        if self._terminal_emitted:
            return
        self._store.append(event)
        self._queue.put_nowait(event)

    def _emit_terminal(self, event: PublicFinalEvent | PublicErrorEvent) -> None:
        if self._terminal_emitted:
            return
        self._terminal_emitted = True
        self._store.append(event)
        self._queue.put_nowait(event)

    def _next_sequence(self) -> int:
        sequence = self._sequence
        self._sequence += 1
        return sequence

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)


_current_emitter: ContextVar[AgentRunEventEmitter | None] = ContextVar(
    "agent_run_event_emitter",
    default=None,
)


def current_agent_event_emitter() -> AgentRunEventEmitter | None:
    return _current_emitter.get()


@contextmanager
def bind_agent_event_emitter(emitter: AgentRunEventEmitter) -> Iterator[None]:
    token = _current_emitter.set(emitter)
    try:
        yield
    finally:
        _current_emitter.reset(token)


def trace_public_tool(tool_name: PublicAgentTool | str) -> Callable:
    """Emit public tool lifecycle events without exposing arguments or results."""

    normalized_name = PublicAgentTool(tool_name).value

    def decorator(func):
        @wraps(func)
        async def wrapped(*args, **kwargs):
            emitter = current_agent_event_emitter()
            runtime = kwargs.get("runtime")
            tool_call_id = getattr(runtime, "tool_call_id", None)
            activity_id = (
                emitter.start_tool(normalized_name, activity_id=tool_call_id) if emitter else None
            )
            try:
                result = func(*args, **kwargs)
                if isawaitable(result):
                    result = await result
            except BaseException:
                if emitter:
                    emitter.finish_tool(
                        tool_name=normalized_name,
                        activity_id=activity_id,
                        status=PublicActivityStatus.FAILED,
                    )
                raise
            if emitter:
                emitter.finish_tool(
                    tool_name=normalized_name,
                    activity_id=activity_id,
                    status=PublicActivityStatus.COMPLETED,
                )
            return result

        return wrapped

    return decorator


def trace_public_stage(node_name: str) -> Callable:
    """Emit a public stage lifecycle without changing internal node trace semantics."""

    def decorator(func):
        @wraps(func)
        async def wrapped(*args, **kwargs):
            emitter = current_agent_event_emitter()
            activity_id = emitter.start_stage(node_name) if emitter else None
            try:
                result = func(*args, **kwargs)
                if isawaitable(result):
                    result = await result
            except BaseException:
                if emitter:
                    emitter.finish_stage(
                        node_name=node_name,
                        activity_id=activity_id,
                        status=PublicActivityStatus.FAILED,
                    )
                raise
            if emitter:
                emitter.finish_stage(
                    node_name=node_name,
                    activity_id=activity_id,
                    status=PublicActivityStatus.COMPLETED,
                )
            return result

        return wrapped

    return decorator
