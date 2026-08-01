from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

from app.core.agent_v2.contracts import (
    AgentIORecord,
    CriticDecision,
    EvidenceGateDecision,
    EvidenceGap,
    DraftAnswer,
    EvidencePack,
    QueryPlan,
    RetrievalBundle,
    RetrievalReflectionDecisionV1,
    RetrievalPlan,
    RetrievalPass,
    ScopeRouteDecision,
)
from app.core.agent_v2.tools.schemas import ToolExecutionResult
from app.core.agent_v2.runtime.tracing import NodeTrace
from app.schemas.chat import RAGQueryResponse


class AgentV2GraphState(TypedDict, total=False):
    question: str
    scope_decision: ScopeRouteDecision
    category: str | None
    known_facts: dict[str, Any]
    prior_intent: str | None
    system_prompt: str | None
    asked_missing_facts: list[str]
    asked_missing_fact_keys: list[str]
    conversation_memory: dict[str, Any]
    messages: Annotated[list[AnyMessage], add_messages]
    agent_io: Annotated[list[AgentIORecord], operator.add]
    query_plan: QueryPlan
    retrieval_plan: RetrievalPlan
    tool_queue: list[dict[str, Any]]
    tool_results: Annotated[list[ToolExecutionResult], operator.add]
    retrieval_passes: Annotated[list[RetrievalPass], operator.add]
    active_pass_id: str
    bundle: RetrievalBundle
    evidence_pack: EvidencePack
    scoped_bundle: RetrievalBundle
    scoped_evidence_pack: EvidencePack
    scoped_evidence_gap: EvidenceGap
    retrieval_reflection_decision: RetrievalReflectionDecisionV1
    retrieval_reflection_feedback: str
    retrieval_phase: str
    previous_route: str
    route_history: list[str]
    draft: DraftAnswer
    decision: CriticDecision
    gate_decision: EvidenceGateDecision
    evidence_gap: EvidenceGap
    previous_draft: DraftAnswer
    retry_count: int
    revision_count: int
    retrieval_retry_count: int
    route_retry_count: int
    diagnostic_retry_count: int
    answer_revision_count: int
    semantic_reflection_run: bool
    node_traces: Annotated[list[NodeTrace], operator.add]
    response: RAGQueryResponse
