from __future__ import annotations

from app.core.agent_v2.contracts import RuleEvidence, ToolCallTrace
from app.core.rules.fee_rule_service import FeeRuleService


class AgentV2RuleTools:
    def __init__(self, *, fee_rule_service: FeeRuleService | None = None):
        self.fee_rule_service = fee_rule_service or FeeRuleService()

    def fee_rule_lookup(
        self,
        *,
        category: str | None,
        intent: str,
        facts: dict,
    ) -> tuple[RuleEvidence | None, ToolCallTrace]:
        match = self.fee_rule_service.match(category=category, intent=intent, facts=facts)
        if match is None:
            return None, ToolCallTrace(
                tool="fee_rule_lookup",
                result_count=0,
                metadata={"category": category, "intent": intent},
            )
        return RuleEvidence(
            rule_id=match.rule.id,
            answer=match.answer,
            citation=match.citation,
        ), ToolCallTrace(
            tool="fee_rule_lookup",
            result_count=1,
            metadata={"category": category, "intent": intent, "rule_id": match.rule.id},
        )

