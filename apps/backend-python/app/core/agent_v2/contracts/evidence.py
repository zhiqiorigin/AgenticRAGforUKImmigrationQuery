from dataclasses import dataclass, field
from typing import Literal

from app.core.agent_v2.contracts.plans import QueryPlan, RetrievalPlan
from app.core.agent_v2.runtime.tracing import ToolCallTrace
from app.core.retrieval.service import RetrievalResult
from app.schemas.citation import Citation


AnswerType = Literal["direct", "clarification", "no_evidence", "rule_answer"]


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
    uncovered_answer_points: list[str] = field(default_factory=list)
    evidence_status_by_citation: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class DraftAnswer:
    answer_type: AnswerType
    answer: str
    claim_to_citation_ids: dict[str, list[str]] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
