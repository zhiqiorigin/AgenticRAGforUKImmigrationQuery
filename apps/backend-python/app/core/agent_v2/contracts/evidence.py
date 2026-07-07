from dataclasses import dataclass, field
from typing import Literal

from app.core.agent_v2.contracts.plans import QueryPlan, RetrievalPlan
from app.core.agent_v2.runtime.tracing import ToolCallTrace
from app.core.retrieval.service import RetrievalResult
from app.schemas.citation import Citation


AnswerType = Literal["direct", "clarification", "no_evidence", "refusal", "rule_answer"]
RetrievalFailureReason = Literal[
    "namespace_mismatch",
    "no_candidate",
    "route_mismatch",
    "requirement_not_supported",
]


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
    active_pass_id: str = "initial"


@dataclass(frozen=True)
class RetrievalPass:
    pass_id: str
    query: str
    route: str | None
    section_targets: list[str] = field(default_factory=list)
    candidates: list[RetrievalResult] = field(default_factory=list)
    citations: list[Citation] = field(default_factory=list)
    tool_calls: list[ToolCallTrace] = field(default_factory=list)
    started_reason: str = "initial"
    failure_reason: RetrievalFailureReason | None = None


@dataclass(frozen=True)
class EvidenceGap:
    answer_point_id: str | None
    requirement_text: str
    missing_section: str | None
    retry_query: str
    allowed_route: str | None
    reason: str
    allowed_route_id: str | None = None
    failure_reason: RetrievalFailureReason = "requirement_not_supported"


@dataclass(frozen=True)
class EvidencePack:
    accepted_citations: list[Citation] = field(default_factory=list)
    rejected_citations: list[Citation] = field(default_factory=list)
    selected_citation_ids: list[str] = field(default_factory=list)
    guarded_candidate_ids: list[str] = field(default_factory=list)
    evidence_guard_ran: bool = False
    matched_rule: RuleEvidence | None = None
    coverage_by_answer_point: dict[str, list[str]] = field(default_factory=dict)
    topic_match: bool = True
    evidence_sufficiency: str = "insufficient"
    missing_evidence: list[str] = field(default_factory=list)
    uncovered_answer_points: list[str] = field(default_factory=list)
    evidence_status_by_citation: dict[str, str] = field(default_factory=dict)
    guard_hint: str | None = None
    active_pass_id: str = "initial"
    failure_reason: RetrievalFailureReason | None = None


@dataclass(frozen=True)
class DraftAnswer:
    answer_type: AnswerType
    answer: str
    claim_to_citation_ids: dict[str, list[str]] = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
