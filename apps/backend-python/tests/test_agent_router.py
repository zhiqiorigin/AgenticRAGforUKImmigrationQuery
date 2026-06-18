from app.core.agent.components.router import AgentRouter
from app.core.agent.tools.tool_selector import CLARIFICATION_TOOL, FEE_RULE_TOOL, VECTOR_RETRIEVAL_TOOL


def test_agent_router_exposes_fee_route_state_for_specific_family_question():
    route = AgentRouter().route("I want to join my spouse from outside the UK. How much does a family visa cost?")

    assert route.category == "family-visas"
    assert route.topic_slug == "family-visas"
    assert route.topic_name == "Family in the UK"
    assert route.selected_topics == ["family-visas"]
    assert route.selected_namespace == "family-visas"
    assert route.intent == "fees"
    assert route.extracted_facts == {
        "application_location": "outside_uk",
        "relationship": "spouse",
    }
    assert route.missing_facts == []
    assert route.selected_tool == FEE_RULE_TOOL
    assert route.needs_clarification is False


def test_agent_router_selects_clarification_tool_when_required_facts_are_missing():
    route = AgentRouter().route("How much does a family visa cost?")

    assert route.category == "family-visas"
    assert route.selected_namespace == "family-visas"
    assert route.intent == "fees"
    assert route.extracted_facts == {}
    assert route.selected_tool == CLARIFICATION_TOOL
    assert route.needs_clarification is True
    assert route.missing_facts == [
        "What is your relationship to the person you want to join in the UK?",
        "Are you applying from inside or outside the UK?",
    ]


def test_agent_router_extracts_student_cas_without_forcing_document_clarification():
    route = AgentRouter().route("What documents do I need for a Student visa if I already have a CAS?")

    assert route.category == "student-visas"
    assert route.topic_slug == "student-visas"
    assert route.topic_name == "Study in the UK"
    assert route.selected_namespace == "student-visas"
    assert route.intent == "documents"
    assert route.extracted_facts == {"has_cas": True}
    assert route.selected_tool == VECTOR_RETRIEVAL_TOOL
    assert route.needs_clarification is False


def test_agent_router_merges_known_facts_for_multi_turn_clarification():
    route = AgentRouter().route(
        "I am applying from outside the UK.",
        category="family-visas",
        known_facts={"relationship": "spouse"},
        prior_intent="fees",
    )

    assert route.category == "family-visas"
    assert route.intent == "fees"
    assert route.extracted_facts == {
        "relationship": "spouse",
        "application_location": "outside_uk",
    }
    assert route.missing_facts == []
    assert route.selected_tool == FEE_RULE_TOOL


def test_agent_router_merges_student_cas_for_multi_turn_eligibility():
    route = AgentRouter().route(
        "Yes, I have a CAS from my university.",
        category="student-visas",
        prior_intent="eligibility",
    )

    assert route.category == "student-visas"
    assert route.intent == "eligibility"
    assert route.extracted_facts == {"has_cas": True}
    assert route.missing_facts == []
    assert route.selected_tool == VECTOR_RETRIEVAL_TOOL


def test_agent_router_asks_next_work_fact_after_sponsor_is_known():
    route = AgentRouter().route(
        "I have a job offer from a UK licensed sponsor.",
        category="work-visas",
        prior_intent="eligibility",
    )

    assert route.category == "work-visas"
    assert route.intent == "eligibility"
    assert route.extracted_facts == {"has_job_offer_or_sponsor": True}
    assert route.missing_facts == ["Do you know the salary and occupation code for the role?"]
    assert route.selected_tool == CLARIFICATION_TOOL


def test_agent_router_merges_work_salary_and_occupation_for_multi_turn_eligibility():
    route = AgentRouter().route(
        "I know the salary and occupation code for the role.",
        category="work-visas",
        known_facts={"has_job_offer_or_sponsor": True},
        prior_intent="eligibility",
    )

    assert route.category == "work-visas"
    assert route.intent == "eligibility"
    assert route.extracted_facts == {
        "has_job_offer_or_sponsor": True,
        "has_salary": True,
        "has_occupation_code": True,
    }
    assert route.missing_facts == []
    assert route.selected_tool == VECTOR_RETRIEVAL_TOOL


def test_agent_router_merges_visitor_purpose_and_duration_for_multi_turn_general():
    route = AgentRouter().route(
        "It is for a two week holiday.",
        category="tourist-short-stay-visas",
        prior_intent="general",
    )

    assert route.category == "tourist-short-stay-visas"
    assert route.topic_slug == "tourist-short-stay-visas"
    assert route.topic_name == "Visit the UK"
    assert route.intent == "general"
    assert route.extracted_facts == {
        "visit_purpose": "holiday",
        "visit_duration": "two week",
    }
    assert route.missing_facts == []
    assert route.selected_tool == VECTOR_RETRIEVAL_TOOL


def test_agent_router_does_not_clarify_standard_visitor_rule_summary():
    route = AgentRouter().route("Can I study a recreational course on a Standard Visitor visa?")

    assert route.category == "tourist-short-stay-visas"
    assert route.intent == "general"
    assert route.missing_facts == []
    assert route.selected_tool == VECTOR_RETRIEVAL_TOOL


def test_agent_router_prioritizes_settlement_for_skilled_worker_ilr_timing():
    route = AgentRouter().route("When can a Skilled Worker apply for indefinite leave to remain?")

    assert route.category == "settle-in-the-uk"
    assert route.selected_namespace == "settle-in-the-uk"
    assert route.alternate_categories == ["work-visas"]
    assert route.alternate_namespaces == ["work-visas"]
    assert route.missing_facts == []
    assert route.selected_tool == VECTOR_RETRIEVAL_TOOL


def test_agent_router_retrieves_for_route_rule_questions_without_clarifying():
    questions = [
        "What is the Skilled Worker salary threshold?",
        "Can I apply for Global Talent without a sponsor?",
        "Can I bring my child as a Student dependant?",
        "What is the family visa income requirement for a partner?",
    ]

    for question in questions:
        route = AgentRouter().route(question)
        assert route.missing_facts == []
        assert route.selected_tool == VECTOR_RETRIEVAL_TOOL
