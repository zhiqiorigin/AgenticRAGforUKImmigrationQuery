from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy.orm import Session

from app.core.agent_v2.contracts import (
    EvidencePack,
    QueryPlan,
    RetrievalBundle,
    RetrievalPass,
    RetrievalPlan,
)
from app.core.agent_v2.tools.rule_tools import AgentV2RuleTools
from app.core.agent_v2.tools.schemas import ToolExecutionResult
from app.core.agent_v2.tools.search_tools import AgentV2SearchTools


@dataclass(frozen=True)
class AgenticRetrievalResult:
    """Standalone retrieval output that can feed generation or evaluation."""

    query_plan: QueryPlan
    retrieval_plan: RetrievalPlan
    bundle: RetrievalBundle
    evidence_pack: EvidencePack
    retrieval_passes: list[RetrievalPass]
    tool_results: list[ToolExecutionResult]
    retry_count: int = 0


@dataclass(frozen=True)
class RetrievalPassResult:
    bundle: RetrievalBundle
    retrieval_pass: RetrievalPass
    tool_results: list[ToolExecutionResult]


class AgenticRetrievalRuntime:
    """Execute one policy-approved retrieval pass."""

    def __init__(self, *, search_tools: AgentV2SearchTools, rule_tools: AgentV2RuleTools):
        self.search_tools = search_tools
        self.rule_tools = rule_tools

    async def run_pass(
        self,
        *,
        db: Session,
        question: str,
        top_k: int,
        knowledge_base_id: str | None,
        query_plan: QueryPlan,
        retrieval_plan: RetrievalPlan,
        tool_queue: list[dict],
        pass_id: str,
        started_reason: str,
    ) -> RetrievalPassResult:
        tool_results = [
            await self.execute_tool(
                db=db,
                tool_call=tool_call,
                top_k=top_k,
                knowledge_base_id=knowledge_base_id,
                query_plan=query_plan,
                retrieval_plan=retrieval_plan,
                pass_id=pass_id,
                index=index,
            )
            for index, tool_call in enumerate(tool_queue, start=1)
        ]
        bundle = self.bundle(
            query_plan=query_plan,
            retrieval_plan=retrieval_plan,
            tool_results=tool_results,
            pass_id=pass_id,
        )
        retrieval_pass = RetrievalPass(
            pass_id=pass_id,
            query=(retrieval_plan.semantic_queries or [question])[0],
            route=retrieval_plan.primary_namespace,
            section_targets=retrieval_plan.section_targets,
            candidates=bundle.candidates,
            citations=bundle.citations,
            tool_calls=bundle.tool_calls,
            started_reason=started_reason,
            failure_reason=pass_failure_reason(retrieval_plan, bundle),
        )
        return RetrievalPassResult(bundle=bundle, retrieval_pass=retrieval_pass, tool_results=tool_results)

    async def execute_tool(
        self,
        *,
        db: Session,
        tool_call: dict,
        top_k: int,
        knowledge_base_id: str | None,
        query_plan: QueryPlan,
        retrieval_plan: RetrievalPlan,
        pass_id: str,
        index: int,
    ) -> ToolExecutionResult:
        name = tool_call.get("name")
        args = dict(tool_call.get("args") or {})
        tool_call_id = f"{pass_id}-{index}-{name or 'unknown'}"
        if name == "fee_rule_lookup":
            evidence, trace = self.rule_tools.fee_rule_lookup(
                category=query_plan.category,
                intent=query_plan.intent,
                facts=query_plan.facts,
            )
            return ToolExecutionResult(
                citations=[evidence.citation] if evidence else [],
                rule_evidence=evidence,
                trace=trace,
                tool_call_id=tool_call_id,
                pass_id=pass_id,
            )
        if name == "route_search":
            candidates, citations, trace = await self.search_tools.route_search(
                db=db,
                query=args["query"],
                top_k=top_k,
                knowledge_base_id=knowledge_base_id,
                namespace=args.get("namespace"),
                route_id=args.get("route_id"),
                allow_global_fallback=retrieval_plan.allow_global_fallback,
                retrieval_profile=retrieval_plan.retrieval_profile,
            )
            return ToolExecutionResult(candidates, citations, None, trace, tool_call_id, pass_id)
        if name == "section_lookup":
            candidates, citations, trace = await self.search_tools.section_lookup(
                db=db,
                query=args["query"],
                top_k=top_k,
                knowledge_base_id=knowledge_base_id,
                namespace=args["namespace"],
                route_id=args.get("route_id"),
                section=args.get("section"),
                retrieval_profile=retrieval_plan.retrieval_profile,
            )
            return ToolExecutionResult(candidates, citations, None, trace, tool_call_id, pass_id)
        return ToolExecutionResult(tool_call_id=tool_call_id, pass_id=pass_id)

    def bundle(
        self,
        *,
        query_plan: QueryPlan,
        retrieval_plan: RetrievalPlan,
        tool_results: list[ToolExecutionResult],
        pass_id: str,
    ) -> RetrievalBundle:
        results = []
        citations = []
        traces = []
        rule_evidence = None
        for result in tool_results:
            results.extend(result.candidates)
            citations.extend(result.citations)
            if result.trace:
                traces.append(result.trace)
            if result.rule_evidence:
                rule_evidence = result.rule_evidence
        fused_results = self.search_tools.fuse_results(results)
        return RetrievalBundle(
            query_plan=query_plan,
            retrieval_plan=retrieval_plan,
            candidates=fused_results,
            citations=self.search_tools.citations_for_results(results=fused_results, citations=citations),
            rule_evidence=rule_evidence,
            tool_calls=traces,
            active_pass_id=pass_id,
        )


def pass_failure_reason(retrieval_plan: RetrievalPlan, bundle: RetrievalBundle) -> str | None:
    if retrieval_plan.primary_namespace is None:
        return "namespace_mismatch"
    if not bundle.candidates and bundle.rule_evidence is None:
        return "no_candidate"
    return None
