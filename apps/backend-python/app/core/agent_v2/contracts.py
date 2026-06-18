from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from app.core.retrieval.service import RetrievalResult
from app.schemas.citation import Citation


AnswerType = Literal["direct", "clarification", "no_evidence", "rule_answer"]
CriticVerdict = Literal["approve", "retry_retrieval", "revise_once", "clarify", "refuse_no_evidence"]


@dataclass(frozen=True)
class QueryPlan:
    category: str | None
    intent: str
    route_namespace: str | None = None
    facts: dict[str, Any] = field(default_factory=dict)
    missing_facts: list[str] = field(default_factory=list)
    requires_clarification: bool = False
    risk_level: str = "normal"
    avoid_topics: list[str] = field(default_factory=list)
    alternate_categories: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class RetrievalPlan:
    primary_namespace: str | None
    alternate_namespaces: list[str] = field(default_factory=list)
    semantic_queries: list[str] = field(default_factory=list)
    lexical_queries: list[str] = field(default_factory=list)
    section_targets: list[str] = field(default_factory=list)
    fallback_used: bool = False


@dataclass(frozen=True)
class ToolCallTrace:
    tool: str
    query: str | None = None
    namespace: str | None = None
    result_count: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class RuleEvidence:
    rule_id: str
    answer: str
    citation: Citation


@dataclass(frozen=True)
class RetrievalBundle:
    query_plan: QueryPlan
    retrieval_plan: RetrievalPlan
    candidates: list[RetrievalResult] = field(default_factory=list)
    citations: list[Citation] = field(default_factory=list)
    rule_evidence: RuleEvidence | None = None
    tool_calls: list[ToolCallTrace] = field(default_factory=list)


@dataclass(frozen=True)
class EvidencePack:
    accepted_citations: list[Citation] = field(default_factory=list)
    rejected_citations: list[Citation] = field(default_factory=list)
    matched_rule: RuleEvidence | None = None
    coverage_by_answer_point: dict[str, list[str]] = field(default_factory=dict)
    topic_match: bool = True
    evidence_sufficiency: str = "insufficient"
    missing_evidence: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class DraftAnswer:
    answer_type: AnswerType
    answer: str
    claim_to_citation_ids: dict[str, list[str]] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class CriticDecision:
    verdict: CriticVerdict
    checks: dict[str, bool] = field(default_factory=dict)
    unsupported_claims: list[str] = field(default_factory=list)
    revision_instruction: str | None = None
