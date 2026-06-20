from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict

from langchain_core.messages import AnyMessage
from langgraph.graph.message import add_messages

from app.core.agent_v2.contracts import (
    CriticDecision,
    DraftAnswer,
    EvidencePack,
    QueryPlan,
    RetrievalBundle,
    RetrievalPlan,
)
from app.core.agent_v2.tools.schemas import ToolExecutionResult
from app.core.agent_v2.runtime.tracing import NodeTrace
from app.schemas.chat import RAGQueryResponse


class AgentV2GraphState(TypedDict, total=False):
    question: str
    category: str | None
    known_facts: dict[str, Any]
    prior_intent: str | None
    system_prompt: str | None
    asked_missing_facts: list[str]
    asked_missing_fact_keys: list[str]
    messages: Annotated[list[AnyMessage], add_messages]
    query_plan: QueryPlan
    retrieval_plan: RetrievalPlan
    tool_queue: list[dict[str, Any]]
    tool_results: Annotated[list[ToolExecutionResult], operator.add]
    bundle: RetrievalBundle
    evidence_pack: EvidencePack
    draft: DraftAnswer
    decision: CriticDecision
    retry_count: int
    revision_count: int
    node_traces: Annotated[list[NodeTrace], operator.add]
    response: RAGQueryResponse
