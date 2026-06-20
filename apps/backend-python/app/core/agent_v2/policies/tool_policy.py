from app.core.agent_v2.contracts import QueryPlan, RetrievalPlan


def build_tool_queue(
    *,
    query_plan: QueryPlan,
    retrieval_plan: RetrievalPlan,
    retry: bool,
) -> list[dict]:
    """Return the bounded, policy-approved tool sequence for one retrieval pass."""
    if query_plan.requires_clarification:
        return []
    if query_plan.intent == "fees" and not retry:
        return [{"name": "fee_rule_lookup", "args": {}}]

    query = retrieval_plan.semantic_queries[0]
    if retry:
        if not retrieval_plan.allow_global_fallback:
            return []
        return [
            {
                "name": "govuk_section_lookup",
                "args": {"query": query, "namespace": None},
            }
        ]
    if retrieval_plan.primary_namespace is None:
        return []
    return [
        {
            "name": "hybrid_search",
            "args": {"query": query, "namespace": retrieval_plan.primary_namespace},
        }
    ]
