from __future__ import annotations

from dataclasses import replace
from typing import Any

from sqlalchemy.orm import Session

from app.core.agent_v2.contracts import (
    EvidenceGap,
    EvidencePack,
    RetrievalBundle,
    RetrievalPlan,
)
from app.core.agent_v2.graph.nodes.query_understanding import QueryUnderstandingNode
from app.core.agent_v2.policies.evidence_review import EvidenceReviewPolicy
from app.core.agent_v2.policies.tool_policy import build_tool_queue
from app.core.agent_v2.retrieval_runtime import AgenticRetrievalResult, AgenticRetrievalRuntime
from app.core.agent_v2.tools.rule_tools import AgentV2RuleTools
from app.core.agent_v2.tools.search_tools import AgentV2SearchTools


class AgenticRetrievalService:
    """Reusable Agentic retrieval pipeline without answer generation.

    This service exposes the retrieval portion of AgentV2 as a composable unit:
    query planning, policy-approved tool execution, evidence review, and one
    scoped retry when evidence is insufficient.
    """

    def __init__(
        self,
        *,
        query_planner: QueryUnderstandingNode | None = None,
        search_tools: AgentV2SearchTools | None = None,
        rule_tools: AgentV2RuleTools | None = None,
        evidence_review: EvidenceReviewPolicy | None = None,
    ):
        self.query_planner = query_planner or QueryUnderstandingNode()
        self.search_tools = search_tools or self.query_planner.search_tools
        self.rule_tools = rule_tools or self.query_planner.rule_tools
        self.evidence_review = evidence_review or EvidenceReviewPolicy()
        self.runtime = AgenticRetrievalRuntime(search_tools=self.search_tools, rule_tools=self.rule_tools)

    async def retrieve(
        self,
        *,
        db: Session,
        question: str,
        top_k: int,
        knowledge_base_id: str | None = None,
        category: str | None = None,
        known_facts: dict[str, Any] | None = None,
        prior_intent: str | None = None,
        enable_retry: bool = True,
    ) -> AgenticRetrievalResult:
        query_plan, retrieval_plan, tool_queue = self.query_planner.plan(
            question=question,
            category=category,
            known_facts=known_facts,
            prior_intent=prior_intent,
            retry=False,
        )
        first_pass = await self.runtime.run_pass(
            db=db,
            question=question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            query_plan=query_plan,
            retrieval_plan=retrieval_plan,
            tool_queue=tool_queue,
            pass_id="initial",
            started_reason="initial",
        )
        pack = self.evidence_review.review(question=question, bundle=first_pass.bundle)
        if not self._should_retry(
            query_plan=query_plan,
            bundle=first_pass.bundle,
            pack=pack,
            enable_retry=enable_retry,
        ):
            return AgenticRetrievalResult(
                query_plan=query_plan,
                retrieval_plan=retrieval_plan,
                bundle=first_pass.bundle,
                evidence_pack=pack,
                retrieval_passes=[first_pass.retrieval_pass],
                tool_results=first_pass.tool_results,
                retry_count=0,
            )

        failure_reason = self._failure_reason(bundle=first_pass.bundle, pack=pack)
        pack = replace(pack, failure_reason=failure_reason)
        gap = self._build_gap(
            question=question,
            bundle=first_pass.bundle,
            uncovered=pack.uncovered_answer_points,
            failure_reason=failure_reason,
        )
        if gap.allowed_route is None:
            return AgenticRetrievalResult(
                query_plan=query_plan,
                retrieval_plan=retrieval_plan,
                bundle=first_pass.bundle,
                evidence_pack=pack,
                retrieval_passes=[first_pass.retrieval_pass],
                tool_results=first_pass.tool_results,
                retry_count=0,
            )

        retry_plan = RetrievalPlan(
            primary_namespace=gap.allowed_route,
            route_id=gap.allowed_route_id or query_plan.route_id,
            semantic_queries=[gap.retry_query],
            lexical_queries=[question],
            section_targets=[gap.missing_section] if gap.missing_section else [],
            retrieval_profile=self.query_planner.retrieval_profile_policy.select(
                query_plan=query_plan,
                retry=True,
            ),
            fallback_used=True,
            allow_global_fallback=False,
            fallback_reason=gap.reason,
        )
        retry_queue = build_tool_queue(
            query_plan=query_plan,
            retrieval_plan=retry_plan,
            retry=True,
            evidence_gap=gap,
        )
        retry_pass = await self.runtime.run_pass(
            db=db,
            question=question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            query_plan=query_plan,
            retrieval_plan=retry_plan,
            tool_queue=retry_queue,
            pass_id="retry-1",
            started_reason=gap.reason,
        )
        retry_pack = self.evidence_review.review(question=question, bundle=retry_pass.bundle)
        return AgenticRetrievalResult(
            query_plan=query_plan,
            retrieval_plan=retry_plan,
            bundle=retry_pass.bundle,
            evidence_pack=retry_pack,
            retrieval_passes=[first_pass.retrieval_pass, retry_pass.retrieval_pass],
            tool_results=[*first_pass.tool_results, *retry_pass.tool_results],
            retry_count=1,
        )

    def _should_retry(
        self,
        *,
        query_plan: QueryPlan,
        bundle: RetrievalBundle,
        pack: EvidencePack,
        enable_retry: bool,
    ) -> bool:
        if not enable_retry or query_plan.requires_clarification:
            return False
        checker = getattr(self.evidence_review, "should_retry_after_review", None)
        if checker is None:
            if pack.matched_rule is not None:
                return False
            return pack.evidence_sufficiency not in {"sufficient", "partial"}
        return checker(bundle=bundle, pack=pack, retry_count=0)

    def _build_gap(
        self,
        *,
        question: str,
        bundle: RetrievalBundle,
        uncovered: list[str],
        failure_reason: str,
    ) -> EvidenceGap:
        plan = bundle.query_plan
        point = next((item for item in plan.answer_points if item.id in uncovered), None)
        if point is None:
            point = plan.answer_points[0] if plan.answer_points else None
        section = point.kind if point and point.kind != "general" else None
        requirement = point.text if point else question
        route = bundle.retrieval_plan.primary_namespace
        route_id = bundle.retrieval_plan.route_id or plan.route_id
        route_label = (route_id or route or "").replace("-", " ")
        retry_query = " ".join(part for part in [route_label, requirement, section] if part)
        return EvidenceGap(
            answer_point_id=point.id if point else None,
            requirement_text=requirement,
            missing_section=section,
            retry_query=retry_query or question,
            allowed_route=route,
            allowed_route_id=route_id,
            reason=f"{failure_reason} after scoped retrieval",
            failure_reason=failure_reason,
        )

    def _failure_reason(self, *, bundle: RetrievalBundle, pack: EvidencePack) -> str:
        if bundle.retrieval_plan.primary_namespace is None:
            return "namespace_mismatch"
        if not bundle.candidates:
            return "no_candidate"
        if not pack.topic_match or (pack.rejected_citations and not pack.accepted_citations):
            return "route_mismatch"
        return "requirement_not_supported"
