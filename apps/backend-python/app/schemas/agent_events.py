from __future__ import annotations

from datetime import datetime
from enum import Enum
from typing import Annotated, Any, Literal

from pydantic import BaseModel, ConfigDict, Field, TypeAdapter, model_validator

from app.schemas.chat import RAGQueryResponse


def _to_camel(value: str) -> str:
    head, *tail = value.split("_")
    return head + "".join(part.capitalize() for part in tail)


class PublicAgentStage(str, Enum):
    SCOPE_CHECK = "scope_check"
    UNDERSTANDING_QUESTION = "understanding_question"
    PLANNING_RESPONSE = "planning_response"
    RETRIEVING_EVIDENCE = "retrieving_evidence"
    REVIEWING_EVIDENCE = "reviewing_evidence"
    GENERATING_ANSWER = "generating_answer"
    CHECKING_ANSWER = "checking_answer"
    PREPARING_CITATIONS = "preparing_citations"
    ROUTING = "routing"
    PLANNING = "planning"
    SEARCHING = "searching"
    OBSERVING = "observing"
    EVALUATING = "evaluating"
    DRAFTING = "drafting"
    VERIFYING = "verifying"
    STREAMING = "streaming"
    COMPLETED = "completed"


class PublicAgentTool(str, Enum):
    ROUTE_SEARCH = "route_search"
    SECTION_LOOKUP = "section_lookup"
    FEE_RULE_LOOKUP = "fee_rule_lookup"
    KNOWLEDGE_BASE_SEARCH = "knowledge_base_search"
    APPLICATION_CASE_SEARCH = "application_case_search"
    APPLICATION_CONTEXT_READ = "application_context_read"
    APPLICATION_CHANGE_PROPOSE = "application_change_propose"
    APPLICATION_TEMPLATE_RESOLVE = "application_template_resolve"
    SUCCESS_PATTERN_SEARCH = "success_pattern_search"
    TEMPLATE_COMPARE = "template_compare"


class PublicActivityKind(str, Enum):
    STAGE = "stage"
    TOOL = "tool"


class PublicActivityStatus(str, Enum):
    STARTED = "started"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


class PublicRunErrorStatus(str, Enum):
    FAILED = "failed"
    CANCELLED = "cancelled"
    TIMED_OUT = "timed_out"


class PublicRunErrorCode(str, Enum):
    TIMEOUT = "timeout"
    CANCELLED = "cancelled"
    UPSTREAM_ERROR = "upstream_error"
    INTERNAL_ERROR = "internal_error"


class PublicAgentEventBase(BaseModel):
    """Stable, user-safe wire fields shared by every public Agent event."""

    model_config = ConfigDict(
        alias_generator=_to_camel,
        populate_by_name=True,
        extra="forbid",
    )

    schema_version: Literal["agent-event.v1"] = "agent-event.v1"
    run_id: str = Field(min_length=1, max_length=128)
    sequence: int = Field(ge=0)
    timestamp: datetime


class PublicRunStartedEvent(PublicAgentEventBase):
    type: Literal["run_started"] = "run_started"
    label: str = Field(default="Working on your question", min_length=1, max_length=120)


class PublicActivityEvent(PublicAgentEventBase):
    type: Literal["activity"] = "activity"
    activity_id: str = Field(min_length=1, max_length=128)
    kind: PublicActivityKind
    name: PublicAgentStage | PublicAgentTool
    status: PublicActivityStatus
    label: str = Field(min_length=1, max_length=120)
    display_name: str = Field(
        default="Assistant activity",
        min_length=1,
        max_length=120,
    )
    detail: str | None = Field(default=None, max_length=240)

    @model_validator(mode="after")
    def validate_name_matches_kind(self) -> "PublicActivityEvent":
        if self.kind == PublicActivityKind.STAGE and not isinstance(self.name, PublicAgentStage):
            raise ValueError("stage activity requires a public stage name")
        if self.kind == PublicActivityKind.TOOL and not isinstance(self.name, PublicAgentTool):
            raise ValueError("tool activity requires an allowlisted public tool name")
        return self


class PublicAnswerDeltaEvent(PublicAgentEventBase):
    type: Literal["answer_delta"] = "answer_delta"
    delta: str
    offset: int | None = Field(default=None, ge=0)


class PublicStatusEvent(PublicAgentEventBase):
    type: Literal["agent.status"] = "agent.status"
    phase: PublicAgentStage
    label: str = Field(min_length=1, max_length=160)


class PublicThinkingEvent(PublicAgentEventBase):
    type: Literal["thinking.started", "thinking.delta", "thinking.completed"]
    step_id: str = Field(min_length=1, max_length=128)
    iteration: int = Field(ge=1)
    summary_kind: Literal[
        "goal",
        "action_reason",
        "evidence_gap",
        "observation",
        "next_step",
    ]
    delta: str = Field(max_length=600)
    is_final: bool


class PublicRetrievalStageEvent(PublicAgentEventBase):
    type: Literal["retrieval.stage"] = "retrieval.stage"
    stage: Literal["dense", "sparse", "fusion", "neural_rerank", "selection"]
    status: Literal["completed", "degraded"]
    candidate_count: int = Field(default=0, ge=0)


class PublicEvidenceUpdatedEvent(PublicAgentEventBase):
    type: Literal["evidence.updated"] = "evidence.updated"
    accepted_source_count: int = Field(ge=0)
    remaining_gap_count: int = Field(default=0, ge=0)


class PublicVerificationEvent(PublicAgentEventBase):
    type: Literal[
        "verification.started",
        "verification.retrying",
        "verification.completed",
    ]


class PublicAnswerStartedEvent(PublicAgentEventBase):
    type: Literal["answer.started"] = "answer.started"
    answer_id: str = Field(min_length=1, max_length=128)
    draft_version: int = Field(default=1, ge=1)


class PublicAnswerCompletedEvent(PublicAgentEventBase):
    type: Literal["answer.completed"] = "answer.completed"
    answer_id: str = Field(min_length=1, max_length=128)
    answer_hash: str = Field(min_length=64, max_length=64)
    character_count: int = Field(ge=0)


class PublicCitationsUpdatedEvent(PublicAgentEventBase):
    type: Literal["citations.updated"] = "citations.updated"
    source_ids: list[str]


class PublicFinalEvent(PublicAgentEventBase):
    type: Literal["final"] = "final"
    response: RAGQueryResponse


class PublicAgentError(BaseModel):
    model_config = ConfigDict(alias_generator=_to_camel, populate_by_name=True, extra="forbid")

    status: PublicRunErrorStatus
    code: PublicRunErrorCode
    message: str = Field(min_length=1, max_length=240)
    retryable: bool = False


class PublicErrorEvent(PublicAgentEventBase):
    type: Literal["error"] = "error"
    error: PublicAgentError


PublicAgentEvent = Annotated[
    PublicRunStartedEvent
    | PublicActivityEvent
    | PublicStatusEvent
    | PublicThinkingEvent
    | PublicRetrievalStageEvent
    | PublicEvidenceUpdatedEvent
    | PublicVerificationEvent
    | PublicAnswerStartedEvent
    | PublicAnswerDeltaEvent
    | PublicCitationsUpdatedEvent
    | PublicAnswerCompletedEvent
    | PublicFinalEvent
    | PublicErrorEvent,
    Field(discriminator="type"),
]

_public_agent_event_adapter = TypeAdapter(PublicAgentEvent)


def public_agent_event_payload(event: PublicAgentEvent) -> dict[str, Any]:
    """Serialize the only supported public wire shape for SSE/NDJSON transport."""

    return _public_agent_event_adapter.dump_python(event, by_alias=True, mode="json")


def parse_public_agent_event_payload(value: dict[str, Any]) -> PublicAgentEvent:
    """Validate an event loaded from a durable replay store."""

    return _public_agent_event_adapter.validate_python(value)
