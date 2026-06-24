from app.core.agent_v2.contracts import EvidenceGap, QueryPlan, RetrievalPlan


def build_tool_queue(
    *,
    query_plan: QueryPlan,
    retrieval_plan: RetrievalPlan,
    retry: bool,
    evidence_gap: EvidenceGap | None = None,
) -> list[dict]:
    """Return the bounded, policy-approved tool sequence for one retrieval pass."""
    if query_plan.requires_clarification:
        return []
    if query_plan.intent == "fees" and not retry:
        return [{"name": "fee_rule_lookup", "args": {}}]

    query = retrieval_plan.semantic_queries[0]
    if retry:
        if evidence_gap is None or evidence_gap.allowed_route is None:
            return []
        return [
            {
                "name": "section_lookup",
                "args": {
                    "query": evidence_gap.retry_query,
                    "namespace": evidence_gap.allowed_route,
                    "route_id": evidence_gap.allowed_route_id,
                    "section": evidence_gap.missing_section,
                },
            }
        ]
    if retrieval_plan.primary_namespace is None:
        return []
    return [
        {
            "name": "route_search",
            "args": {
                "query": query,
                "namespace": retrieval_plan.primary_namespace,
                "route_id": retrieval_plan.route_id,
            },
        }
    ]
