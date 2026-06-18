from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.agent.components.fact_extractor import extract_user_facts
from app.core.agent_v2.contracts import QueryPlan, RetrievalBundle, RetrievalPlan, ToolCallTrace
from app.core.agent_v2.tools.rule_tools import AgentV2RuleTools
from app.core.agent_v2.tools.search_tools import AgentV2SearchTools
from app.core.rag.route_hints import RAGRouteHintResolver
from app.domain.immigration.categories import (
    detect_category,
    detect_intent,
    missing_required_facts,
    missing_required_facts_from_facts,
    ranked_category_candidates,
    vector_namespace_for_category,
)


class QueryRetrievalAgent:
    """Understands the user turn and gathers candidate evidence."""

    def __init__(
        self,
        *,
        search_tools: AgentV2SearchTools | None = None,
        rule_tools: AgentV2RuleTools | None = None,
        route_hint_resolver: RAGRouteHintResolver | None = None,
    ):
        self.search_tools = search_tools or AgentV2SearchTools()
        self.rule_tools = rule_tools or AgentV2RuleTools()
        self.route_hint_resolver = route_hint_resolver or RAGRouteHintResolver()

    async def run(
        self,
        *,
        db: Session,
        question: str,
        top_k: int,
        knowledge_base_id: str | None,
        category: str | None = None,
        known_facts: dict | None = None,
        prior_intent: str | None = None,
        retry: bool = False,
    ) -> RetrievalBundle:
        query_plan = self._build_query_plan(
            question=question,
            category=category,
            known_facts=known_facts,
            prior_intent=prior_intent,
        )
        retrieval_plan = self._build_retrieval_plan(question=question, query_plan=query_plan, retry=retry)
        tool_calls: list[ToolCallTrace] = []

        if query_plan.requires_clarification:
            return RetrievalBundle(
                query_plan=query_plan,
                retrieval_plan=retrieval_plan,
                candidates=[],
                citations=[],
                rule_evidence=None,
                tool_calls=tool_calls,
            )

        rule_evidence = None
        if query_plan.intent == "fees":
            rule_evidence, trace = self.rule_tools.fee_rule_lookup(
                category=query_plan.category,
                intent=query_plan.intent,
                facts=query_plan.facts,
            )
            tool_calls.append(trace)
            if rule_evidence is not None:
                return RetrievalBundle(
                    query_plan=query_plan,
                    retrieval_plan=retrieval_plan,
                    candidates=[],
                    citations=[rule_evidence.citation],
                    rule_evidence=rule_evidence,
                    tool_calls=tool_calls,
                )

        all_results = []
        all_citations = []
        primary_query = retrieval_plan.semantic_queries[0] if retrieval_plan.semantic_queries else question
        results, citations, trace = await self.search_tools.hybrid_search(
            db=db,
            query=primary_query,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            namespace=retrieval_plan.primary_namespace,
        )
        all_results.extend(results)
        all_citations.extend(citations)
        tool_calls.append(trace)

        if retry:
            for namespace in retrieval_plan.alternate_namespaces[:2]:
                results, citations, trace = await self.search_tools.hybrid_search(
                    db=db,
                    query=primary_query,
                    top_k=top_k,
                    knowledge_base_id=knowledge_base_id,
                    namespace=namespace,
                )
                all_results.extend(results)
                all_citations.extend(citations)
                tool_calls.append(trace)

            results, citations, trace = await self.search_tools.govuk_section_lookup(
                db=db,
                query=primary_query,
                top_k=top_k,
                knowledge_base_id=knowledge_base_id,
                namespace=None,
            )
            all_results.extend(results)
            all_citations.extend(citations)
            tool_calls.append(trace)

        return RetrievalBundle(
            query_plan=query_plan,
            retrieval_plan=retrieval_plan,
            candidates=self.search_tools.result_deduplicate(all_results),
            citations=self.search_tools.citation_deduplicate(all_citations),
            rule_evidence=rule_evidence,
            tool_calls=tool_calls,
        )

    def _build_query_plan(
        self,
        *,
        question: str,
        category: str | None,
        known_facts: dict | None,
        prior_intent: str | None,
    ) -> QueryPlan:
        route_hint = self.route_hint_resolver.resolve(question)
        selected_category = category or route_hint.category or detect_category(question)
        intent = prior_intent or self._detect_intent(question)
        facts = {
            **(known_facts or {}),
            **extract_user_facts(question, selected_category),
        }
        if selected_category and (known_facts or prior_intent):
            missing_facts = missing_required_facts_from_facts(
                category=selected_category,
                intent=intent,
                facts=facts,
            )
        else:
            missing_facts = missing_required_facts(question, selected_category) if selected_category else []
        ranked = ranked_category_candidates(question, limit=3)
        alternate_categories = [item for item in ranked if item != selected_category][:2]
        return QueryPlan(
            category=selected_category,
            intent=intent,
            route_namespace=route_hint.namespace,
            facts=facts,
            missing_facts=missing_facts,
            requires_clarification=bool(missing_facts),
            risk_level=self._risk_level(intent=intent, missing_facts=missing_facts),
            avoid_topics=self._avoid_topics(question),
            alternate_categories=alternate_categories,
        )

    def _build_retrieval_plan(self, *, question: str, query_plan: QueryPlan, retry: bool) -> RetrievalPlan:
        rewritten = self._rewrite_query(question=question, query_plan=query_plan)
        primary_namespace = query_plan.route_namespace or vector_namespace_for_category(query_plan.category)
        alternate_namespaces = [
            namespace
            for namespace in [
                vector_namespace_for_category(query_plan.category),
                *[vector_namespace_for_category(category) for category in query_plan.alternate_categories],
            ]
            if namespace and namespace != primary_namespace
        ]
        return RetrievalPlan(
            primary_namespace=primary_namespace,
            alternate_namespaces=alternate_namespaces,
            semantic_queries=[rewritten],
            lexical_queries=[question],
            section_targets=[],
            fallback_used=retry,
        )

    def _rewrite_query(self, *, question: str, query_plan: QueryPlan) -> str:
        normalized = question.lower()
        if query_plan.category == "immigration-appeals" and ("appeal" in normalized or "refus" in normalized):
            return "Appeal against a visa or immigration decision legal right to appeal decision letter"
        if query_plan.category == "work-visas" and "global talent" in normalized:
            return "Global Talent visa no job offer no employer sponsor eligibility"
        if query_plan.category == "work-visas" and "skilled worker" in normalized and query_plan.intent == "documents":
            return "What documents must I provide for a Skilled Worker visa?"
        if query_plan.category == "tourist-short-stay-visas" and "standard visitor" in normalized and "study" in normalized:
            return "What study is allowed as a Standard Visitor in the UK?"
        if query_plan.category == "what-you-need-to-do" and "right to rent" in normalized:
            return "Prove your right to rent in England to a landlord share code GOV.UK"
        if query_plan.category == "ukrainian-nationals" and ("homes for ukraine" in normalized or "ukrainian" in normalized):
            return "Homes for Ukraine Sponsorship Scheme apply Ukrainian national come to the UK"
        return question

    def _risk_level(self, *, intent: str, missing_facts: list[str]) -> str:
        if missing_facts:
            return "needs_facts"
        if intent in {"fees", "eligibility", "documents"}:
            return "high"
        return "normal"

    def _detect_intent(self, question: str) -> str:
        normalized = question.lower()
        if any(term in normalized for term in ["fee", "fees", "cost", "how much"]):
            return "fees"
        if any(term in normalized for term in ["document", "documents", "passport", "share code", "prove my right", "prove your right"]):
            return "documents"
        if any(term in normalized for term in ["eligible", "eligibility", "can i", "do i need", "when can", "appeal", "refused", "refusal"]):
            return "eligibility"
        return detect_intent(question)

    def _avoid_topics(self, question: str) -> list[str]:
        normalized = question.lower()
        avoid = []
        if "right to rent" in normalized:
            avoid.append("right to work")
        if "standard visitor" in normalized:
            avoid.append("student visa")
        if "skilled worker" in normalized:
            avoid.append("seasonal worker")
        if "homes for ukraine" in normalized:
            avoid.extend(["creative worker", "certificate of sponsorship"])
        return avoid
