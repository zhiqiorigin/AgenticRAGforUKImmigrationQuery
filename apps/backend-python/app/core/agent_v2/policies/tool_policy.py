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
    if query_plan.intent == "fees" and not retry and _has_deterministic_fee_rule(query_plan):
        return [{"name": "fee_rule_lookup", "args": {}}]
    query = retrieval_plan.semantic_queries[0]
    original_query = retrieval_plan.lexical_queries[0] if retrieval_plan.lexical_queries else None
    query_is_rewritten = (
        original_query is not None
        and query.strip().lower() != original_query.strip().lower()
    )
    if retry:
        if evidence_gap is None:
            return []
        if retrieval_plan.allow_global_fallback:
            return [
                {
                    "name": "route_search",
                    "args": {
                        "query": evidence_gap.retry_query,
                        "namespace": None,
                        "route_id": None,
                        "purpose": "global_retrieval_retry",
                    },
                }
            ]
        if evidence_gap.allowed_route is None:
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
    if retrieval_plan.primary_namespace is None and not retrieval_plan.allow_global_fallback:
        return []
    queue = []
    seen = set()

    def append_route_search(
        *,
        search_query: str,
        namespace: str | None,
        route_id: str | None,
        purpose: str | None = None,
    ) -> None:
        key = (search_query.strip().lower(), namespace, route_id)
        if key in seen:
            return
        seen.add(key)
        args = {
            "query": search_query,
            "namespace": namespace,
            "route_id": route_id,
        }
        if purpose is not None:
            args["purpose"] = purpose
        queue.append({"name": "route_search", "args": args})

    # Retrieve the unmodified user query first. Its same-topic candidates can
    # support one bounded PRF expansion before evidence assembly.
    if original_query is not None:
        append_route_search(
            search_query=original_query,
            namespace=retrieval_plan.primary_namespace,
            route_id=retrieval_plan.route_id,
            purpose="original_query",
        )
    append_route_search(
        search_query=query,
        namespace=retrieval_plan.primary_namespace,
        route_id=retrieval_plan.route_id if query_is_rewritten or query_plan.intent == "fees" else None,
        purpose="rewritten_query" if query_is_rewritten else None,
    )
    for semantic_query in retrieval_plan.semantic_queries[1:]:
        append_route_search(
            search_query=semantic_query,
            namespace=retrieval_plan.primary_namespace,
            route_id=retrieval_plan.route_id,
            purpose="source_context",
        )
    if not retry and retrieval_plan.targets:
        for target in retrieval_plan.targets:
            if target.namespace is None:
                continue
            append_route_search(
                search_query=target.query,
                namespace=target.namespace,
                route_id=target.route_id,
                purpose=target.purpose,
            )
    return queue


def _has_deterministic_fee_rule(query_plan: QueryPlan) -> bool:
    facts = query_plan.facts
    if facts.get("disable_fee_rule_lookup"):
        return False
    if facts.get("fee_kind") == "funds_requirement":
        return False
    if facts.get("fee_kind") == "health_surcharge":
        return False
    if facts.get("route_comparison"):
        return False
    if query_plan.category == "tourist-short-stay-visas":
        return True
    if query_plan.category == "student-visas":
        return facts.get("fee_kind") == "application_fee"
    if query_plan.category == "family-visas":
        return bool(facts.get("relationship") and facts.get("application_location"))
    return False
