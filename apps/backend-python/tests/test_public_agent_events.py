from datetime import datetime, timezone

import pytest
from pydantic import TypeAdapter, ValidationError

from app.schemas.agent_events import PublicAgentEvent, public_agent_event_payload


adapter = TypeAdapter(PublicAgentEvent)


def base_event(**overrides):
    return {
        "schemaVersion": "agent-event.v1",
        "runId": "run-123",
        "sequence": 1,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        **overrides,
    }


def test_accepts_allowlisted_stage_activity():
    event = adapter.validate_python(
        base_event(
            type="activity",
            activityId="activity-1",
            kind="stage",
            name="retrieving_evidence",
            status="started",
            label="Searching GOV.UK guidance",
        )
    )

    assert event.model_dump(by_alias=True, mode="json")["activityId"] == "activity-1"


def test_wire_serializer_always_uses_camel_case_aliases():
    event = adapter.validate_python(
        base_event(type="run_started", label="Working on your question")
    )

    payload = public_agent_event_payload(event)

    assert payload["schemaVersion"] == "agent-event.v1"
    assert payload["runId"] == "run-123"
    assert "schema_version" not in payload
    assert "run_id" not in payload


def test_accepts_allowlisted_tool_activity_without_private_payload():
    event = adapter.validate_python(
        base_event(
            type="activity",
            activityId="tool-1",
            kind="tool",
            name="route_search",
            status="completed",
            label="Searched relevant GOV.UK guidance",
            detail="Relevant guidance was found.",
        )
    )

    payload = event.model_dump(by_alias=True, mode="json")
    assert payload["name"] == "route_search"
    assert "data" not in payload


def test_application_tool_event_exposes_trusted_display_name():
    event = adapter.validate_python(
        base_event(
            type="activity",
            activityId="tool-application-1",
            kind="tool",
            name="application_context_read",
            status="completed",
            label="Application details were reviewed",
            displayName="Application review",
        )
    )

    payload = event.model_dump(by_alias=True, mode="json")
    assert payload["displayName"] == "Application review"
    assert payload["name"] == "application_context_read"


@pytest.mark.parametrize("private_field", ["data", "trace", "prompt", "toolArguments"])
def test_rejects_unstructured_or_private_activity_fields(private_field):
    with pytest.raises(ValidationError):
        adapter.validate_python(
            base_event(
                type="activity",
                activityId="tool-1",
                kind="tool",
                name="route_search",
                status="started",
                label="Searching relevant guidance",
                **{private_field: {"secret": "must not cross the boundary"}},
            )
        )


def test_rejects_internal_tool_name():
    with pytest.raises(ValidationError):
        adapter.validate_python(
            base_event(
                type="activity",
                activityId="tool-1",
                kind="tool",
                name="internal_debug_tool",
                status="started",
                label="Running internal tool",
            )
        )


def test_rejects_mismatched_activity_kind_and_name():
    with pytest.raises(ValidationError):
        adapter.validate_python(
            base_event(
                type="activity",
                activityId="activity-1",
                kind="stage",
                name="route_search",
                status="started",
                label="Invalid activity",
            )
        )


def test_accepts_safe_thinking_summary_and_rejects_private_reasoning_fields():
    event = adapter.validate_python(
        base_event(
            type="thinking.delta",
            stepId="thinking-1",
            iteration=1,
            summaryKind="evidence_gap",
            delta="Checking the current Student visa document requirements.",
            isFinal=False,
        )
    )
    assert event.delta.startswith("Checking")

    with pytest.raises(ValidationError):
        adapter.validate_python(
            base_event(
                type="thinking.delta",
                stepId="thinking-1",
                iteration=1,
                summaryKind="evidence_gap",
                delta="Safe public summary",
                isFinal=False,
                chainOfThought="private reasoning must not cross the boundary",
            )
        )
