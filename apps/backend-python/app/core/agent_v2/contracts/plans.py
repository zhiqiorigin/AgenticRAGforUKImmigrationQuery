from dataclasses import dataclass, field
from typing import Any, Literal


AnswerPointKind = Literal["eligibility", "fees", "documents", "deadline", "exception", "next_step", "general"]
AnswerRequirementPriority = Literal["core", "supporting"]
RetrievalTargetPurpose = Literal["primary_answer", "source_context", "comparison", "fee_reference"]
RetrievalProfileName = Literal[
    "semantic_overview",
    "exact_policy",
    "route_constrained",
    "fee_or_deadline",
    "comparison",
    "retry_precision",
]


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
class RetrievalTarget:
    """A concrete evidence need produced by user-intent understanding.

    ``namespace`` is the physical topic boundary. ``route_id`` is optional
    route identity used for ranking and evidence checks; a target can still be
    valid when the route is unknown.
    """

    query: str
    namespace: str | None
    route_id: str | None = None
    purpose: RetrievalTargetPurpose = "primary_answer"
    required: bool = True


@dataclass(frozen=True)
class RetrievalProfile:
    """Bounded retrieval strategy chosen during planning.

    The profile is a deterministic execution contract. It lets the planner
    choose how retrieval should behave without allowing model-generated free
    form ranking weights.
    """

    name: RetrievalProfileName
    vector_weight: float
    bm25_weight: float
    metadata_weight: float
    passage_weight: float
    constraint_weight: float
    vector_candidate_limit: int
    bm25_candidate_limit: int
    rerank_limit: int
    # Normalized reciprocal-rank-fusion contribution. Kept separate from the
    # content weights so rank agreement cannot dominate semantic relevance.
    rrf_weight: float = 0.08


@dataclass(frozen=True)
class QueryPlan:
    # Backward-compatible storage field. Semantically this is the GOV.UK
    # Visas and immigration topic slug, for example ``work-visas``.
    category: str | None
    intent: str
    # Backward-compatible route alias. Prefer ``route_id`` for new code.
    route: str | None = None
    route_id: str | None = None
    # Deprecated for route slugs: physical retrieval is topic-scoped.
    route_namespace: str | None = None
    facts: dict[str, Any] = field(default_factory=dict)
    missing_facts: list[str] = field(default_factory=list)
    requires_clarification: bool = False
    risk_level: str = "normal"
    avoid_topics: list[str] = field(default_factory=list)
    alternate_categories: list[str] = field(default_factory=list)
    required_facts: list[str] = field(default_factory=list)
    answer_points: list[AnswerPoint] = field(default_factory=list)
    mentioned_entities: list[str] = field(default_factory=list)
    retrieval_targets: list[RetrievalTarget] = field(default_factory=list)
    intent_summary: str | None = None
    route_confidence: Literal["high", "medium", "low"] = "low"
    decision_source: Literal[
        "caller",
        "route_hint",
        "route_hint_overrides_caller",
        "intent_frame",
        "taxonomy",
        "model",
        "unresolved",
    ] = "unresolved"

    @property
    def topic_slug(self) -> str | None:
        return self.category

    @property
    def canonical_route_id(self) -> str | None:
        return self.route_id


@dataclass(frozen=True)
class RetrievalPlan:
    # Backward-compatible storage field. Semantically this is the physical
    # retrieval topic namespace, normally one of the 12 GOV.UK topic slugs.
    primary_namespace: str | None
    route_id: str | None = None
    alternate_namespaces: list[str] = field(default_factory=list)
    semantic_queries: list[str] = field(default_factory=list)
    lexical_queries: list[str] = field(default_factory=list)
    targets: list[RetrievalTarget] = field(default_factory=list)
    section_targets: list[str] = field(default_factory=list)
    retrieval_profile: RetrievalProfile | None = None
    fallback_used: bool = False
    allow_global_fallback: bool = False
    fallback_reason: str | None = None

    @property
    def retrieval_topic_slug(self) -> str | None:
        return self.primary_namespace
