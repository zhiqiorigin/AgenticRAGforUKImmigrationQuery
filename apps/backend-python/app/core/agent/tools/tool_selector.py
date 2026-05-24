CLARIFICATION_TOOL = "clarification"
FEE_RULE_TOOL = "fee_rule"
VECTOR_RETRIEVAL_TOOL = "vector_retrieval"

FEE_RULE_CATEGORIES = {
    "family-visas",
    "student-visas",
    "tourist-short-stay-visas",
}


class ToolSelector:
    def select(self, intent: str, missing_facts: list[str], category: str | None = None) -> str:
        if missing_facts:
            return CLARIFICATION_TOOL
        if intent == "fees" and category in FEE_RULE_CATEGORIES:
            return FEE_RULE_TOOL
        return VECTOR_RETRIEVAL_TOOL
