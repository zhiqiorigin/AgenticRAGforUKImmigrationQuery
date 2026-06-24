from dataclasses import dataclass, field
from typing import Any, Literal


AnswerPointKind = Literal["eligibility", "fees", "documents", "deadline", "exception", "next_step", "general"]
AnswerRequirementPriority = Literal["core", "supporting"]


@dataclass(frozen=True)
class AnswerPoint:
    id: str
    kind: AnswerPointKind
    text: str
    requires_user_fact: bool = False


@dataclass(frozen=True)
class AnswerRequirement:
    id: str
    requirement_text: str
    priority: AnswerRequirementPriority
    evidence_ids: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class AnswerContract:
    requirements: list[AnswerRequirement] = field(default_factory=list)


@dataclass(frozen=True)
class QueryPlan:
    category: str | None
    intent: str
    route: str | None = None
    route_id: str | None = None
    route_namespace: str | None = None
    facts: dict[str, Any] = field(default_factory=dict)
    missing_facts: list[str] = field(default_factory=list)
    requires_clarification: bool = False
    risk_level: str = "normal"
    avoid_topics: list[str] = field(default_factory=list)
    alternate_categories: list[str] = field(default_factory=list)
    required_facts: list[str] = field(default_factory=list)
    answer_points: list[AnswerPoint] = field(default_factory=list)
    route_confidence: Literal["high", "medium", "low"] = "low"
    decision_source: Literal["caller", "route_hint", "taxonomy", "model", "unresolved"] = "unresolved"


@dataclass(frozen=True)
class RetrievalPlan:
    primary_namespace: str | None
    route_id: str | None = None
    alternate_namespaces: list[str] = field(default_factory=list)
    semantic_queries: list[str] = field(default_factory=list)
    lexical_queries: list[str] = field(default_factory=list)
    section_targets: list[str] = field(default_factory=list)
    fallback_used: bool = False
    allow_global_fallback: bool = False
    fallback_reason: str | None = None
