from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.citation import Citation


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)
    system_prompt: str | None = None


class ChatResponse(BaseModel):
    answer: str
    model: str


class RAGQueryRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=5000)
    top_k: int = Field(default=10, ge=1, le=20)
    knowledge_base_id: str | None = None
    conversation_id: str | None = None
    user_id: str | None = None
    case_id: str | None = None
    category: str | None = None
    known_facts: dict[str, Any] = Field(default_factory=dict)
    prior_intent: str | None = None
    system_prompt: str | None = None
    run_id: str | None = Field(default=None, min_length=1, max_length=128)


class AgenticQueryRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    question: str = Field(..., min_length=1, max_length=5000)
    knowledge_base_id: str | None = None
    conversation_id: str | None = None
    user_id: str | None = None
    case_id: str | None = None
    run_id: str | None = Field(default=None, min_length=1, max_length=128)


class AgentState(BaseModel):
    mode: str = "rag"
    needs_clarification: bool = False
    intent: str | None = None
    selected_categories: list[str] = Field(default_factory=list)
    alternate_categories: list[str] = Field(default_factory=list)
    selected_topic_slug: str | None = None
    selected_topic_name: str | None = None
    selected_topics: list[str] = Field(default_factory=list)
    selected_namespace: str | None = None
    alternate_namespaces: list[str] = Field(default_factory=list)
    selected_tool: str | None = None
    matched_rule_id: str | None = None
    extracted_facts: dict[str, Any] = Field(default_factory=dict)
    missing_facts: list[str] = Field(default_factory=list)
    asked_missing_facts: list[str] = Field(default_factory=list)
    asked_missing_fact_keys: list[str] = Field(default_factory=list)
    next_question: str | None = None
    verification_status: str | None = None
    verification_checks: list[str] = Field(default_factory=list)
    unsupported_claims: list[str] = Field(default_factory=list)
    reflection_verdict: str | None = None
    reflection_checks: dict[str, bool] = Field(default_factory=dict)
    revision_instructions: str | None = None
    reflection_attempt_count: int = 0
    evidence_sufficiency: str | None = None
    next_action: str | None = None
    query_plan: dict[str, Any] = Field(default_factory=dict)
    retrieval_plan: dict[str, Any] = Field(default_factory=dict)
    tool_calls: list[dict[str, Any]] = Field(default_factory=list)
    retrieval_trace: list[dict[str, Any]] = Field(default_factory=list)
    evidence_pack_summary: dict[str, Any] = Field(default_factory=dict)
    critic_verdict: str | None = None
    evidence_gate_verdict: str | None = None
    retrieval_passes: list[dict[str, Any]] = Field(default_factory=list)
    termination_reason: str | None = None
    failure_stage: str | None = None
    retry_count: int = 0
    revision_count: int = 0
    run_trace: dict[str, Any] = Field(default_factory=dict)
    node_traces: list[dict[str, Any]] = Field(default_factory=list)
    agent_io_trace: list[dict[str, Any]] = Field(default_factory=list)
    token_usage: dict[str, int] = Field(default_factory=dict)


class RAGQueryResponse(BaseModel):
    question: str
    answer: str
    citations: list[Citation]
    retrieval_count: int
    agent_state: AgentState
    conversation_id: str | None = None
