import asyncio

from langchain_core.messages import AIMessage

from app.core.agent_v2.contracts import (
    AnswerPoint,
    DraftAnswer,
    EvidencePack,
    QueryPlan,
    RetrievalBundle,
    RetrievalPlan,
)
from app.core.agent_v2.graph.nodes.critic import CriticNode
from app.core.agent_v2.policies.answer_points import build_answer_points
from app.core.agent_v2.policies.dynamic_route_planning import DynamicRoutePlanner
from app.core.agent_v2.policies.evidence_policy import EvidencePolicy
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

    assert decision.verdict == "approve"
    assert decision.checks["answer_points_complete"] is False
    assert "uncovered answer point: deadline_2" in decision.unsupported_claims
