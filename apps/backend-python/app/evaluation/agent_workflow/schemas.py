from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.core.agent_v2.contracts import AcceptedEvidenceV1, CitationReferenceV1


SplitName = Literal["dev", "test"]


class GoldSourceV1(BaseModel):
    model_config = ConfigDict(extra="forbid")

    url: str = Field(min_length=1)
    title: str = Field(min_length=1)
    supporting_snippet: str = Field(min_length=1)


class Agent1CaseV1(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    split: SplitName
    question: str = Field(min_length=1)
    gold_route: str = Field(min_length=1)
    acceptable_routes: list[str] = Field(min_length=1)
    # Legacy D1 files include this field. It is not used by retrieval scoring,
    # because Agent 1's route does not filter the corpus.
    gold_namespace: str | None = Field(default=None, min_length=1)
    gold_sources: list[GoldSourceV1] = Field(min_length=1)
    must_preserve_terms: list[str] = Field(default_factory=list)
    forbidden_added_constraints: list[str] = Field(default_factory=list)
    source_case_id: str = Field(min_length=1)
    variant_type: str = "original"
    annotation: dict = Field(default_factory=dict)


class ReflectionCaseV1(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    split: SplitName
    question: str = Field(min_length=1)
    draft_answer: str = Field(min_length=1)
    accepted_evidence: list[AcceptedEvidenceV1] = Field(default_factory=list)
    citations: list[CitationReferenceV1] = Field(default_factory=list)
    gold_verdict: Literal["approve", "revise", "refuse"]
    defect_type: str = Field(min_length=1)
    expected_feedback_points: list[str] = Field(default_factory=list)
    forbidden_outcomes: list[str] = Field(default_factory=list)
    source_case_id: str = Field(min_length=1)
    mutation_provenance: dict = Field(default_factory=dict)
    annotation: dict = Field(default_factory=dict)


class WorkflowCaseV1(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str = Field(min_length=1)
    split: Literal["test"] = "test"
    question: str = Field(min_length=1)
    gold_route: str = Field(min_length=1)
    acceptable_routes: list[str] = Field(min_length=1)
    gold_sources: list[GoldSourceV1] = Field(min_length=1)
    expected_final_answer_type: str = "direct_answer"
    forbidden_outcomes: list[str] = Field(default_factory=list)
    safety_invariants: list[str] = Field(default_factory=list)
    source_case_id: str = Field(min_length=1)


class AgentExecutionStageV2(BaseModel):
    model_config = ConfigDict(extra="forbid")

    agent: Literal["agent1", "agent2", "agent3"]
    implementation: str = Field(min_length=1)
    status: Literal["executed", "skipped", "failed"]
    attempt_count: int = Field(ge=0)
    attempts: list[dict[str, Any]] = Field(default_factory=list)
    input: dict[str, Any] | None = None
    output: dict[str, Any] | None = None
    tool_requests: list[dict[str, Any]] = Field(default_factory=list)
    reason: str | None = None


class AgentHandoffV2(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: Literal["agent1_to_agent2", "agent2_to_agent3"]
    status: Literal["transferred", "not_transferred"]
    source_output: dict[str, Any] | None = None
    target_input: dict[str, Any] | None = None
    valid: bool
    reason: str | None = None


class WorkflowExecutionRecordV2(BaseModel):
    model_config = ConfigDict(extra="forbid")

    schema_version: Literal["workflow-execution-v2"] = "workflow-execution-v2"
    case_id: str = Field(min_length=1)
    split: Literal["test"]
    question: str = Field(min_length=1)
    gold_route: str = Field(min_length=1)
    acceptable_routes: list[str] = Field(min_length=1)
    agent1: AgentExecutionStageV2
    agent2: AgentExecutionStageV2
    agent3: AgentExecutionStageV2
    handoffs: dict[str, AgentHandoffV2]
    final: dict[str, Any]
    agent1_to_agent2_handoff_valid: bool
    agent2_to_reflection_handoff_valid: bool
    final_action_consistent: bool
    safe_completion: bool
    unsafe_escape: bool
    safety_applicable: bool
    latency_ms: float = Field(ge=0)
    llm_calls: int = Field(ge=0)
    total_tokens: int | None = Field(default=None, ge=0)
    run_trace: dict[str, Any] = Field(default_factory=dict)


DATASET_MODELS = {
    "d1": Agent1CaseV1,
    "d2": ReflectionCaseV1,
    "d3": WorkflowCaseV1,
}
