from dataclasses import replace

from langchain_core.messages import HumanMessage

from app.core.agent_v2.contracts import QueryPlan, RetrievalPlan
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.policies.fact_extraction import extract_user_facts
from app.core.agent_v2.policies.answer_points import build_answer_points
from app.core.agent_v2.policies.dynamic_route_planning import DynamicRoutePlanner
from app.core.agent_v2.policies.tool_policy import build_tool_queue
from app.core.agent_v2.tools.rule_tools import AgentV2RuleTools
from app.core.agent_v2.tools.search_tools import AgentV2SearchTools
from app.core.llm.service import LLMService, get_llm_service
from app.core.agent_v2.runtime.tracing import trace_node
from app.core.rag.route_hints import RAGRouteHintResolver
from app.core.retrieval.namespaces import RetrievalNamespaceRegistry
from app.domain.immigration.categories import (
    detect_category,
    detect_intent,
    missing_required_facts,
    missing_required_facts_from_facts,
    ranked_category_candidates,
    vector_namespace_for_category,
)


class QueryUnderstandingNode:
    def __init__(
        self,
        *,
        search_tools: AgentV2SearchTools | None = None,
        rule_tools: AgentV2RuleTools | None = None,
        route_hint_resolver: RAGRouteHintResolver | None = None,
        llm_service: LLMService | None = None,
        namespace_registry: RetrievalNamespaceRegistry | None = None,
    ):
        self.search_tools = search_tools or AgentV2SearchTools()
        self.rule_tools = rule_tools or AgentV2RuleTools()
        self.route_hint_resolver = route_hint_resolver or RAGRouteHintResolver()
        self.llm_service = llm_service or get_llm_service()
        self.namespace_registry = namespace_registry or RetrievalNamespaceRegistry()
        self.dynamic_route_planner = DynamicRoutePlanner(
            llm_service=self.llm_service,
            namespace_registry=self.namespace_registry,
        )

    @trace_node("query_understanding")
    async def __call__(self, state: AgentV2GraphState) -> dict:
        retry = state.get("retrieval_retry_count", 0) > 0
        if retry and state.get("query_plan") and state.get("evidence_gap"):
            query_plan = state["query_plan"]
            gap = state["evidence_gap"]
            retrieval_plan = RetrievalPlan(
                primary_namespace=gap.allowed_route,
                route_id=gap.allowed_route_id or query_plan.route_id,
                semantic_queries=[gap.retry_query],
                lexical_queries=[state["question"]],
                section_targets=[gap.missing_section] if gap.missing_section else [],
                fallback_used=True,
                allow_global_fallback=False,
                fallback_reason=gap.reason,
            )
            return {
                "retrieval_plan": retrieval_plan,
                "tool_queue": build_tool_queue(
                    query_plan=query_plan,
                    retrieval_plan=retrieval_plan,
                    retry=True,
                    evidence_gap=gap,
                ),
            }
        query_plan, retrieval_plan, tool_queue = self.plan(
            question=state["question"],
            category=state.get("category"),
            known_facts=state.get("known_facts"),
            prior_intent=state.get("prior_intent"),
            retry=False,
        )
        if query_plan.route_confidence == "low" and not state.get("category"):
            dynamic = await self.dynamic_route_planner.plan(question=state["question"])
            missing_facts = list(query_plan.missing_facts)
            if dynamic.requires_clarification:
                clarification = dynamic.clarification_question or "Which UK immigration route are you asking about?"
                if clarification not in missing_facts:
                    missing_facts.append(clarification)
            query_plan = replace(
                query_plan,
                category=dynamic.category,
                route_id=query_plan.route_id or dynamic.category,
                route_namespace=dynamic.namespace,
                missing_facts=missing_facts,
                required_facts=missing_facts,
                requires_clarification=dynamic.requires_clarification,
                route_confidence=dynamic.confidence,
                decision_source="model",
            )
            retrieval_plan = self._build_retrieval_plan(
                question=state["question"],
                query_plan=query_plan,
                retry=False,
            )
            tool_queue = build_tool_queue(
                query_plan=query_plan,
                retrieval_plan=retrieval_plan,
                retry=False,
            )
        return {
            "query_plan": query_plan,
            "retrieval_plan": retrieval_plan,
            "tool_queue": tool_queue,
            "messages": [HumanMessage(content=state["question"], id="current-user-question")],
        }

    def plan(
        self,
        *,
        question: str,
        category: str | None = None,
        known_facts: dict | None = None,
        prior_intent: str | None = None,
        retry: bool = False,
    ) -> tuple[QueryPlan, RetrievalPlan, list[dict]]:
        query_plan = self._build_query_plan(
            question=question,
            category=category,
            known_facts=known_facts,
            prior_intent=prior_intent,
        )
        retrieval_plan = self._build_retrieval_plan(question=question, query_plan=query_plan, retry=retry)
        return query_plan, retrieval_plan, build_tool_queue(
            query_plan=query_plan,
            retrieval_plan=retrieval_plan,
            retry=retry,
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
        facts = {**(known_facts or {}), **extract_user_facts(question, selected_category)}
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
        if category:
            route_confidence, decision_source = "high", "caller"
        elif route_hint.category or route_hint.namespace:
            route_confidence, decision_source = "high", "route_hint"
        elif selected_category and len(ranked) == 1:
            route_confidence, decision_source = "medium", "taxonomy"
        else:
            route_confidence, decision_source = "low", "unresolved"
        return QueryPlan(
            category=selected_category,
            intent=intent,
            route=route_hint.namespace,
            route_id=route_hint.namespace or selected_category,
            route_namespace=self.namespace_registry.normalize(route_hint.namespace),
            facts=facts,
            missing_facts=missing_facts,
            requires_clarification=bool(missing_facts),
            risk_level=self._risk_level(intent=intent, missing_facts=missing_facts),
            avoid_topics=self._avoid_topics(question),
            alternate_categories=alternate_categories,
            required_facts=missing_facts,
            answer_points=build_answer_points(
                question=question,
                intent=intent,
                missing_facts=missing_facts,
            ),
            route_confidence=route_confidence,
            decision_source=decision_source,
        )

    def _build_retrieval_plan(self, *, question: str, query_plan: QueryPlan, retry: bool) -> RetrievalPlan:
        rewritten = self._rewrite_query(question=question, query_plan=query_plan)
        category_namespace = vector_namespace_for_category(query_plan.category)
        primary_namespace = self.namespace_registry.primary(
            route_namespace=query_plan.route_namespace,
            category_namespace=category_namespace,
        )
        alternate_namespaces = self.namespace_registry.alternates(
            [
                category_namespace,
                *[vector_namespace_for_category(category) for category in query_plan.alternate_categories],
            ],
            primary=primary_namespace,
        )
        return RetrievalPlan(
            primary_namespace=primary_namespace,
            route_id=query_plan.route_id,
            alternate_namespaces=alternate_namespaces,
            semantic_queries=[rewritten],
            lexical_queries=[question],
            section_targets=[],
            fallback_used=retry,
            allow_global_fallback=False,
            fallback_reason="scoped_evidence_insufficient" if retry else None,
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
        if "standard visitor" in normalized and not any(
            marker in normalized for marker in ["not standard visitor", "not a standard visitor"]
        ):
            avoid.append("student visa")
        if "student visa" in normalized and any(
            marker in normalized for marker in ["not standard visitor", "not a standard visitor"]
        ):
            avoid.append("standard visitor")
        if "skilled worker" in normalized:
            avoid.append("seasonal worker")
        if "homes for ukraine" in normalized:
            avoid.extend(["creative worker", "certificate of sponsorship"])
        return avoid
