import asyncio

from langchain_core.messages import AIMessage

from app.core.agent_v2.contracts import (
    AnswerPoint,
    DraftAnswer,
    EvidencePack,
    EvidenceGap,
    CriticDecision,
    QueryPlan,
    RetrievalBundle,
    RetrievalPlan,
)
from app.core.agent_v2.graph.nodes.critic import CriticNode
from app.core.agent_v2.graph.nodes.evidence_review import EvidenceReviewNode
from app.core.agent_v2.graph.nodes.query_understanding import QueryUnderstandingNode
from app.core.agent_v2.policies.answer_points import build_answer_points
from app.core.agent_v2.policies.dynamic_route_planning import DynamicRoutePlanner
from app.core.agent_v2.policies.evidence_policy import EvidencePolicy
from app.core.agent_v2.policies.tool_policy import build_tool_queue
from app.core.retrieval.namespaces import RetrievalNamespaceRegistry
from app.schemas.citation import Citation


def citation(source_id: str, title: str, snippet: str) -> Citation:
    return Citation(
        source_id=source_id,
        title=title,
        url=f"https://www.gov.uk/{source_id}",
        category="work-visas",
        topic_name="Work in the UK",
        topic_slug="work-visas",
        category_path=["Work in the UK"],
        section_path=[title],
        section_title=title,
        snippet=snippet,
        score=0.9,
    )


def test_answer_point_builder_splits_multi_intent_question():
    points = build_answer_points(
        question="How much does it cost and what documents do I need?",
        intent="fees",
        missing_facts=["Which route are you applying under?"],
    )

    assert [point.kind for point in points] == ["fees", "documents"]
    assert all(point.requires_user_fact for point in points)


class RoutePlanningLLM:
    def __init__(self):
        self.prompt = ""

    async def ainvoke(self, messages, *, tools=None, tool_choice=None):
        self.prompt = str(messages[-1].content)
        return AIMessage(
            content="",
            tool_calls=[
                {
                    "name": tool_choice,
                    "args": {
                        "category": "work-visas",
                        "namespace": "invented-route",
                        "confidence": "medium",
                        "requires_clarification": False,
                    },
                    "id": "route-call",
                    "type": "tool_call",
                }
            ],
        )


def test_dynamic_route_planner_uses_bounded_namespace_tool_call():
    llm = RoutePlanningLLM()
    planner = DynamicRoutePlanner(
        llm_service=llm,
        namespace_registry=RetrievalNamespaceRegistry(),
    )

    decision = asyncio.run(planner.plan(question="Which work route applies to me?"))

    assert decision.category == "work-visas"
    assert decision.namespace is None
    assert "work-visas" in llm.prompt
    assert "global-talent" not in llm.prompt
    assert "invented-route" not in llm.prompt


def test_query_plan_keeps_canonical_route_separate_from_physical_namespace():
    planner = QueryUnderstandingNode(llm_service=RoutePlanningLLM())

    query_plan, retrieval_plan, queue = planner.plan(
        question="Do I need an employer sponsor for a Global Talent visa?",
    )

    assert query_plan.route_id == "global-talent"
    assert retrieval_plan.route_id == "global-talent"
    assert retrieval_plan.primary_namespace == "work-visas"
    assert queue[0]["args"]["route_id"] == "global-talent"


def test_evidence_review_distinguishes_namespace_and_candidate_failures():
    node = EvidenceReviewNode()
    pack = EvidencePack(evidence_sufficiency="insufficient")
    query_plan = QueryPlan(category="work-visas", intent="eligibility")

    missing_namespace = RetrievalBundle(
        query_plan=query_plan,
        retrieval_plan=RetrievalPlan(primary_namespace=None),
    )
    no_candidates = RetrievalBundle(
        query_plan=query_plan,
        retrieval_plan=RetrievalPlan(primary_namespace="work-visas"),
    )

    assert node._failure_reason(state={"bundle": missing_namespace}, pack=pack) == "namespace_mismatch"
    assert node._failure_reason(state={"bundle": no_candidates}, pack=pack) == "no_candidate"


def test_evidence_policy_builds_per_answer_point_coverage_and_rejects_adjacent_route():
    plan = QueryPlan(
        category="work-visas",
        intent="documents",
        answer_points=[
            AnswerPoint(
                id="documents_1",
                kind="documents",
                text="Documents needed for a Skilled Worker visa",
            )
        ],
    )
    skilled = citation(
        "skilled",
        "Skilled Worker visa: documents",
        "Provide your certificate of sponsorship reference number and valid passport.",
    )
    seasonal = citation(
        "seasonal",
        "Seasonal Worker visa",
        "Temporary Work applicants can do horticulture work.",
    )

    coverage, uncovered, statuses = EvidencePolicy().build_coverage(
        query_plan=plan,
        question="What documents do I need for a Skilled Worker visa?",
        citations=[skilled, seasonal],
    )

    assert coverage == {"documents_1": ["skilled"]}
    assert uncovered == []
    assert statuses == {"skilled": "supported", "seasonal": "adjacent"}


def test_critic_allows_grounded_partial_answer_and_records_missing_point():
    accepted = citation("skilled", "Skilled Worker visa", "A valid passport is required.")
    query_plan = QueryPlan(
        category="work-visas",
        intent="documents",
        answer_points=[
            AnswerPoint(id="documents_1", kind="documents", text="Required documents"),
            AnswerPoint(id="deadline_2", kind="deadline", text="Application deadline"),
        ],
    )
    bundle = RetrievalBundle(
        query_plan=query_plan,
        retrieval_plan=RetrievalPlan(primary_namespace="work-visas"),
    )
    evidence_pack = EvidencePack(
        accepted_citations=[accepted],
        coverage_by_answer_point={"documents_1": ["skilled"]},
        uncovered_answer_points=["deadline_2"],
        evidence_sufficiency="partial",
    )
    draft = DraftAnswer(
        answer_type="direct",
        answer="The accepted evidence supports providing a valid passport; it does not establish a deadline.",
        claim_to_citation_ids={"documents_1": ["skilled"]},
    )

    decision = CriticNode().run(
        bundle=bundle,
        evidence_pack=evidence_pack,
        draft=draft,
        retry_count=0,
        revision_count=0,
    )

    assert decision.verdict == "partial"
    assert decision.checks["answer_points_complete"] is False
    assert decision.missing_answer_points == ["deadline_2"]


def test_retry_tool_policy_is_section_scoped_to_existing_route():
    plan = QueryPlan(category="student-visas", intent="documents")
    retrieval = RetrievalPlan(
        primary_namespace="student-visas",
        semantic_queries=["Student visa documents"],
        allow_global_fallback=False,
    )
    gap = EvidenceGap(
        answer_point_id="documents_1",
        requirement_text="Required Student visa documents",
        missing_section="documents",
        retry_query="Student visa required documents",
        allowed_route="student-visas",
        reason="direct evidence missing",
        allowed_route_id="student-visa",
        failure_reason="requirement_not_supported",
    )

    queue = build_tool_queue(
        query_plan=plan,
        retrieval_plan=retrieval,
        retry=True,
        evidence_gap=gap,
    )

    assert queue == [
        {
            "name": "section_lookup",
            "args": {
                "query": "Student visa required documents",
                "namespace": "student-visas",
                "route_id": "student-visa",
                "section": "documents",
            },
        }
    ]


def test_semantic_reflection_has_one_revision_budget():
    critic = CriticNode()
    approved = CriticDecision(verdict="approve", checks={"citation_supported": True})

    first = critic._merge_semantic(
        decision=approved,
        missing=["documents_1"],
        overgeneralized=[],
        revision_count=0,
    )
    final = critic._merge_semantic(
        decision=approved,
        missing=["documents_1"],
        overgeneralized=[],
        revision_count=1,
    )

    assert first.verdict == "revise"
    assert final.verdict == "partial"
    assert first.missing_answer_points == ["documents_1"]


def test_semantic_reflection_drops_untraceable_model_findings():
    critic = CriticNode()

    findings = critic._validated_semantic_findings(
        args={
            "missing_answer_points": ["documents_1", "invented_requirement"],
            "overgeneralized_claims": [
                "You can always appeal",
                "A paraphrase that does not occur in the answer",
            ],
        },
        requirement_ids={"documents_1"},
        draft="You can always appeal if your decision letter confirms that right.",
    )

    assert findings == {
        "missing_answer_points": ["documents_1"],
        "overgeneralized_claims": ["You can always appeal"],
    }
