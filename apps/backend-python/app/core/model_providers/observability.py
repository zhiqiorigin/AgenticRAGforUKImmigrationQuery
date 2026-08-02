from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass, field
from time import perf_counter
from typing import Any, Iterator
from uuid import uuid4

try:
    from opentelemetry import metrics
    _meter = metrics.get_meter("ukvisacompass.agent")
    _model_calls = _meter.create_counter("ukvc_model_calls")
    _model_tokens = _meter.create_counter("ukvc_model_tokens")
    _model_duration = _meter.create_histogram("ukvc_model_call_duration_ms", unit="ms")
except ImportError:  # pragma: no cover - optional local dependency
    _model_calls = _model_tokens = _model_duration = None


@dataclass
class ModelCallUsage:
    call_id: str
    provider: str
    model: str
    operation: str
    input_tokens: int = 0
    output_tokens: int = 0
    total_tokens: int = 0
    cached_input_tokens: int = 0
    reasoning_tokens: int = 0
    duration_ms: float = 0
    status: str = "completed"
    retry_index: int = 0
    usage_verified: bool = False

    def public_dict(self) -> dict[str, Any]:
        return {
            "callId": self.call_id,
            "provider": self.provider,
            "model": self.model,
            "operation": self.operation,
            "inputTokens": self.input_tokens,
            "outputTokens": self.output_tokens,
            "totalTokens": self.total_tokens,
            "cachedInputTokens": self.cached_input_tokens,
            "reasoningTokens": self.reasoning_tokens,
            "durationMs": round(self.duration_ms, 3),
            "status": self.status,
            "retryIndex": self.retry_index,
        }


@dataclass
class RunUsageRecorder:
    run_id: str
    calls: list[ModelCallUsage] = field(default_factory=list)

    def start(self, provider: str, model: str, operation: str) -> tuple[ModelCallUsage, float]:
        call = ModelCallUsage(
            call_id=str(uuid4()), provider=provider, model=model, operation=operation
        )
        return call, perf_counter()

    def finish(self, call: ModelCallUsage, started: float, message: Any = None, status: str = "completed") -> None:
        call.duration_ms = (perf_counter() - started) * 1000
        call.status = status
        if message is not None:
            apply_usage(call, message)
        self.calls.append(call)
        attributes = {"provider": call.provider, "model": call.model, "operation": call.operation, "status": call.status}
        if _model_calls: _model_calls.add(1, attributes)
        if _model_duration: _model_duration.record(call.duration_ms, attributes)
        if _model_tokens:
            _model_tokens.add(call.input_tokens, {**attributes, "direction": "input"})
            _model_tokens.add(call.output_tokens, {**attributes, "direction": "output"})

    def totals(self) -> dict[str, int]:
        return {
            "input_tokens": sum(call.input_tokens for call in self.calls),
            "output_tokens": sum(call.output_tokens for call in self.calls),
            "total_tokens": sum(call.total_tokens for call in self.calls),
            "cached_input_tokens": sum(call.cached_input_tokens for call in self.calls),
            "reasoning_tokens": sum(call.reasoning_tokens for call in self.calls),
        }


_current_recorder: ContextVar[RunUsageRecorder | None] = ContextVar(
    "model_usage_recorder", default=None
)


@contextmanager
def bind_run_usage(recorder: RunUsageRecorder) -> Iterator[RunUsageRecorder]:
    token = _current_recorder.set(recorder)
    try:
        yield recorder
    finally:
        _current_recorder.reset(token)


def current_run_usage() -> RunUsageRecorder | None:
    return _current_recorder.get()


def apply_usage(call: ModelCallUsage, message: Any) -> None:
    metadata = getattr(message, "usage_metadata", None) or {}
    response_metadata = getattr(message, "response_metadata", None) or {}
    if not metadata and isinstance(response_metadata, dict):
        metadata = response_metadata.get("token_usage") or response_metadata.get("usage") or {}
    if not isinstance(metadata, dict):
        return
    call.input_tokens = _integer(metadata, "input_tokens", "prompt_tokens")
    call.output_tokens = _integer(metadata, "output_tokens", "completion_tokens")
    call.total_tokens = _integer(metadata, "total_tokens") or call.input_tokens + call.output_tokens
    input_details = metadata.get("input_token_details") or metadata.get("prompt_tokens_details") or {}
    output_details = metadata.get("output_token_details") or metadata.get("completion_tokens_details") or {}
    if isinstance(input_details, dict):
        call.cached_input_tokens = _integer(input_details, "cache_read", "cached_tokens")
    if isinstance(output_details, dict):
        call.reasoning_tokens = _integer(output_details, "reasoning", "reasoning_tokens")
    call.usage_verified = any(
        key in metadata for key in ("input_tokens", "prompt_tokens", "output_tokens", "completion_tokens", "total_tokens")
    )


def _integer(values: dict[str, Any], *keys: str) -> int:
    for key in keys:
        value = values.get(key)
        if isinstance(value, (int, float)) and value >= 0:
            return int(value)
    return 0
