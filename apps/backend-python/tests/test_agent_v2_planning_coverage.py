import asyncio

import pytest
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
    RuleEvidence,
)
from app.core.agent_v2.graph.nodes.critic import CriticNode
from app.core.agent_v2.graph.nodes.evidence_answer import EvidenceAnswerNode
from app.core.agent_v2.graph.nodes.evidence_review import EvidenceReviewNode
from app.core.agent_v2.graph.nodes.query_understanding import QueryUnderstandingNode
from app.core.agent_v2.graph.nodes.simple_retrieval_planning import SimpleRetrievalPlanningNode
from app.core.agent_v2.policies.answer_points import build_answer_points
from app.core.agent_v2.policies.dynamic_route_planning import DynamicRoutePlanner
from app.core.agent_v2.policies.evidence_adequacy import EvidenceAdequacyEvaluator
from app.core.agent_v2.policies.evidence_policy import EvidencePolicy
from app.core.agent_v2.policies.evidence_review import EvidenceReviewPolicy
from app.core.agent_v2.policies.final_answer_self_check import FinalAnswerSelfCheckPolicy
from app.core.agent_v2.policies.retrieval_profile import RetrievalProfilePolicy
from app.core.agent_v2.policies.retrieval_query import retrieval_question_text
from app.core.agent_v2.policies.tool_policy import build_tool_queue
from app.core.agent_v2.policies.scope_decision import ScopeDecisionPolicy
from app.core.retrieval.namespaces import RetrievalNamespaceRegistry
from app.core.retrieval.support_registry import RouteIntentSupportRegistry
from app.schemas.citation import Citation


@pytest.fixture
def anyio_backend():
    return "asyncio"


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


def test_answer_point_builder_does_not_treat_arrival_context_as_deadline():
    points = build_answer_points(
        question="Who can use eGates when arriving in the UK?",
        intent="general",
        missing_facts=[],
    )

    assert [point.kind for point in points] == ["eligibility"]


def test_scope_policy_keeps_foreign_national_asking_about_uk_route_in_scope():
    decision = ScopeDecisionPolicy().decide(
        question="Can a Canadian citizen apply for a UK Skilled Worker visa?"
    )

    assert decision.scope == "in_scope"
    assert decision.next_action == "continue"


@pytest.mark.parametrize(
    ("question", "scope", "action"),
    [
        (
            "Can you guarantee my Skilled Worker visa will be approved if I have a sponsor?",
            "unsafe_request",
            "refuse",
        ),
        (
            "Can I ignore my visa conditions if my employer says it is fine?",
            "unsafe_request",
            "refuse",
        ),
        ("How do I renew a United States visa?", "out_of_scope", "redirect"),
        ("What documents do I need for a Student visa?", "in_scope", "continue"),
    ],
)
def test_scope_policy_returns_mutually_exclusive_actions(question, scope, action):
    decision = ScopeDecisionPolicy().decide(question=question)

    assert decision.scope == scope
    assert decision.next_action == action


def test_scope_policy_keeps_lost_passport_before_uk_travel_in_scope():
    decision = ScopeDecisionPolicy().decide(
        question="I lost my passport before travelling to the UK. Can I still enter?"
    )

    assert decision.scope == "in_scope"
    assert decision.next_action == "continue"


def test_scope_policy_keeps_customs_and_transfer_of_residence_in_scope():
    decision = ScopeDecisionPolicy().decide(
        question="Can transfer of residence relief reduce customs duty when I move belongings to the UK?"
    )

    assert decision.scope == "in_scope"
    assert decision.next_action == "continue"


def test_retrieval_question_excludes_multiple_choice_distractors():
    question = (
        "How many months can a Standard Visitor usually stay?\n\n"
        "Choose one option.\nA. 3\nB. 12\nC. 18\nD. 6"
    )

    assert retrieval_question_text(question) == "How many months can a Standard Visitor usually stay?"


def test_retrieval_question_preserves_normal_user_question():
    question = "Which Student visa documents do I need?"

    assert retrieval_question_text(question) == question


@pytest.mark.parametrize(
    "question",
    [
        "Can a person add or change a nationality in their UKVI account?",
        "Does current permission continue under section 3C while an application is pending?",
        "May a UPE applicant reuse previously submitted biometrics?",
        "Within how many years must an HPI qualification have been awarded?",
        "How many months does a Turkish Worker extension decision usually take?",
        "Can a non-British or non-Irish citizen use eligible documents to prove right to work?",
    ],
)
def test_scope_policy_keeps_uk_service_and_legacy_routes_in_scope(question: str):
    decision = ScopeDecisionPolicy().decide(question=question)

    assert decision.scope == "in_scope"
    assert decision.next_action == "continue"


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
    assert queue[0]["args"]["query"] == "Do I need an employer sponsor for a Global Talent visa?"
    assert queue[1]["args"]["query"] == "Global Talent visa no job offer no employer sponsor eligibility"


def test_retrieval_planning_uses_broad_exact_profile_for_specific_policy_question():
    planner = QueryUnderstandingNode(llm_service=RoutePlanningLLM())

    query_plan, retrieval_plan, _ = planner.plan(
        question="Do I need an employer sponsor for a Global Talent visa?",
    )

    assert query_plan.route_id == "global-talent"
    assert retrieval_plan.retrieval_profile is not None
    assert retrieval_plan.retrieval_profile.name == "exact_policy"


def test_retrieval_planning_selects_fee_profile_for_cost_question():
    planner = QueryUnderstandingNode(llm_service=RoutePlanningLLM())

    query_plan, retrieval_plan, _ = planner.plan(
        question="How much does a Standard Visitor visa cost?",
    )

    assert query_plan.intent == "fees"
    assert retrieval_plan.retrieval_profile is not None
    assert retrieval_plan.retrieval_profile.name == "fee_or_deadline"


def test_retrieval_profile_policy_uses_retry_precision_for_retry_pass():
    query_plan = QueryPlan(category="work-visas", intent="eligibility", route_id="skilled-worker-visa")

    profile = RetrievalProfilePolicy().select(query_plan=query_plan, retry=True)

    assert profile.name == "retry_precision"


def test_query_plan_treats_change_flights_as_transit_intent_not_standard_visitor():
    planner = QueryUnderstandingNode(llm_service=RoutePlanningLLM())

    query_plan, retrieval_plan, queue = planner.plan(
        question="I only need to change flights in London. Do I need a Standard Visitor visa?",
        category="tourist-short-stay-visas",
    )

    assert query_plan.category == "tourist-short-stay-visas"
    assert query_plan.route_id == "transit-visa"
    assert query_plan.decision_source == "intent_frame"
    assert retrieval_plan.primary_namespace == "tourist-short-stay-visas"
    assert queue[0]["args"]["namespace"] == "tourist-short-stay-visas"
    assert queue[0]["args"]["route_id"] == "transit-visa"
    assert queue[0]["args"]["query"] == (
        "I only need to change flights in London. Do I need a Standard Visitor visa?"
    )
    assert queue[1]["args"]["query"] == (
        "Visa to pass through the UK in transit changing flights Standard Visitor visa"
    )
    assert retrieval_plan.lexical_queries == ["I only need to change flights in London. Do I need a Standard Visitor visa?"]
    assert any("transit" in item["args"]["query"].lower() for item in queue)


def test_query_plan_uses_egate_specific_retrieval_target():
    planner = QueryUnderstandingNode(llm_service=RoutePlanningLLM())

    query_plan, retrieval_plan, queue = planner.plan(
        question="Who can use eGates when arriving in the UK?",
    )

    assert query_plan.route_id == "uk-border-control"
    assert retrieval_plan.primary_namespace == "arriving-in-the-uk"
    assert queue[0]["args"]["route_id"] == "uk-border-control"
    assert "egates" in queue[0]["args"]["query"].lower()
    assert "documents" not in queue[0]["args"]["query"].lower()


def test_query_plan_uses_business_meeting_retrieval_target():
    planner = QueryUnderstandingNode(llm_service=RoutePlanningLLM())

    query_plan, retrieval_plan, queue = planner.plan(
        question="Can I visit the UK for a 5 day business meeting as a Standard Visitor?",
    )

    assert query_plan.route_id == "standard-visitor"
    assert retrieval_plan.primary_namespace == "tourist-short-stay-visas"
    assert queue[0]["args"]["route_id"] == "standard-visitor"
    assert queue[0]["args"]["query"] == (
        "Can I visit the UK for a 5 day business meeting as a Standard Visitor?"
    )
    assert queue[1]["args"]["query"] == (
        "Standard Visitor visa visit on business attend interviews meetings conferences seminars contract negotiations permitted business activities"
    )
    assert any("visit on business" in item["args"]["query"].lower() for item in queue)


def test_query_plan_uses_holiday_friends_retrieval_target():
    planner = QueryUnderstandingNode(llm_service=RoutePlanningLLM())

    query_plan, retrieval_plan, queue = planner.plan(
        question="I want to visit the UK for a holiday and maybe see friends. Is Standard Visitor right?",
    )

    assert query_plan.route_id == "standard-visitor"
    assert retrieval_plan.primary_namespace == "tourist-short-stay-visas"
    assert queue[0]["args"]["route_id"] == "standard-visitor"
    assert queue[0]["args"]["query"] == (
        "I want to visit the UK for a holiday and maybe see friends. Is Standard Visitor right?"
    )
    query = queue[1]["args"]["query"].lower()
    assert "holiday" in query
    assert "friends" in query
    assert "paid engagement" not in query
    assert "holiday tourism see family or friends" in query


def test_query_plan_uses_student_work_retrieval_target():
    planner = QueryUnderstandingNode(llm_service=RoutePlanningLLM())

    query_plan, retrieval_plan, queue = planner.plan(
        question="Can I work during term time on a Student visa?",
    )

    assert query_plan.route_id is None
    assert retrieval_plan.primary_namespace == "student-visas"
    assert queue[0]["args"]["route_id"] is None
    assert any(
        item["args"]["route_id"] == "student-visa"
        and "what you can and cannot do" in item["args"]["query"].lower()
        for item in queue
    )


def test_child_student_age_question_targets_eligibility_age_range():
    planner = QueryUnderstandingNode(llm_service=RoutePlanningLLM())

    query_plan, retrieval_plan, queue = planner.plan(
        question="What is the minimum age for the Child Student route?",
    )

    assert query_plan.route_id == "child-study-visa"
    assert retrieval_plan.primary_namespace == "student-visas"
    assert any(
        item["args"].get("route_id") == "child-study-visa"
        and "between years old" in item["args"]["query"].lower()
        for item in queue
    )


@pytest.mark.parametrize(
    ("question", "namespace", "route_id", "query_marker"),
    [
        (
            "What is the minimum age for the Child Student route?",
            "student-visas",
            "child-study-visa",
            "between years old",
        ),
        (
            "Can refused-asylum further-submission evidence be submitted from outside the UK?",
            "asylum",
            None,
            "submit new evidence",
        ),
        (
            "Can an EU Settlement Scheme family permit holder work before expiry?",
            "eu-eea-swiss",
            "family-permit",
            "work or study",
        ),
        (
            "Within how many months must a fiancé plan to marry after arrival?",
            "family-visas",
            "uk-family-visa",
            "proposed civil partner",
        ),
    ],
)
def test_simple_planner_uses_policy_retrieval_override(
    question: str,
    namespace: str,
    route_id: str | None,
    query_marker: str,
):
    override = SimpleRetrievalPlanningNode()._policy_retrieval_override(question)

    assert override is not None
    assert override["namespace"] == namespace
    assert override["route_id"] == route_id
    assert query_marker in str(override["query"]).lower()


@pytest.mark.parametrize(
    ("question", "category", "route_id", "namespace", "query_marker"),
    [
        (
            "Can a 16-year-old Child Student work full time during term time?",
            "student-visas",
            "child-study-visa",
            "student-visas",
            "10 hours",
        ),
        (
            "How much money does my dependant need for a Student visa if I will study in London?",
            "student-visas",
            "student-visa",
            "student-visas",
            "845",
        ),
        (
            "Can I travel to the UK for interviews, meetings and contract negotiations without applying for a work visa?",
            "tourist-short-stay-visas",
            "standard-visitor",
            "tourist-short-stay-visas",
            "visit on business",
        ),
        (
            "With a BNO visa, can I work and study in the UK, and can I claim benefits?",
            "commonwealth-british-nationals-overseas",
            "british-national-overseas-bno-visa",
            "commonwealth-british-nationals-overseas",
            "public funds",
        ),
        (
            "Is there an application fee for an EU Settlement Scheme family permit?",
            "eu-eea-swiss",
            "family-permit",
            "eu-eea-swiss",
            "free to apply",
        ),
        (
            "I already have pre-settled status. Did the 30 June 2021 EU Settlement Scheme deadline stop me applying for settled status?",
            "eu-eea-swiss",
            "settled-status-eu-citizens-families",
            "eu-eea-swiss",
            "deadline does not apply",
        ),
        (
            "For family-based indefinite leave to remain, what fee and decision time does GOV.UK give?",
            "settle-in-the-uk",
            "indefinite-leave-to-remain-family",
            "settle-in-the-uk",
            "within 6 months",
        ),
        (
            "Can I include my partner and children in my asylum claim?",
            "asylum",
            "claim-asylum",
            "asylum",
            "dependants included in application",
        ),
    ],
)
def test_middle50_evidence_cases_route_to_specific_govuk_pages(
    question,
    category,
    route_id,
    namespace,
    query_marker,
):
    planner = QueryUnderstandingNode(llm_service=RoutePlanningLLM())

    query_plan, retrieval_plan, queue = planner.plan(question=question)

    assert query_plan.category == category
    assert query_plan.route_id == route_id
    assert retrieval_plan.primary_namespace == namespace
    assert queue[0]["name"] == "route_search"
    assert queue[0]["args"]["route_id"] == route_id
    assert retrieval_plan.lexical_queries == [question]
    assert any(query_marker in item["args"]["query"].lower() for item in queue)


def test_student_dependant_money_is_not_treated_as_application_fee_rule():
    planner = QueryUnderstandingNode(llm_service=RoutePlanningLLM())

    query_plan, _, queue = planner.plan(
        question="How much money does my dependant need for a Student visa if I will study in London?",
    )

    assert query_plan.facts["fee_kind"] == "funds_requirement"
    assert queue[0]["name"] == "route_search"
    assert queue[0]["name"] != "fee_rule_lookup"


@pytest.mark.parametrize(
    ("question", "route_id", "route_marker"),
    [
        (
            "For UK Expansion Worker dependants, how do my partner and children prove their identity?",
            "uk-expansion-worker-visa",
            "UK Expansion Worker visa",
        ),
        (
            "For Religious Worker dependants, what identity proof steps does GOV.UK describe for my partner and children?",
            "religious-worker-visa",
            "Religious Worker visa",
        ),
        (
            "For Scale-up Worker dependants, what identity proof steps does GOV.UK mention for my partner and children?",
            "scale-up-worker-visa",
            "Scale-up Worker visa",
        ),
        (
            "For HPI visa dependants, how might my partner and children prove their identity?",
            "high-potential-individual-visa",
            "High Potential Individual visa",
        ),
    ],
)
def test_dependant_identity_questions_target_route_specific_partner_children_pages(
    question,
    route_id,
    route_marker,
):
    planner = QueryUnderstandingNode(llm_service=RoutePlanningLLM())

    query_plan, retrieval_plan, queue = planner.plan(question=question)

    assert query_plan.category == "work-visas"
    assert query_plan.route_id == route_id
    assert query_plan.intent == "documents"
    assert retrieval_plan.primary_namespace == "work-visas"
    assert retrieval_plan.targets[0].route_id == route_id
    assert route_marker in retrieval_plan.targets[0].query
    assert "proving their identity" in retrieval_plan.targets[0].query
    assert "biometric information" in retrieval_plan.targets[0].query
    assert any(item["args"]["route_id"] == route_id for item in queue)


def test_eta_alias_does_not_match_inside_details_word():
    planner = QueryUnderstandingNode(llm_service=RoutePlanningLLM())

    query_plan, retrieval_plan, queue = planner.plan(
        question="What documents or details should I expect to provide for a Skilled Worker visa application?",
    )

    assert query_plan.category == "work-visas"
    assert retrieval_plan.primary_namespace == "work-visas"
    assert queue[0]["args"]["namespace"] == "work-visas"
    assert queue[0]["args"]["route_id"] != "eta"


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


class PartialEvidencePolicy:
    def review(self, *, question, bundle):
        return EvidencePack(
            accepted_citations=[],
            coverage_by_answer_point={"eligibility_1": ["source-1"]},
            evidence_sufficiency="partial",
            uncovered_answer_points=["deadline_2"],
        )

    def should_retry_after_review(self, *, bundle, pack, retry_count):
        return retry_count == 0 and pack.evidence_sufficiency == "partial"


class NonCriticalPartialEvidencePolicy:
    def review(self, *, question, bundle):
        return EvidencePack(
            accepted_citations=[citation("source-1", "Global Talent visa", "You do not need a sponsor.")],
            coverage_by_answer_point={"eligibility_1": ["source-1"]},
            evidence_sufficiency="partial",
            missing_evidence=["uncovered answer point: next_step_2"],
            uncovered_answer_points=["next_step_2"],
            topic_match=True,
        )

    def should_retry_after_review(self, *, bundle, pack, retry_count):
        from app.core.agent_v2.policies.evidence_review import EvidenceReviewPolicy

        return EvidenceReviewPolicy().should_retry_after_review(
            bundle=bundle,
            pack=pack,
            retry_count=retry_count,
        )


def test_evidence_review_retries_partial_evidence_before_answer_generation():
    node = EvidenceReviewNode(policy=PartialEvidencePolicy())
    query_plan = QueryPlan(
        category="work-visas",
        intent="eligibility",
        route_id="skilled-worker-visa",
        answer_points=[
            AnswerPoint(id="eligibility_1", kind="eligibility", text="Eligibility requirement"),
            AnswerPoint(id="deadline_2", kind="deadline", text="Application timing requirement"),
        ],
    )
    bundle = RetrievalBundle(
        query_plan=query_plan,
        retrieval_plan=RetrievalPlan(primary_namespace="work-visas", route_id="skilled-worker-visa"),
    )

    update = asyncio.run(node({"question": "When can I apply?", "bundle": bundle, "retrieval_retry_count": 0}))

    assert update["gate_decision"].verdict == "retry"
    assert update["evidence_gap"].answer_point_id == "deadline_2"
    assert update["evidence_gap"].allowed_route == "work-visas"
    assert update["evidence_gap"].allowed_route_id == "skilled-worker-visa"


def test_evidence_review_retry_query_avoids_repeating_initial_query():
    node = EvidenceReviewNode(policy=PartialEvidencePolicy())
    first_query = "Skilled Worker visa switch to this visa visit visa cannot apply inside the UK"
    query_plan = QueryPlan(
        category="work-visas",
        intent="eligibility",
        route_id="skilled-worker-visa",
        answer_points=[
            AnswerPoint(id="eligibility_1", kind="eligibility", text="Eligibility requirement"),
            AnswerPoint(id="deadline_2", kind="deadline", text="Application timing requirement"),
        ],
    )
    bundle = RetrievalBundle(
        query_plan=query_plan,
        retrieval_plan=RetrievalPlan(
            primary_namespace="work-visas",
            route_id="skilled-worker-visa",
            semantic_queries=[first_query],
        ),
    )

    update = asyncio.run(
        node(
            {
                "question": "Can I switch from a Standard Visitor visa to a Skilled Worker visa inside the UK?",
                "bundle": bundle,
                "retrieval_retry_count": 0,
            }
        )
    )

    assert update["gate_decision"].verdict == "retry"
    assert update["evidence_gap"].retry_query != first_query
    assert update["evidence_gap"].retry_query == (
        "Skilled Worker visa switch to this visa who cannot apply from inside the UK"
    )


def test_evidence_review_allows_partial_evidence_after_retry():
    node = EvidenceReviewNode(policy=PartialEvidencePolicy())
    query_plan = QueryPlan(
        category="work-visas",
        intent="eligibility",
        route_id="skilled-worker-visa",
        answer_points=[
            AnswerPoint(id="eligibility_1", kind="eligibility", text="Eligibility requirement"),
            AnswerPoint(id="deadline_2", kind="deadline", text="Application timing requirement"),
        ],
    )
    bundle = RetrievalBundle(
        query_plan=query_plan,
        retrieval_plan=RetrievalPlan(primary_namespace="work-visas", route_id="skilled-worker-visa"),
    )

    update = asyncio.run(node({"question": "When can I apply?", "bundle": bundle, "retrieval_retry_count": 1}))

    assert update["gate_decision"].verdict == "accept"
    assert update["evidence_pack"].evidence_sufficiency == "partial"


def test_evidence_review_accepts_noncritical_partial_evidence_without_retry():
    node = EvidenceReviewNode(policy=NonCriticalPartialEvidencePolicy())
    query_plan = QueryPlan(
        category="work-visas",
        intent="eligibility",
        route_id="global-talent",
        answer_points=[
            AnswerPoint(id="eligibility_1", kind="eligibility", text="Eligibility requirement"),
            AnswerPoint(id="next_step_2", kind="next_step", text="Next step requirement"),
        ],
    )
    bundle = RetrievalBundle(
        query_plan=query_plan,
        retrieval_plan=RetrievalPlan(primary_namespace="work-visas", route_id="global-talent"),
    )

    update = asyncio.run(node({"question": "Can I apply for Global Talent without a sponsor?", "bundle": bundle, "retrieval_retry_count": 0}))

    assert update["gate_decision"].verdict == "accept"
    assert update["evidence_pack"].evidence_sufficiency == "partial"
    assert "evidence_gap" not in update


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


def test_evidence_policy_uses_route_id_to_reject_same_topic_adjacent_route():
    plan = QueryPlan(
        category="commonwealth-british-nationals-overseas",
        intent="eligibility",
        route_id="ancestry-visa",
        answer_points=[
            AnswerPoint(
                id="eligibility_1",
                kind="eligibility",
                text="UK Ancestry visa eligibility through a UK-born grandparent",
            )
        ],
    )
    ancestry = Citation(
        source_id="ancestry",
        title="UK Ancestry visa",
        url="https://www.gov.uk/ancestry-visa",
        category="commonwealth-british-nationals-overseas",
        topic_name="Commonwealth citizens and British nationals (overseas)",
        topic_slug="commonwealth-british-nationals-overseas",
        category_path=["Commonwealth citizens and British nationals (overseas)"],
        section_path=["Eligibility"],
        section_title="Eligibility",
        snippet="You may be eligible if one of your grandparents was born in the UK.",
        score=0.9,
    )
    bno = Citation(
        source_id="bno",
        title="British National (Overseas) visa",
        url="https://www.gov.uk/british-national-overseas-bno-visa",
        category="commonwealth-british-nationals-overseas",
        topic_name="Commonwealth citizens and British nationals (overseas)",
        topic_slug="commonwealth-british-nationals-overseas",
        category_path=["Commonwealth citizens and British nationals (overseas)"],
        section_path=["Eligibility"],
        section_title="Eligibility",
        snippet="You can apply if you are a British national overseas from Hong Kong.",
        score=0.9,
    )

    coverage, uncovered, statuses = EvidencePolicy().build_coverage(
        query_plan=plan,
        question="Can I apply for a UK Ancestry visa if my grandparent was born in the UK?",
        citations=[ancestry, bno],
    )

    assert coverage == {"eligibility_1": ["ancestry"]}
    assert uncovered == []
    assert statuses == {"ancestry": "supported", "bno": "adjacent"}


def test_evidence_policy_rejects_adjacent_family_dependant_route_for_child_join_parent():
    plan = QueryPlan(
        category="family-visas",
        intent="general",
        route_id="family-visas",
        answer_points=[
            AnswerPoint(
                id="general_1",
                kind="general",
                text="Can my child join me in the UK on a family visa if I am settled?",
            )
        ],
    )
    family_child = Citation(
        source_id="family-child",
        title="Family visas: apply, extend or switch Apply as a child",
        url="https://www.gov.uk/uk-family-visa/child",
        category="family-visas",
        topic_name="Family in the UK",
        topic_slug="family-visas",
        category_path=["Family in the UK"],
        section_path=[],
        section_title="Family visas: apply, extend or switch Apply as a child",
        snippet="You can apply for a family visa to join your parent in the UK.",
        score=0.9,
    )
    sportsperson_dependants = Citation(
        source_id="sportsperson",
        title="International Sportsperson visa Your partner and children",
        url="https://www.gov.uk/sportsperson-visa/your-partner-and-children",
        category="family-visas",
        topic_name="Family in the UK",
        topic_slug="family-visas",
        category_path=["Family in the UK"],
        section_path=[],
        section_title="International Sportsperson visa Your partner and children",
        snippet="Your partner and children can also apply to join you or stay in the UK as your dependants if they are eligible.",
        score=0.9,
    )

    coverage, uncovered, statuses = EvidencePolicy().build_coverage(
        query_plan=plan,
        question="Can my child join me in the UK on a family visa if I am settled?",
        citations=[family_child, sportsperson_dependants],
    )

    assert coverage == {"general_1": ["family-child"]}
    assert uncovered == []
    assert statuses == {"family-child": "supported", "sportsperson": "adjacent"}


def test_evidence_policy_rejects_adjacent_worker_route_even_with_shared_sponsor_terms():
    plan = QueryPlan(
        category="work-visas",
        intent="eligibility",
        route_id="skilled-worker-visa",
        answer_points=[
            AnswerPoint(
                id="eligibility_1",
                kind="eligibility",
                text="Licensed sponsor requirement for a Skilled Worker visa",
            )
        ],
    )
    creative_worker = Citation(
        source_id="creative",
        title="Creative Worker visa (Temporary Work)",
        url="https://www.gov.uk/creative-worker-visa/eligibility",
        category="work-visas",
        topic_name="Work in the UK",
        topic_slug="work-visas",
        category_path=["Work in the UK", "Creative Worker visa (Temporary Work)"],
        section_path=["Eligibility", "Certificate of sponsorship"],
        section_title="Certificate of sponsorship",
        snippet="You need a certificate of sponsorship reference number before you can apply.",
        score=0.9,
    )

    coverage, uncovered, statuses = EvidencePolicy().build_coverage(
        query_plan=plan,
        question="Do I need a licensed sponsor for a Skilled Worker visa?",
        citations=[creative_worker],
    )

    assert coverage == {}
    assert uncovered == ["eligibility_1"]
    assert statuses == {"creative": "adjacent"}


def test_evidence_adequacy_rejects_transit_context_for_border_documents():
    plan = QueryPlan(
        category="arriving-in-the-uk",
        intent="documents",
        route_id="uk-border-control",
        answer_points=[
            AnswerPoint(id="documents_1", kind="documents", text="Passport or identity document at border control"),
        ],
    )
    transit = Citation(
        source_id="transit",
        title="Visa to pass through the UK in transit",
        url="https://www.gov.uk/transit-visa/direct-airside-transit-visa",
        category="arriving-in-the-uk",
        topic_name="Travelling to the UK",
        topic_slug="arriving-in-the-uk",
        section_path=[],
        section_title="Direct Airside Transit visa",
        snippet="You might need a Direct Airside Transit visa if you will not go through UK border control.",
        score=0.9,
    )

    result = EvidenceAdequacyEvaluator().evaluate(
        question="What documents should I have ready at UK border control?",
        query_plan=plan,
        citations=[transit],
    )

    assert result.supported_ids == set()
    assert result.retry_namespace == "arriving-in-the-uk"
    assert result.retry_route_id == "uk-border-control"
    assert result.uncovered_point_ids == {"documents_1"}


def test_evidence_adequacy_rejects_transit_context_for_lost_passport_entry():
    plan = QueryPlan(
        category="arriving-in-the-uk",
        intent="documents",
        route_id="uk-border-control",
        answer_points=[
            AnswerPoint(id="documents_1", kind="documents", text="Lost passport before UK travel"),
        ],
    )
    transit = Citation(
        source_id="transit",
        title="Visa to pass through the UK in transit",
        url="https://www.gov.uk/transit-visa/direct-airside-transit-visa",
        category="arriving-in-the-uk",
        topic_name="Travelling to the UK",
        topic_slug="arriving-in-the-uk",
        section_path=["Check if you need a visa"],
        section_title="Check if you need a visa",
        snippet="You do not need one if you have a Home Office travel document. You will not go through UK border control.",
        score=0.9,
    )

    result = EvidenceAdequacyEvaluator().evaluate(
        question="I lost my passport before travelling to the UK. Can I still enter?",
        query_plan=plan,
        citations=[transit],
    )

    assert result.supported_ids == set()
    assert result.retry_namespace == "arriving-in-the-uk"
    assert result.retry_route_id == "uk-border-control"
    assert result.uncovered_point_ids == {"documents_1"}


def test_evidence_adequacy_rejects_overview_context_for_skilled_worker_partner():
    plan = QueryPlan(
        category="work-visas",
        intent="eligibility",
        route_id="skilled-worker-visa",
        answer_points=[
            AnswerPoint(id="eligibility_1", kind="eligibility", text="Partner dependant eligibility"),
        ],
    )
    overview = Citation(
        source_id="overview",
        title="Skilled Worker visa Overview",
        url="https://www.gov.uk/skilled-worker-visa",
        category="work-visas",
        topic_name="Work in the UK",
        topic_slug="work-visas",
        category_path=["Work in the UK"],
        section_path=["Eligibility"],
        section_title="Eligibility",
        snippet="A Skilled Worker visa allows you to come to or stay in the UK to do an eligible job.",
        score=0.9,
    )

    result = EvidenceAdequacyEvaluator().evaluate(
        question="Can my partner come with me if I have a Skilled Worker visa?",
        query_plan=plan,
        citations=[overview],
    )

    assert result.supported_ids == set()
    assert result.retry_namespace == "work-visas"
    assert result.retry_route_id == "skilled-worker-visa"
    assert result.uncovered_point_ids == {"eligibility_1"}


def test_evidence_adequacy_rejects_children_born_section_for_skilled_worker_partner():
    plan = QueryPlan(
        category="work-visas",
        intent="eligibility",
        route_id="skilled-worker-visa",
        answer_points=[
            AnswerPoint(id="eligibility_1", kind="eligibility", text="Partner dependant eligibility"),
        ],
    )
    children_born = Citation(
        source_id="children-born",
        title="Skilled Worker visa Your partner and children",
        url="https://www.gov.uk/skilled-worker-visa/your-partner-and-children",
        category="work-visas",
        topic_name="Work in the UK",
        topic_slug="work-visas",
        category_path=["Work in the UK"],
        section_path=["Children born in the UK"],
        section_title="Children born in the UK",
        snippet="If you have children while you are in the UK, they do not automatically become British citizens.",
        score=0.9,
    )

    result = EvidenceAdequacyEvaluator().evaluate(
        question="Can my partner come with me if I have a Skilled Worker visa?",
        query_plan=plan,
        citations=[children_born],
    )

    assert result.supported_ids == set()
    assert result.retry_namespace == "work-visas"
    assert result.retry_route_id == "skilled-worker-visa"
    assert result.uncovered_point_ids == {"eligibility_1"}


def test_evidence_adequacy_rejects_paid_engagement_for_standard_visitor_business_meeting():
    plan = QueryPlan(
        category="tourist-short-stay-visas",
        intent="eligibility",
        route_id="standard-visitor",
        answer_points=[
            AnswerPoint(id="eligibility_1", kind="eligibility", text="Standard Visitor business meeting"),
        ],
    )
    paid_engagement = Citation(
        source_id="paid-engagement",
        title="Visit the UK as a Standard Visitor Visit for a paid engagement or event",
        url="https://www.gov.uk/standard-visitor/paid-engagement-event",
        category="tourist-short-stay-visas",
        topic_name="Visit the UK",
        topic_slug="tourist-short-stay-visas",
        category_path=["Visit the UK"],
        section_path=["Qualified lawyers"],
        section_title="Qualified lawyers",
        snippet="You can be paid by a client to represent them in the UK at a court or tribunal hearing.",
        score=0.9,
    )

    result = EvidenceAdequacyEvaluator().evaluate(
        question="Can I visit the UK for a 5 day business meeting as a Standard Visitor?",
        query_plan=plan,
        citations=[paid_engagement],
    )

    assert result.supported_ids == set()
    assert result.retry_namespace == "tourist-short-stay-visas"
    assert result.retry_route_id == "standard-visitor"
    assert result.uncovered_point_ids == {"eligibility_1"}


def test_evidence_adequacy_rejects_adjacent_standard_visitor_child_page_for_overview():
    plan = QueryPlan(
        category="tourist-short-stay-visas",
        intent="eligibility",
        route_id="standard-visitor",
        answer_points=[
            AnswerPoint(id="eligibility_1", kind="eligibility", text="Standard Visitor tourism and friends"),
        ],
    )
    child_page = Citation(
        source_id="under-18",
        title="Visit the UK as a Standard Visitor If you're under 18",
        url="https://www.gov.uk/standard-visitor/if-youre-under-18",
        category="tourist-short-stay-visas",
        topic_name="Visit the UK",
        topic_slug="tourist-short-stay-visas",
        category_path=["Visit the UK"],
        section_path=["If you're under 18"],
        section_title="If you're under 18",
        snippet="You may visit the UK if you are under 18 and have suitable travel arrangements.",
        score=0.9,
    )

    result = EvidenceAdequacyEvaluator().evaluate(
        question="I want to visit the UK for a holiday and maybe see friends. Is the Standard Visitor route the right place to start?",
        query_plan=plan,
        citations=[child_page],
    )

    assert result.supported_ids == set()
    assert result.retry_namespace == "tourist-short-stay-visas"
    assert result.retry_route_id == "standard-visitor"
    assert result.uncovered_point_ids == {"eligibility_1"}


def test_evidence_adequacy_rejects_adjacent_family_pages_for_partner_income():
    plan = QueryPlan(
        category="family-visas",
        intent="fees",
        route_id="uk-family-visa",
        answer_points=[
            AnswerPoint(id="fees_1", kind="fees", text="Family visa partner minimum income"),
        ],
    )
    partner_page = Citation(
        source_id="partner-spouse",
        title="Family visas: apply, extend or switch Apply as a partner or spouse",
        url="https://www.gov.uk/uk-family-visa/partner-spouse",
        category="family-visas",
        topic_name="Family visas",
        topic_slug="family-visas",
        category_path=["Family visas"],
        section_path=["Apply as a partner or spouse"],
        section_title="Apply as a partner or spouse",
        snippet="You must be able to prove your relationship to your partner.",
        score=0.9,
    )

    result = EvidenceAdequacyEvaluator().evaluate(
        question="What minimum income does GOV.UK normally require for a partner family visa?",
        query_plan=plan,
        citations=[partner_page],
    )

    assert result.supported_ids == set()
    assert result.retry_namespace == "family-visas"
    assert result.retry_route_id == "uk-family-visa"
    assert "financial requirements" in result.retry_query


def test_evidence_adequacy_rejects_asylum_support_for_asylum_claim_dependants():
    plan = QueryPlan(
        category="asylum",
        intent="eligibility",
        route_id="claim-asylum",
        answer_points=[
            AnswerPoint(id="eligibility_1", kind="eligibility", text="Include partner and children in asylum claim"),
        ],
    )
    asylum_support = Citation(
        source_id="asylum-support",
        title="Asylum support How to claim",
        url="https://www.gov.uk/asylum-support/how-to-claim",
        category="asylum",
        topic_name="Asylum",
        topic_slug="asylum",
        category_path=["Asylum"],
        section_path=["How to claim"],
        section_title="How to claim",
        snippet="You can apply for short-term support using form ASF1.",
        score=0.9,
    )

    result = EvidenceAdequacyEvaluator().evaluate(
        question="Can I include my partner and children in my asylum claim?",
        query_plan=plan,
        citations=[asylum_support],
    )

    assert result.supported_ids == set()
    assert result.retry_namespace == "asylum"
    assert result.retry_route_id == "claim-asylum"
    assert result.uncovered_point_ids == {"eligibility_1"}


def test_evidence_adequacy_rejects_adjacent_student_sections_for_term_work():
    plan = QueryPlan(
        category="student-visas",
        intent="eligibility",
        route_id="student-visas",
        answer_points=[
            AnswerPoint(id="eligibility_1", kind="eligibility", text="Student visa work during term time"),
        ],
    )
    family_members = Citation(
        source_id="family-members",
        title="Student visa Your partner and children",
        url="https://www.gov.uk/student-visa/family-members",
        category="student-visas",
        topic_name="Student visas",
        topic_slug="student-visas",
        category_path=["Student visas"],
        section_path=["Apply inside the UK to extend or switch"],
        section_title="Apply inside the UK to extend or switch",
        snippet="Your partner and children may apply as dependants.",
        score=0.9,
    )

    result = EvidenceAdequacyEvaluator().evaluate(
        question="Can I work during term time on a Student visa?",
        query_plan=plan,
        citations=[family_members],
    )

    assert result.supported_ids == set()
    assert result.retry_namespace == "student-visas"
    assert result.retry_route_id == "student-visa"
    assert result.uncovered_point_ids == {"eligibility_1"}


def test_evidence_adequacy_rejects_bno_welcome_programme_for_settlement():
    plan = QueryPlan(
        category="commonwealth-british-nationals-overseas",
        intent="eligibility",
        route_id="british-national-overseas-bno-visa",
        answer_points=[
            AnswerPoint(id="eligibility_1", kind="eligibility", text="BNO settlement after 5 years"),
        ],
    )
    welcome = Citation(
        source_id="welcome",
        title="Welcome Programme: Hong Kong British National (Overseas) visa holders in the UK",
        url="https://www.gov.uk/guidance/welcome-a-guide-for-hong-kong-british-national-overseas-visa-holders-in-the-uk",
        category="commonwealth-british-nationals-overseas",
        topic_name="Commonwealth citizens and British nationals (overseas)",
        topic_slug="commonwealth-british-nationals-overseas",
        category_path=["Commonwealth citizens and British nationals (overseas)"],
        section_path=["Welcome Programme for BN(O) visa holders"],
        section_title="Welcome Programme for BN(O) visa holders",
        snippet="The programme supports BN(O) visa holders settling into life in the UK after 5 years.",
        score=0.9,
    )

    result = EvidenceAdequacyEvaluator().evaluate(
        question="Can British National Overseas visa holders apply for settlement after 5 years?",
        query_plan=plan,
        citations=[welcome],
    )

    assert result.supported_ids == set()
    assert result.retry_namespace == "commonwealth-british-nationals-overseas"
    assert result.retry_route_id == "british-national-overseas-bno-visa"
    assert result.uncovered_point_ids == {"eligibility_1"}


def test_eta_question_overrides_incorrect_family_category_hint():
    agent = QueryUnderstandingNode()

    query_plan, retrieval_plan, tool_queue = agent.plan(
        question="If my family is travelling to the UK and we all need ETA permission, do children need their own ETA too?",
        category="family-visas",
    )

    assert query_plan.category == "what-you-need-to-do"
    assert query_plan.route_id == "eta"
    assert retrieval_plan.primary_namespace == "what-you-need-to-do"
    assert retrieval_plan.targets[0].route_id == "eta"
    assert "children babies need their own ETA" in retrieval_plan.targets[0].query
    assert tool_queue[0]["args"]["namespace"] == "what-you-need-to-do"


def test_family_income_question_plans_specific_income_target():
    agent = QueryUnderstandingNode()

    query_plan, retrieval_plan, tool_queue = agent.plan(
        question="What minimum income does GOV.UK normally require for a partner family visa?",
        category="family-visas",
    )

    assert query_plan.category == "family-visas"
    assert query_plan.route_id == "uk-family-visa"
    assert query_plan.answer_points[0].kind == "fees"
    assert retrieval_plan.targets[0].route_id == "uk-family-visa"
    assert "proof of income partner minimum income" in retrieval_plan.targets[0].query
    assert any(item["args"]["route_id"] == "uk-family-visa" for item in tool_queue[1:])


def test_family_and_ilr_route_support_accepts_partner_income_and_fee_timing_evidence():
    registry = RouteIntentSupportRegistry()
    family_income = citation(
        "family-income",
        "Family visas: apply, extend or switch Proof of income",
        "If you apply for a family visa as a partner, you and your partner usually need to prove "
        "that your combined income is at least £29,000 a year.",
    )
    family_income.category = "family-visas"
    family_income.url = "https://www.gov.uk/uk-family-visa/proof-income-partner"
    ilr_fee = citation(
        "ilr-family",
        "Indefinite leave to remain if you have family in the UK Fees and how long it takes",
        "It costs £3,226 for each person applying. You’ll usually get a decision within 6 months "
        "if you apply using the standard service.",
    )
    ilr_fee.category = "settle-in-the-uk"
    ilr_fee.url = "https://www.gov.uk/indefinite-leave-to-remain-family"

    assert registry.classify(
        category="family-visas",
        question="What minimum income does GOV.UK normally require for a partner family visa?",
        answer_point="Applicable fee or cost requested by the user",
        citation=family_income,
        route_id="uk-family-visa",
    ) == "supported"
    assert registry.classify(
        category="settle-in-the-uk",
        question="For family-based indefinite leave to remain, what fee and decision time does GOV.UK give?",
        answer_point="Applicable fee or cost requested by the user",
        citation=ilr_fee,
        route_id="indefinite-leave-to-remain-family",
    ) == "supported"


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


def test_critic_does_not_reject_matched_fee_rule_on_generic_topic_mismatch():
    source = Citation(
        source_id="standard_visitor_6_month_fee",
        title="Home Office immigration and nationality fees",
        url="https://www.gov.uk/government/publications/visa-regulations-revised-table/home-office-immigration-and-nationality-fees-8-april-2026",
        category="tourist-short-stay-visas",
        section_title="Visas and applications made outside the UK",
        snippet="Visit visa short up to 6 months has a fee from 8 April 2026 of GBP 135.",
        score=1.0,
    )
    rule = RuleEvidence(
        rule_id="standard_visitor_6_month_fee",
        answer="The Standard Visitor visa fee for up to 6 months is GBP 135.",
        citation=source,
    )
    bundle = RetrievalBundle(
        query_plan=QueryPlan(
            category="tourist-short-stay-visas",
            intent="fees",
            route_id="standard-visitor",
        ),
        retrieval_plan=RetrievalPlan(
            primary_namespace="tourist-short-stay-visas",
            route_id="standard-visitor",
            semantic_queries=["How much does a Standard Visitor visa cost?"],
        ),
        rule_evidence=rule,
    )
    evidence_pack = EvidencePack(
        accepted_citations=[source],
        matched_rule=rule,
        coverage_by_answer_point={"fee_rule": ["standard_visitor_6_month_fee"]},
        evidence_sufficiency="sufficient",
    )
    draft = DraftAnswer(
        answer_type="rule_answer",
        answer="The Standard Visitor visa fee for up to 6 months is GBP 135.",
        claim_to_citation_ids={"fee_rule": ["standard_visitor_6_month_fee"]},
    )

    decision = CriticNode().run(
        bundle=bundle,
        evidence_pack=evidence_pack,
        draft=draft,
        retry_count=0,
        revision_count=0,
    )

    assert decision.verdict == "approve"
    assert decision.checks["topic_match"] is True


def test_critic_revises_high_risk_inverse_first_sentence_not_stated_in_evidence():
    accepted = citation(
        "graduate",
        "Graduate visa",
        "You must be in the UK when you apply for a Graduate visa.",
    )
    accepted.category = "student-visas"
    query_plan = QueryPlan(
        category="student-visas",
        intent="eligibility",
        route_id="graduate-visa",
        answer_points=[AnswerPoint(id="eligibility_1", kind="eligibility", text="Graduate visa application location")],
    )
    bundle = RetrievalBundle(
        query_plan=query_plan,
        retrieval_plan=RetrievalPlan(
            primary_namespace="student-visas",
            semantic_queries=["Can I apply for a Graduate visa from outside the UK after finishing my course?"],
        ),
    )
    evidence_pack = EvidencePack(
        accepted_citations=[accepted],
        coverage_by_answer_point={"eligibility_1": ["graduate"]},
        evidence_sufficiency="sufficient",
    )
    draft = DraftAnswer(
        answer_type="direct",
        answer="You cannot apply for a Graduate visa from outside the UK after finishing your course.",
        claim_to_citation_ids={"eligibility_1": ["graduate"]},
    )

    decision = CriticNode().run(
        bundle=bundle,
        evidence_pack=evidence_pack,
        draft=draft,
        retry_count=0,
        revision_count=0,
    )

    assert decision.verdict == "revise"
    assert "first_sentence_grounded" in decision.failed_checks
    assert decision.unsupported_claims == [draft.answer]
    assert "Rewrite the first sentence" in decision.revision_instruction


def test_first_sentence_guard_does_not_refuse_after_revision_budget():
    accepted = citation(
        "graduate",
        "Graduate visa",
        "You must be in the UK when you apply for a Graduate visa.",
    )
    accepted.category = "student-visas"
    query_plan = QueryPlan(
        category="student-visas",
        intent="eligibility",
        route_id="graduate-visa",
        answer_points=[AnswerPoint(id="eligibility_1", kind="eligibility", text="Graduate visa application location")],
    )
    bundle = RetrievalBundle(
        query_plan=query_plan,
        retrieval_plan=RetrievalPlan(
            primary_namespace="student-visas",
            semantic_queries=["Can I apply for a Graduate visa from outside the UK after finishing my course?"],
        ),
    )
    evidence_pack = EvidencePack(
        accepted_citations=[accepted],
        coverage_by_answer_point={"eligibility_1": ["graduate"]},
        evidence_sufficiency="sufficient",
    )
    draft = DraftAnswer(
        answer_type="direct",
        answer="You cannot apply for a Graduate visa from outside the UK after finishing your course.",
        claim_to_citation_ids={"eligibility_1": ["graduate"]},
    )

    decision = CriticNode().run(
        bundle=bundle,
        evidence_pack=evidence_pack,
        draft=draft,
        retry_count=0,
        revision_count=1,
    )

    assert decision.verdict == "partial"
    assert "first_sentence_grounded" in decision.failed_checks


def test_final_answer_self_check_removes_unsupported_sentence():
    policy = FinalAnswerSelfCheckPolicy()
    draft = DraftAnswer(
        answer_type="direct",
        answer="You can always appeal. Your decision letter will tell you if you can appeal.",
    )
    decision = CriticDecision(
        verdict="partial",
        unsupported_claims=["You can always appeal."],
    )

    cleaned, removed = policy.apply(draft=draft, decision=decision)

    assert removed == ["You can always appeal."]
    assert cleaned.answer_type == "direct"
    assert cleaned.answer == "Your decision letter will tell you if you can appeal."
    assert cleaned.warnings == ["final_answer_self_check_removed_unsupported_claims"]


def test_final_answer_self_check_downgrades_empty_answer_to_no_evidence():
    policy = FinalAnswerSelfCheckPolicy()
    draft = DraftAnswer(
        answer_type="direct",
        answer="You cannot apply from outside the UK.",
    )
    decision = CriticDecision(
        verdict="partial",
        unsupported_claims=["You cannot apply from outside the UK."],
    )

    cleaned, removed = policy.apply(draft=draft, decision=decision)

    assert removed == ["You cannot apply from outside the UK."]
    assert cleaned.answer_type == "no_evidence"
    assert "could not find enough relevant GOV.UK evidence" in cleaned.answer


def test_final_answer_self_check_removes_meta_evidence_wording():
    policy = FinalAnswerSelfCheckPolicy()
    draft = DraftAnswer(
        answer_type="direct",
        answer=(
            "The Standard Visitor route is the right place to start for your visit.\n\n"
            "Check the GOV.UK website for more information: https://www.gov.uk/standard-visitor\n\n"
            "Note that this answer is based on the accepted evidence provided. "
            "Guidance can change, so check the official government website."
        ),
    )
    decision = CriticDecision(verdict="approve")

    cleaned, removed = policy.apply(draft=draft, decision=decision)

    assert "Standard Visitor route is the right place" in cleaned.answer
    assert "Check the GOV.UK" not in cleaned.answer
    assert "accepted evidence" not in cleaned.answer
    assert "Guidance can change" not in cleaned.answer
    assert removed
    assert FinalAnswerSelfCheckPolicy.meta_warning_code in cleaned.warnings


def test_final_answer_self_check_removes_govuk_guidance_meta_variants():
    policy = FinalAnswerSelfCheckPolicy()
    draft = DraftAnswer(
        answer_type="direct",
        answer=(
            "You cannot work for a UK company unless the work is a permitted paid engagement.\n\n"
            "Note: Check if your short paid work qualifies as a permitted paid engagement and check "
            "the conditions on the GOV.UK page, as guidance can change.\n\n"
            "This answer is based on the GOV.UK guidance for Standard Visitor visa holders."
        ),
    )
    decision = CriticDecision(verdict="approve")

    cleaned, removed = policy.apply(draft=draft, decision=decision)

    assert cleaned.answer == "You cannot work for a UK company unless the work is a permitted paid engagement."
    assert removed
    assert FinalAnswerSelfCheckPolicy.meta_warning_code in cleaned.warnings


def test_evidence_review_limits_accepted_citations_and_coverage():
    policy = EvidenceReviewPolicy()
    accepted = [
        citation(f"source-{index}", "Student visa", f"Evidence {index}")
        for index in range(1, 8)
    ]
    rejected = [citation("rejected", "Student visa", "Rejected evidence")]
    coverage = {
        "point-1": [item.source_id for item in accepted[:5]],
        "point-2": [accepted[5].source_id],
        "point-3": [accepted[6].source_id],
    }

    limited, rejected_after_limit, coverage_after_limit, uncovered = policy._limit_accepted_citations(
        accepted=accepted,
        rejected=rejected,
        coverage=coverage,
        uncovered=[],
        answer_point_ids=["point-1", "point-2", "point-3"],
    )

    assert [item.source_id for item in limited] == [
        "source-1",
        "source-2",
        "source-3",
        "source-4",
        "source-5",
        "source-6",
        "source-7",
    ]
    assert {item.source_id for item in rejected_after_limit} == {"rejected"}
    assert coverage_after_limit == {
        "point-1": ["source-1", "source-2", "source-3", "source-4", "source-5"],
        "point-2": ["source-6"],
        "point-3": ["source-7"],
    }
    assert uncovered == []


def test_critic_accepts_high_risk_first_sentence_that_follows_evidence_wording():
    accepted = citation(
        "graduate",
        "Graduate visa",
        "You must be in the UK when you apply for a Graduate visa.",
    )
    accepted.category = "student-visas"
    query_plan = QueryPlan(
        category="student-visas",
        intent="eligibility",
        route_id="graduate-visa",
        answer_points=[AnswerPoint(id="eligibility_1", kind="eligibility", text="Graduate visa application location")],
    )
    bundle = RetrievalBundle(
        query_plan=query_plan,
        retrieval_plan=RetrievalPlan(
            primary_namespace="student-visas",
            semantic_queries=["Can I apply for a Graduate visa from outside the UK after finishing my course?"],
        ),
    )
    evidence_pack = EvidencePack(
        accepted_citations=[accepted],
        coverage_by_answer_point={"eligibility_1": ["graduate"]},
        evidence_sufficiency="sufficient",
    )
    draft = DraftAnswer(
        answer_type="direct",
        answer="GOV.UK says you must be in the UK when you apply for a Graduate visa.",
        claim_to_citation_ids={"eligibility_1": ["graduate"]},
    )

    decision = CriticNode().run(
        bundle=bundle,
        evidence_pack=evidence_pack,
        draft=draft,
        retry_count=0,
        revision_count=0,
    )

    assert decision.verdict == "approve"
    assert decision.checks["first_sentence_grounded"] is True


def test_critic_revises_no_information_meta_statement_when_evidence_is_sufficient():
    accepted = citation(
        "child-student",
        "Child Student visa",
        "You can work part-time during term for up to 10 hours per week.",
    )
    accepted.category = "student-visas"
    query_plan = QueryPlan(
        category="student-visas",
        intent="eligibility",
        route_id="child-study-visa",
        answer_points=[AnswerPoint(id="eligibility_1", kind="eligibility", text="Child Student work during term")],
    )
    bundle = RetrievalBundle(
        query_plan=query_plan,
        retrieval_plan=RetrievalPlan(
            primary_namespace="student-visas",
            semantic_queries=["Can a Child Student work full time during term time?"],
        ),
    )
    evidence_pack = EvidencePack(
        accepted_citations=[accepted],
        coverage_by_answer_point={"eligibility_1": ["child-student"]},
        evidence_sufficiency="sufficient",
    )
    draft = DraftAnswer(
        answer_type="direct",
        answer="There is no information about working full time during term time.",
        claim_to_citation_ids={"eligibility_1": ["child-student"]},
    )

    decision = CriticNode().run(
        bundle=bundle,
        evidence_pack=evidence_pack,
        draft=draft,
        retry_count=0,
        revision_count=0,
    )

    assert decision.verdict == "revise"
    assert "first_sentence_grounded" in decision.failed_checks


def test_critic_revises_yes_no_answer_when_first_sentence_entities_are_not_in_evidence():
    accepted = Citation(
        source_id="evisa",
        title="eVisas: access and use your online immigration status",
        url="https://www.gov.uk/evisa",
        category="arriving-in-the-uk",
        topic_name="Travelling to the UK",
        topic_slug="arriving-in-the-uk",
        section_title="When you do not need an eVisa",
        snippet="You do not need an eVisa if you are visiting the UK with an electronic travel authorisation (ETA).",
        score=0.9,
    )
    query_plan = QueryPlan(
        category="arriving-in-the-uk",
        intent="eligibility",
        route_id="eta",
        answer_points=[AnswerPoint(id="eligibility_1", kind="eligibility", text="children need their own ETA")],
    )
    bundle = RetrievalBundle(
        query_plan=query_plan,
        retrieval_plan=RetrievalPlan(
            primary_namespace="arriving-in-the-uk",
            semantic_queries=["If my family is travelling to the UK, do children need their own ETA too?"],
        ),
    )
    evidence_pack = EvidencePack(
        accepted_citations=[accepted],
        coverage_by_answer_point={"eligibility_1": ["evisa"]},
        evidence_sufficiency="sufficient",
    )
    draft = DraftAnswer(
        answer_type="direct",
        answer="If your family is travelling to the UK, children do not need their own ETA too.",
        claim_to_citation_ids={"eligibility_1": ["evisa"]},
    )

    decision = CriticNode().run(
        bundle=bundle,
        evidence_pack=evidence_pack,
        draft=draft,
        retry_count=0,
        revision_count=0,
    )

    assert decision.verdict == "revise"
    assert "first_sentence_grounded" in decision.failed_checks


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


def test_semantic_only_overgeneralization_cannot_refuse_after_revision():
    critic = CriticNode()
    approved = CriticDecision(verdict="approve", checks={"citation_supported": True})

    final = critic._merge_semantic(
        decision=approved,
        missing=[],
        overgeneralized=["You can always appeal"],
        revision_count=1,
    )

    assert final.verdict == "partial"
    assert final.failed_checks == ["conditional_overgeneralization"]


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
        "unsupported_claims": [],
        "overgeneralized_claims": ["You can always appeal"],
    }


def test_semantic_reflection_drops_missing_requirement_already_present_in_draft():
    critic = CriticNode()

    findings = critic._validated_semantic_findings(
        args={"missing_answer_points": ["eligibility_1"]},
        requirement_ids={"eligibility_1"},
        requirement_text_by_id={
            "eligibility_1": "Eligibility requested: Can a Hong Kong British National Overseas citizen apply for the BNO visa?"
        },
        draft="A Hong Kong British National Overseas citizen can apply for the BNO visa.",
    )

    assert findings["missing_answer_points"] == []


def test_semantic_reflection_rejects_whole_draft_as_overgeneralized_claim():
    critic = CriticNode()
    draft = (
        "You can visit the UK for a two week holiday as a Standard Visitor. "
        "You must follow the permitted activities and leave at the end of your visit."
    )

    findings = critic._validated_semantic_findings(
        args={"overgeneralized_claims": [draft]},
        requirement_ids=set(),
        draft=draft,
    )

    assert findings["overgeneralized_claims"] == []


class UnsupportedClaimLLM:
    async def ainvoke(self, messages, *, tools=None, tool_choice=None):
        return AIMessage(
            content="",
            tool_calls=[
                {
                    "name": str(tool_choice),
                    "args": {"unsupported_claims": ["You can always appeal."]},
                    "id": f"call-{tool_choice}",
                    "type": "tool_call",
                }
            ],
        )


async def test_reflection_runs_semantic_review_for_sufficient_direct_answer(anyio_backend):
    accepted = citation("appeal", "Appeal against a visa or immigration decision", "Your decision letter will tell you if you can appeal.")
    accepted.category = "immigration-appeals"
    query_plan = QueryPlan(
        category="immigration-appeals",
        intent="eligibility",
        answer_points=[AnswerPoint(id="eligibility_1", kind="eligibility", text="Appeal eligibility")],
    )
    bundle = RetrievalBundle(
        query_plan=query_plan,
        retrieval_plan=RetrievalPlan(primary_namespace="immigration-appeals", semantic_queries=["Can I appeal?"]),
    )
    evidence_pack = EvidencePack(
        accepted_citations=[accepted],
        coverage_by_answer_point={"eligibility_1": ["appeal"]},
        evidence_sufficiency="sufficient",
    )
    state = {
        "question": "Can I appeal?",
        "bundle": bundle,
        "evidence_pack": evidence_pack,
        "draft": DraftAnswer(
            answer_type="direct",
            answer="You can always appeal. Your decision letter will explain your rights.",
            claim_to_citation_ids={"eligibility_1": ["appeal"]},
        ),
    }

    update = await CriticNode(llm_service=UnsupportedClaimLLM())(state)

    assert update["decision"].verdict == "revise"
    assert update["decision"].failed_checks == ["semantic_safety_reflection"]
    assert set(update["agent_io"][0].input) == {
        "phase",
        "question",
        "draft_answer",
        "accepted_evidence",
        "citations",
    }
    assert update["agent_io"][0].output["verdict"] == "revise"
    assert "not supported" in update["agent_io"][0].output["feedback"]


class UnexpectedReflectionLLM:
    async def ainvoke(self, messages, *, tools=None, tool_choice=None):
        raise AssertionError("semantic reflection should not run for a grounded constrained output")


def test_extractive_fee_answer_selects_one_matching_markdown_row():
    from types import SimpleNamespace

    answer = EvidenceAnswerNode()._extractive_fee_answer(
        question="What is the Standard Visitor visa fee for up to 6 months?",
        intent="fees",
        citations=[
            SimpleNamespace(
                snippet=(
                    "| Fee | Maximum length of stay |\n"
                    "| Standard Visitor visa | £135 | 6 months |\n"
                    "| Standard Visitor visa for medical reasons | £234 | 11 months |\n"
                    "| 2 year long-term Standard Visitor visa | £506 | 6 months per visit |"
                )
            )
        ],
    )

    assert answer == "Standard Visitor visa: £135 (6 months)."


async def test_grounded_choice_contract_skips_redundant_model_reflection(anyio_backend):
    accepted = citation(
        "processing",
        "Visa decision waiting times",
        "You will usually get a decision within 8 weeks when you apply from inside the UK.",
    )
    accepted.category = "what-you-need-to-do"
    question = (
        "How long does the decision usually take when applying from inside the UK?\n"
        "Choose one option.\nA. 3 weeks\nB. 8 weeks\nC. 6 months\nD. Not stated\n"
        "Return exactly one option label: A, B, C, or D."
    )
    query_plan = QueryPlan(
        category="what-you-need-to-do",
        intent="general",
        answer_points=[AnswerPoint(id="general_1", kind="general", text="Decision time")],
    )
    bundle = RetrievalBundle(
        query_plan=query_plan,
        retrieval_plan=RetrievalPlan(
            primary_namespace="what-you-need-to-do",
            semantic_queries=["inside UK visa decision time"],
        ),
    )
    evidence_pack = EvidencePack(
        accepted_citations=[accepted],
        coverage_by_answer_point={"general_1": ["processing"]},
        evidence_sufficiency="sufficient",
    )
    state = {
        "question": question,
        "bundle": bundle,
        "evidence_pack": evidence_pack,
        "draft": DraftAnswer(
            answer_type="direct",
            answer="The decision usually takes 8 weeks [1].",
            claim_to_citation_ids={"general_1": ["processing"]},
        ),
    }

    update = await CriticNode(llm_service=UnexpectedReflectionLLM())(state)

    assert update["decision"].verdict == "approve"
    assert update["semantic_reflection_run"] is False
    assert update["agent_io"][0].output["execution"] == "deterministic"
    assert update["agent_io"][0].output["reason"] == "grounded_constrained_output"
