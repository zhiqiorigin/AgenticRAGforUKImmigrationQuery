"""Tool policy component for thesis-stage Agentic RAG."""

from app.core.agent.components.router import AgentRoute
from app.core.agent.tools.tool_selector import FEE_RULE_TOOL, VECTOR_RETRIEVAL_TOOL
from app.core.rules.fee_rule_service import FeeRuleService


class AgentToolPolicy:
    """Keeps selected-tool decisions isolated from orchestration code."""

    def __init__(self, *, fee_rule_service: FeeRuleService | None = None):
        self.fee_rule_service = fee_rule_service or FeeRuleService()

    def selected_tool(self, route: AgentRoute) -> str:
        if route.selected_tool == FEE_RULE_TOOL and not self._has_matching_fee_rule(route):
            return VECTOR_RETRIEVAL_TOOL
        return route.selected_tool

    def _has_matching_fee_rule(self, route: AgentRoute) -> bool:
        return (
            self.fee_rule_service.match(
                category=route.category,
                intent=route.intent,
                facts=route.extracted_facts,
            )
            is not None
        )
