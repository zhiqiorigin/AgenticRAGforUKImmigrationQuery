from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field


class AgentRoute(str, Enum):
    BASIC_QA = "basic_qa"
    WORKFLOW = "workflow"
    CLARIFY = "clarify"
    REFUSE = "refuse"


class AgentPhase(str, Enum):
    ROUTING = "routing"
    PLANNING = "planning"
    SEARCHING = "searching"
    OBSERVING = "observing"
    EVALUATING = "evaluating"
    DRAFTING = "drafting"
    VERIFYING = "verifying"
    STREAMING = "streaming"
    COMPLETED = "completed"


class RunBudget(BaseModel):
    max_iterations: int = Field(default=3, ge=1, le=8)
    max_tool_calls: int = Field(default=4, ge=1, le=12)
    max_tool_retries: int = Field(default=1, ge=0, le=3)
    deadline_seconds: float = Field(default=90, gt=0, le=300)


class AgentImageAttachment(BaseModel):
    id: str
    name: str
    media_type: Literal["image/jpeg", "image/png", "image/webp"]
    data_url: str
    size: int
    width: int | None = None
    height: int | None = None


class AgentRunRequest(BaseModel):
    question: str = Field(min_length=1, max_length=5000)
    knowledge_base_id: str | None = None
    conversation_id: str | None = None
    user_id: str | None = None
    case_id: str | None = None
    category: str | None = None
    known_facts: dict[str, Any] = Field(default_factory=dict)
    prior_intent: str | None = None
    additional_instructions: str | None = None
    application_context: dict[str, Any] | None = None
    image_attachments: list[AgentImageAttachment] = Field(default_factory=list, max_length=4)
    run_id: str = Field(default_factory=lambda: str(uuid4()))
    budget: RunBudget = Field(default_factory=RunBudget)


class RouteDecision(BaseModel):
    route: AgentRoute
    handler_id: str
    reason_code: str
    workflow_id: str | None = None


class WorkflowOutcome(BaseModel):
    """The only business-level handoff returned by a workflow node."""

    workflow: Literal["policy", "application", "general_qa", "clarify"]
    status: Literal["completed", "needs_user_input", "needs_human_review", "blocked"]
    answer_draft: str
    fallback_reason: str | None = None
    proposal_allowed: bool = False


class AnswerPoint(BaseModel):
    id: str
    requirement: str


class QuestionFrame(BaseModel):
    question: str
    category: str | None = None
    answer_points: list[AnswerPoint]

    @classmethod
    def from_request(cls, request: AgentRunRequest) -> "QuestionFrame":
        return cls(
            question=request.question,
            category=request.category,
            answer_points=[
                AnswerPoint(id="primary", requirement=request.question)
            ],
        )


class ToolAction(BaseModel):
    call_id: str
    name: str
    arguments: dict[str, Any]


class ToolActionTurn(BaseModel):
    kind: Literal["tool_action"] = "tool_action"
    actions: list[ToolAction]


class AnswerTurn(BaseModel):
    kind: Literal["answer"] = "answer"
    content: str


class EvidenceItem(BaseModel):
    source_id: str
    document_id: str
    title: str
    url: str
    category: str | None = None
    topic_name: str | None = None
    topic_slug: str | None = None
    category_path: list[str] = Field(default_factory=list)
    section_path: list[str] = Field(default_factory=list)
    section_title: str | None = None
    content: str
    score: float


class EvidenceLedger(BaseModel):
    accepted: list[EvidenceItem] = Field(default_factory=list)
    rejected_source_ids: list[str] = Field(default_factory=list)
    gaps: list[str] = Field(default_factory=list)
    search_queries: list[str] = Field(default_factory=list)

    def merge(self, items: list[EvidenceItem], *, query: str) -> None:
        by_id = {item.source_id: item for item in self.accepted}
        for item in items:
            current = by_id.get(item.source_id)
            if current is None or item.score > current.score:
                by_id[item.source_id] = item
        self.accepted = list(by_id.values())
        if query not in self.search_queries:
            self.search_queries.append(query)


class WorkingStateV1(BaseModel):
    schema_version: Literal["working-state.v1"] = "working-state.v1"
    goal: str
    iteration: int = 0
    evidence_gaps: list[str] = Field(default_factory=list)
    action_summaries: list[str] = Field(default_factory=list)
    observation_summaries: list[str] = Field(default_factory=list)
    next_action: str | None = None
    query_fingerprints: list[str] = Field(default_factory=list)
    question_frame: QuestionFrame | None = None


class GenerationCursorV1(BaseModel):
    schema_version: Literal["generation-cursor.v1"] = "generation-cursor.v1"
    phase: AgentPhase = AgentPhase.ROUTING
    draft_version: int = 0
    revision_count: int = 0
    evidence_gate_status: Literal["not_run", "rejected", "accepted"] = "not_run"
    public_event_sequence: int = 0
    published_char_offset: int = 0


class AgentRunResult(BaseModel):
    answer: str
    evidence: list[EvidenceItem]
    route: RouteDecision
    working_state: WorkingStateV1
    cursor: GenerationCursorV1
    termination_reason: str
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    retrieval_traces: list[dict[str, Any]] = Field(default_factory=list)
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    application_proposal_draft: dict[str, Any] | None = None
    selected_application_case_ref: str | None = None
    application_task_mode: str | None = None
    application_case_selection: dict[str, Any] | None = None
    workflow_outcome: WorkflowOutcome | None = None
