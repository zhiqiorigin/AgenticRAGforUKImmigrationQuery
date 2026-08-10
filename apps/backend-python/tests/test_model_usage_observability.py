from types import SimpleNamespace

from app.core.model_providers.observability import ModelCallUsage, RunUsageRecorder, apply_usage


def test_normalizes_provider_usage_metadata():
    call = ModelCallUsage(call_id="call-1", provider="openai", model="test", operation="invoke")
    message = SimpleNamespace(usage_metadata={
        "input_tokens": 120,
        "output_tokens": 30,
        "total_tokens": 150,
        "input_token_details": {"cache_read": 20},
        "output_token_details": {"reasoning": 7},
    })
    apply_usage(call, message)
    assert call.input_tokens == 120
    assert call.output_tokens == 30
    assert call.total_tokens == 150
    assert call.cached_input_tokens == 20
    assert call.reasoning_tokens == 7
    assert call.usage_verified is True


def test_missing_usage_is_explicit_not_verified_zero():
    call = ModelCallUsage(call_id="call-2", provider="ollama", model="test", operation="invoke")
    apply_usage(call, SimpleNamespace(usage_metadata=None, response_metadata={}))
    assert call.total_tokens == 0
    assert call.usage_verified is False


def test_run_totals_include_every_call():
    recorder = RunUsageRecorder("run-1")
    recorder.calls.extend([
        ModelCallUsage(call_id="1", provider="x", model="m", operation="route", input_tokens=10, output_tokens=2, total_tokens=12),
        ModelCallUsage(call_id="2", provider="x", model="m", operation="answer", input_tokens=20, output_tokens=8, total_tokens=28),
    ])
    assert recorder.totals()["total_tokens"] == 40
