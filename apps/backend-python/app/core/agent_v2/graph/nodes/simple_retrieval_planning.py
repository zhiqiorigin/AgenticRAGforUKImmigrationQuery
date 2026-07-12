from __future__ import annotations

import json
import re
from dataclasses import replace

from langchain_core.messages import HumanMessage, SystemMessage

from app.core.agent_v2.contracts import AgentIORecord, QueryPlan, RetrievalPlan, RetrievalTarget
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.policies.answer_points import build_answer_points
from app.core.agent_v2.policies.retrieval_profile import RetrievalProfilePolicy
from app.core.agent_v2.prompts.query_rewrite import QUERY_REWRITE_SYSTEM_PROMPT, build_query_rewrite_prompt
from app.core.agent_v2.policies.tool_policy import build_tool_queue
from app.core.agent_v2.runtime.tracing import trace_node
from app.core.agent_v2.tools.rule_tools import AgentV2RuleTools
from app.core.agent_v2.tools.search_tools import AgentV2SearchTools
from app.core.llm.service import LLMService, get_llm_service
from app.core.retrieval.namespaces import RetrievalNamespaceRegistry
from app.core.retrieval.route_registry import DEFAULT_ROUTE_REGISTRY


class SimpleRetrievalPlanningNode:
    """Simplified Agentic RAG planner.

    The planner intentionally avoids route/task orchestration. It keeps only the
    branch that matters for the current architecture: fee evidence lookup versus
    general hybrid retrieval. Answer quality is handled after retrieval by
    evidence review, answer generation, and critic.
    """

    def __init__(
        self,
        *,
        search_tools: AgentV2SearchTools | None = None,
        rule_tools: AgentV2RuleTools | None = None,
        llm_service: LLMService | None = None,
        namespace_registry: RetrievalNamespaceRegistry | None = None,
    ):
        self.search_tools = search_tools or AgentV2SearchTools()
        self.rule_tools = rule_tools or AgentV2RuleTools()
        self.llm_service = llm_service or get_llm_service()
        self.namespace_registry = namespace_registry or RetrievalNamespaceRegistry()
        self.retrieval_profile_policy = RetrievalProfilePolicy()

    @trace_node("query_understanding")
    async def __call__(self, state: AgentV2GraphState) -> dict:
        retry = state.get("retrieval_retry_count", 0) > 0
        if retry and state.get("query_plan") and state.get("evidence_gap"):
            return self._retry_plan(state)

        query_plan = self._build_query_plan(state["question"])
        rewrite = await self._rewrite_queries(
            question=state["question"],
            mode=query_plan.intent,
            route_title_hint=query_plan.facts.get("route_title_hint"),
        )
        query_plan = self._with_rewrite_plan(
            query_plan=query_plan,
            rewritten_queries=rewrite["rewritten_queries"],
            must_keep_terms=rewrite["must_keep_terms"],
            avoid_terms=rewrite["avoid_terms"],
            rewrite_source=rewrite["source"],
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
        update = {
            "query_plan": query_plan,
            "retrieval_plan": retrieval_plan,
            "tool_queue": tool_queue,
            "messages": [HumanMessage(content=state["question"], id="current-user-question")],
            "agent_io": [
                AgentIORecord(
                    agent="policy_evidence_agent",
                    input={
                        "phase": "simple_retrieval_planning",
                        "question": state["question"],
                        "mode": query_plan.intent,
                    },
                    output={
                        "intent": query_plan.intent,
                        "route_id": query_plan.route_id,
                        "semantic_queries": retrieval_plan.semantic_queries,
                        "must_keep_terms": query_plan.facts.get("rewrite_must_keep_terms", []),
                        "avoid_terms": query_plan.facts.get("rewrite_avoid_terms", []),
                        "rewrite_source": query_plan.facts.get("rewrite_source"),
                        "primary_namespace": retrieval_plan.primary_namespace,
                        "allow_global_fallback": retrieval_plan.allow_global_fallback,
                        "retrieval_profile": (
                            retrieval_plan.retrieval_profile.name
                            if retrieval_plan.retrieval_profile
                            else None
                        ),
                    },
                    tool_requests=tool_queue,
                )
            ],
        }
        if state.get("scope_decision") is not None:
            update["scope_decision"] = replace(
                state["scope_decision"],
                route_id=query_plan.route_id,
                intent=query_plan.intent,
                required_facts=[],
                next_action="continue",
                reason_code="uk_immigration_request",
            )
        return update

    def _retry_plan(self, state: AgentV2GraphState) -> dict:
        query_plan = state["query_plan"]
        gap = state["evidence_gap"]
        retry_query = gap.retry_query or state["question"]
        retrieval_plan = RetrievalPlan(
            primary_namespace=gap.allowed_route,
            route_id=gap.allowed_route_id or query_plan.route_id,
            semantic_queries=[retry_query, state["question"]],
            lexical_queries=[state["question"]],
            section_targets=[gap.missing_section] if gap.missing_section else [],
            retrieval_profile=self.retrieval_profile_policy.select(query_plan=query_plan, retry=True),
            fallback_used=True,
            allow_global_fallback=gap.allowed_route is None,
            fallback_reason=gap.reason,
        )
        tool_queue = build_tool_queue(
            query_plan=query_plan,
            retrieval_plan=retrieval_plan,
            retry=True,
            evidence_gap=gap,
        )
        return {
            "retrieval_plan": retrieval_plan,
            "tool_queue": tool_queue,
            "agent_io": [
                AgentIORecord(
                    agent="policy_evidence_agent",
                    input={
                        "phase": "retrieval_retry_planning",
                        "question": state["question"],
                        "mode": "retrieval_retry",
                        "evidence_gap": {
                            "answer_point_id": gap.answer_point_id,
                            "requirement_text": gap.requirement_text,
                            "missing_section": gap.missing_section,
                            "allowed_route": gap.allowed_route,
                            "allowed_route_id": gap.allowed_route_id,
                            "failure_reason": gap.failure_reason,
                        },
                    },
                    output={
                        "semantic_queries": retrieval_plan.semantic_queries,
                        "section_targets": retrieval_plan.section_targets,
                        "retrieval_profile": retrieval_plan.retrieval_profile.name,
                        "fallback_reason": retrieval_plan.fallback_reason,
                    },
                    tool_requests=tool_queue,
                )
            ],
        }

    def _build_query_plan(self, question: str) -> QueryPlan:
        intent = "fees" if self._is_fee_question(question) else "general"
        route = DEFAULT_ROUTE_REGISTRY.resolve(question)
        route_id = self._fee_route_id(route.route_id if route else None) if intent == "fees" else None
        category = route.topic_slug if route and intent == "fees" else None
        route_title_hint = route.title_markers[0] if route and route.title_markers else None
        facts = {
            "agentic_mode": "fee_evidence" if intent == "fees" else "hybrid_retrieval",
            "disable_fee_rule_lookup": True,
            "route_title_hint": route_title_hint,
        }
        if intent == "fees":
            facts["fee_kind"] = "application_fee"
        return QueryPlan(
            category=category,
            intent=intent,
            route=route_id,
            route_id=route_id,
            route_namespace=category,
            facts=facts,
            missing_facts=[],
            requires_clarification=False,
            risk_level="high" if intent == "fees" else "normal",
            answer_points=build_answer_points(question=question, intent=intent, missing_facts=[]),
            retrieval_targets=[],
            intent_summary=f"{intent}: retrieve GOV.UK evidence for the user's exact question",
            route_confidence="medium" if route_id else "low",
            decision_source="taxonomy" if route_id else "unresolved",
        )

    def _build_retrieval_plan(self, *, question: str, query_plan: QueryPlan, retry: bool) -> RetrievalPlan:
        rewritten_queries = [target.query for target in query_plan.retrieval_targets]
        semantic_queries = self._dedupe_queries([*rewritten_queries, question])
        return RetrievalPlan(
            primary_namespace=query_plan.category,
            route_id=query_plan.route_id,
            semantic_queries=semantic_queries,
            lexical_queries=[question],
            targets=[],
            section_targets=[],
            retrieval_profile=self.retrieval_profile_policy.select(query_plan=query_plan, retry=retry),
            fallback_used=False,
            allow_global_fallback=True,
            fallback_reason=None,
        )

    async def _rewrite_queries(
        self,
        *,
        question: str,
        mode: str,
        route_title_hint: str | None,
    ) -> dict:
        fallback_queries = self._fallback_rewrite_queries(
            question=question,
            mode=mode,
            route_title_hint=route_title_hint,
        )
        try:
            response = await self.llm_service.ainvoke(
                [
                    SystemMessage(content=QUERY_REWRITE_SYSTEM_PROMPT),
                    HumanMessage(
                        content=build_query_rewrite_prompt(
                            question=question,
                            mode=mode,
                            route_title_hint=route_title_hint,
                        )
                    ),
                ]
            )
            parsed = self._parse_rewrite_payload(response.content)
            queries = self._valid_rewritten_queries(parsed.get("rewritten_queries"), question=question)
            if not queries:
                queries = fallback_queries
            return {
                "rewritten_queries": queries[:3],
                "must_keep_terms": self._string_list(parsed.get("must_keep_terms"))[:8],
                "avoid_terms": self._string_list(parsed.get("avoid_terms"))[:8],
                "source": "llm",
            }
        except Exception:
            return {
                "rewritten_queries": fallback_queries,
                "must_keep_terms": [],
                "avoid_terms": [],
                "source": "fallback",
            }

    def _with_rewrite_plan(
        self,
        *,
        query_plan: QueryPlan,
        rewritten_queries: list[str],
        must_keep_terms: list[str],
        avoid_terms: list[str],
        rewrite_source: str,
    ) -> QueryPlan:
        targets = [
            RetrievalTarget(
                query=query,
                namespace=query_plan.category,
                route_id=query_plan.route_id,
                purpose="fee_reference" if query_plan.intent == "fees" else "primary_answer",
            )
            for query in rewritten_queries
            if query.strip().lower() != ""
        ]
        return replace(
            query_plan,
            facts={
                **query_plan.facts,
                "rewrite_must_keep_terms": must_keep_terms,
                "rewrite_avoid_terms": avoid_terms,
                "rewrite_source": rewrite_source,
            },
            retrieval_targets=targets,
        )

    def _parse_rewrite_payload(self, content: str) -> dict:
        text = content.strip()
        fenced = re.search(r"```(?:json)?\s*(.*?)```", text, flags=re.DOTALL | re.IGNORECASE)
        if fenced:
            text = fenced.group(1).strip()
        return json.loads(text)

    def _valid_rewritten_queries(self, value, *, question: str) -> list[str]:
        queries = []
        for item in self._string_list(value):
            cleaned = self._clean_query(item)
            if not cleaned:
                continue
            if len(cleaned.split()) > 32:
                cleaned = " ".join(cleaned.split()[:32])
            queries.append(cleaned)
        return self._dedupe_queries(queries)

    def _fallback_rewrite_queries(self, *, question: str, mode: str, route_title_hint: str | None) -> list[str]:
        cleaned = self._clean_query(question)
        if mode == "fees":
            suffix = "fees and how long it takes application fee GOV.UK"
        else:
            suffix = "GOV.UK visa immigration guidance"
        base = f"{route_title_hint} {cleaned}" if route_title_hint else cleaned
        return [self._clean_query(f"{base} {suffix}")]

    def _clean_query(self, value: str) -> str:
        cleaned = re.sub(r"\b(?:please|can you|could you|i am|i'm|i want to|i need to|for uk immigration purposes)\b", " ", value, flags=re.IGNORECASE)
        cleaned = re.sub(r"\s+", " ", cleaned).strip(" ?.")
        return cleaned

    def _string_list(self, value) -> list[str]:
        if not isinstance(value, list):
            return []
        return [str(item).strip() for item in value if str(item).strip()]

    def _dedupe_queries(self, queries: list[str]) -> list[str]:
        deduped = []
        seen = set()
        for query in queries:
            normalized = query.strip().lower()
            if not normalized or normalized in seen:
                continue
            seen.add(normalized)
            deduped.append(query.strip())
        return deduped

    def _route_title(self, route_id: str | None) -> str | None:
        definition = DEFAULT_ROUTE_REGISTRY.get(route_id)
        if definition and definition.title_markers:
            return definition.title_markers[0]
        return None

    def _fee_route_id(self, route_id: str | None) -> str | None:
        if route_id == "student-visa/family-members":
            return "student-visa"
        return route_id

    def _is_fee_question(self, question: str) -> bool:
        normalized = question.lower()
        return any(marker in normalized for marker in ["fee", "fees", "cost", "costs", "how much", "free to apply"])
