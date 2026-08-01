from __future__ import annotations

import json
import re
from dataclasses import replace

from langchain_core.messages import HumanMessage, SystemMessage

from app.core.agent_v2.contracts import AgentIORecord, QueryPlan, RetrievalPlan, RetrievalTarget
from app.core.agent_v2.agents import QueryPlanningAgent
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.policies.answer_points import build_answer_points
from app.core.agent_v2.policies.memory_context import contextualize_follow_up_question
from app.core.agent_v2.policies.retrieval_profile import RetrievalProfilePolicy
from app.core.agent_v2.policies.retrieval_query import retrieval_question_text
from app.core.agent_v2.prompts.query_rewrite import QUERY_REWRITE_SYSTEM_PROMPT, build_query_rewrite_prompt
from app.core.agent_v2.policies.tool_policy import build_tool_queue
from app.core.agent_v2.runtime.tracing import trace_node
from app.core.agent_v2.runtime.tracing import final_content_message
from app.core.agent_v2.tools.rule_tools import AgentV2RuleTools
from app.core.agent_v2.tools.search_tools import AgentV2SearchTools
from app.core.llm.service import LLMService, get_llm_service
from app.core.retrieval.namespaces import RetrievalNamespaceRegistry
from app.core.retrieval.route_registry import DEFAULT_ROUTE_REGISTRY
from app.domain.immigration.categories import GOVUK_TOPICS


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
        self.query_planning_agent = QueryPlanningAgent(llm_service=self.llm_service)

    @trace_node("query_understanding")
    async def __call__(self, state: AgentV2GraphState) -> dict:
        original_question = state["question"]
        retrieval_question = retrieval_question_text(original_question)
        contextualization = contextualize_follow_up_question(
            retrieval_question,
            state.get("conversation_memory"),
        )
        planning_question = contextualization.question
        query_plan = self._build_query_plan(planning_question)
        reflection = state.get("retrieval_reflection_decision")
        is_route_retry = state.get("route_retry_count", 0) > 0 and reflection is not None
        diagnostic_evidence = self._diagnostic_evidence(state) if is_route_retry else []
        planning = await self.query_planning_agent.plan(
            question=planning_question,
            previous_route=state.get("previous_route") if is_route_retry else None,
            reflection_feedback=state.get("retrieval_reflection_feedback") if is_route_retry else None,
            validated_suggested_route=(reflection.suggested_route if is_route_retry else None),
            diagnostic_evidence=diagnostic_evidence,
        )
        retrieval_override = self._policy_retrieval_override(planning_question)
        rewrite = {
            "rewritten_queries": [
                retrieval_override["query"]
                if retrieval_override is not None
                else planning.decision.rewritten_query
            ],
            "must_keep_terms": [],
            "avoid_terms": [],
            "source": planning.source,
        }
        query_plan = replace(
            query_plan,
            category=(
                retrieval_override["namespace"]
                if retrieval_override is not None
                else planning.decision.route
            ),
            route_namespace=(
                retrieval_override["namespace"]
                if retrieval_override is not None
                else planning.decision.route
            ),
            route_id=(
                retrieval_override["route_id"]
                if retrieval_override is not None
                else query_plan.route_id
            ),
            facts={
                **query_plan.facts,
                "rewrite_mode": planning.rewrite_mode,
                "rewrite_reason": planning.rewrite_reason,
                "policy_retrieval_override": retrieval_override is not None,
            },
            decision_source=(
                "policy"
                if retrieval_override is not None
                else "model"
                if planning.source == "model"
                else "taxonomy"
            ),
        )
        query_plan = self._with_rewrite_plan(
            query_plan=query_plan,
            rewritten_queries=rewrite["rewritten_queries"],
            must_keep_terms=rewrite["must_keep_terms"],
            avoid_terms=rewrite["avoid_terms"],
            rewrite_source=rewrite["source"],
        )
        retrieval_plan = self._build_retrieval_plan(
            question=planning_question,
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
            "retrieval_phase": "route_retry_scoped" if is_route_retry else "primary",
            "messages": [
                HumanMessage(content=state["question"], id="current-user-question"),
                *[
                    final_content_message(message, name="query_planning_agent")
                    for message in planning.model_messages
                ],
            ],
            "agent_io": [
                AgentIORecord(
                    agent="query_planning_agent",
                    input={
                        "phase": "simple_retrieval_planning",
                        "original_query": original_question,
                        "retrieval_query": planning_question,
                        "memory_context_applied": contextualization.applied,
                        "memory_source_message_id": contextualization.source_message_id,
                        "allowed_routes": sorted(GOVUK_TOPICS),
                        "rewrite_mode": planning.rewrite_mode,
                        "rewrite_reason": planning.rewrite_reason,
                        "previous_route": state.get("previous_route") if is_route_retry else None,
                        "reflection_feedback": (
                            state.get("retrieval_reflection_feedback") if is_route_retry else None
                        ),
                        "validated_suggested_route": (
                            reflection.suggested_route if is_route_retry else None
                        ),
                        "diagnostic_evidence": diagnostic_evidence,
                    },
                    output={
                        "route": query_plan.category or "what-you-need-to-do",
                        "rewritten_query": (
                            retrieval_plan.semantic_queries[0]
                            if retrieval_plan.semantic_queries
                            else state["question"]
                        ),
                        "decision_source": planning.source,
                        "route_source": planning.route_source,
                        "rewrite_source": planning.rewrite_source,
                        "llm_call_count": planning.llm_call_count,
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
        policy_override = bool(query_plan.facts.get("policy_retrieval_override"))
        semantic_queries = self._dedupe_queries(
            rewritten_queries if policy_override else [*rewritten_queries, question]
        )
        return RetrievalPlan(
            primary_namespace=query_plan.category,
            route_id=query_plan.route_id,
            semantic_queries=semantic_queries,
            lexical_queries=(semantic_queries if policy_override else [question]),
            targets=[],
            section_targets=[],
            retrieval_profile=self.retrieval_profile_policy.select(query_plan=query_plan, retry=retry),
            fallback_used=False,
            allow_global_fallback=query_plan.category is not None and not retry,
            fallback_reason=None,
        )

    def _diagnostic_evidence(self, state: AgentV2GraphState) -> list[dict]:
        decision = state.get("retrieval_reflection_decision")
        allowed_ids = set(decision.diagnostic_evidence_ids if decision is not None else [])
        return [
            {
                "evidence_id": item.chunk_id,
                "topic": item.topic_slug or item.category,
                "title": item.title,
                "section": item.section_title,
                "url": item.url,
            }
            for item in state["bundle"].candidates[:5]
            if not allowed_ids or item.chunk_id in allowed_ids
        ]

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

    def _policy_retrieval_override(self, question: str) -> dict[str, str | None] | None:
        normalized = question.lower()
        if ("child student" in normalized or "child study visa" in normalized) and any(
            term in normalized for term in ("age", "youngest", "oldest")
        ):
            return {
                "query": "Child Student visa Overview apply between years old independent school eligibility",
                "namespace": "student-visas",
                "route_id": "child-study-visa",
            }
        if "asylum" in normalized and any(
            term in normalized for term in ("further submission", "further-submission", "new evidence")
        ):
            return {
                "query": "Submit new evidence to support refused asylum claim further submission outside the UK",
                "namespace": "asylum",
                "route_id": None,
            }
        if "family permit" in normalized and any(term in normalized for term in ("work", "study")):
            return {
                "query": "EU Settlement Scheme family permit after you get permit work or study in the UK",
                "namespace": "eu-eea-swiss",
                "route_id": "family-permit",
            }
        if any(term in normalized for term in ("fiancé", "fiance", "fiancée", "fiancee")) and any(
            term in normalized for term in ("marry", "marriage", "civil partnership")
        ):
            return {
                "query": "UK family visa apply as a fiancé fiancée proposed civil partner requirements marry after arrival",
                "namespace": "family-visas",
                "route_id": "uk-family-visa",
            }
        return None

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
