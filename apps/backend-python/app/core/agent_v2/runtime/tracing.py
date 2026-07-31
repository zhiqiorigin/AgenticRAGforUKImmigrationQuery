from dataclasses import dataclass, field
from datetime import datetime, timezone
from functools import wraps
from inspect import isawaitable
from time import perf_counter
from typing import Any

from langchain_core.messages import AIMessage

from app.core.agent_v2.runtime.events import current_agent_event_emitter
from app.schemas.agent_events import PublicActivityStatus


@dataclass(frozen=True)
class ToolCallTrace:
    tool: str
    query: str | None = None
    namespace: str | None = None
    result_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class TokenUsage:
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0

    def __add__(self, other: "TokenUsage") -> "TokenUsage":
        return TokenUsage(
            input_tokens=self.input_tokens + other.input_tokens,
            output_tokens=self.output_tokens + other.output_tokens,
            total_tokens=self.total_tokens + other.total_tokens,
        )


@dataclass(frozen=True)
class NodeTrace:
    node: str
    started_at: str
    ended_at: str
    duration_ms: float
    token_usage: TokenUsage = field(default_factory=TokenUsage)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def token_usage_from_message(message: AIMessage) -> TokenUsage:
    usage = message.usage_metadata or {}
    if not usage:
        usage = message.response_metadata.get("token_usage", {})
    input_tokens = int(usage.get("input_tokens", usage.get("prompt_tokens", 0)) or 0)
    output_tokens = int(usage.get("output_tokens", usage.get("completion_tokens", 0)) or 0)
    total_tokens = int(usage.get("total_tokens", input_tokens + output_tokens) or 0)
    return TokenUsage(input_tokens=input_tokens, output_tokens=output_tokens, total_tokens=total_tokens)


def token_usage_from_update(update: dict[str, Any]) -> TokenUsage:
    total = TokenUsage()
    for message in update.get("messages", []):
        if isinstance(message, AIMessage):
            total += token_usage_from_message(message)
    return total


def final_content_message(message: AIMessage, *, name: str) -> AIMessage:
    """Keep only final model content when persisting an Agent graph message.

    Reasoning-capable Ollama models store thinking in
    ``additional_kwargs['reasoning_content']``. That private reasoning must
    not become context for later Agent nodes or be persisted with the graph.
    """

    return AIMessage(
        content=message.content,
        name=name,
        usage_metadata=message.usage_metadata,
        response_metadata=message.response_metadata,
    )


def trace_node(node_name: str):
    """Record timing and model usage for a successful LangGraph node call."""

    def decorator(func):
        @wraps(func)
        async def wrapped(*args, **kwargs):
            emitter = current_agent_event_emitter()
            activity_id = emitter.start_stage(node_name) if emitter else None
            started_at = utc_now_iso()
            started = perf_counter()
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
            ended_at = utc_now_iso()
            trace = NodeTrace(
                node=node_name,
                started_at=started_at,
                ended_at=ended_at,
                duration_ms=round((perf_counter() - started) * 1000, 3),
                token_usage=token_usage_from_update(result),
            )
            if emitter:
                emitter.finish_stage(
                    node_name=node_name,
                    activity_id=activity_id,
                    status=PublicActivityStatus.COMPLETED,
                )
            return {**result, "node_traces": [trace]}

        return wrapped

    return decorator


def finalize_run_trace(
    *,
    response: Any,
    node_traces: list[NodeTrace],
    trace_id: str,
    started_at: str,
    started_perf: float,
) -> None:
    """Attach serializable run/node metrics to the stable API response."""
    total_usage = TokenUsage()
    for trace in node_traces:
        total_usage += trace.token_usage
    response.agent_state.node_traces = [
        {
            "node": trace.node,
            "started_at": trace.started_at,
            "ended_at": trace.ended_at,
            "duration_ms": trace.duration_ms,
            "token_usage": trace.token_usage.__dict__,
        }
        for trace in node_traces
    ]
    response.agent_state.token_usage = total_usage.__dict__
    tool_calls = list(response.agent_state.tool_calls or [])
    candidate_ids = [
        candidate.get("chunk_id")
        for retrieval in response.agent_state.retrieval_trace or []
        for candidate in retrieval.get("candidates", [])
        if candidate.get("chunk_id")
    ]
    response.agent_state.run_trace = {
        "trace_id": trace_id,
        "started_at": started_at,
        "ended_at": utc_now_iso(),
        "duration_ms": round((perf_counter() - started_perf) * 1000, 3),
        "tool_call_count": len(tool_calls),
        "global_fallback_count": sum(
            1
            for call in tool_calls
            if (call.get("metadata") or {}).get("global_fallback_used") is True
        ),
        "retrieved_candidate_count": len(candidate_ids),
        "duplicate_chunk_count": len(candidate_ids) - len(set(candidate_ids)),
    }
