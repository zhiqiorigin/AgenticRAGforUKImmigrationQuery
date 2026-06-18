from app.core.agent.components.router import AgentRoute, AgentRouter
from app.core.agent.components.tool_policy import AgentToolPolicy
from app.core.agent.tools.tool_selector import FEE_RULE_TOOL, VECTOR_RETRIEVAL_TOOL


def test_agent_tool_policy_keeps_fee_rule_when_structured_rule_matches():
    route = AgentRouter().route("I want to join my spouse from outside the UK. How much does a family visa cost?")

    assert route.selected_tool == FEE_RULE_TOOL
    assert AgentToolPolicy().selected_tool(route) == FEE_RULE_TOOL


def test_agent_tool_policy_uses_retrieval_when_fee_rule_has_no_match():
    route = AgentRoute(
        category="family-visas",
        topic_slug="family-visas",
        topic_name="Family in the UK",
        selected_namespace="family-visas",
        intent="fees",
        extracted_facts={
            "relationship": "fiance",
            "application_location": "outside_uk",
        },
        missing_facts=[],
        selected_tool=FEE_RULE_TOOL,
        alternate_categories=[],
    )

    assert AgentToolPolicy().selected_tool(route) == VECTOR_RETRIEVAL_TOOL
