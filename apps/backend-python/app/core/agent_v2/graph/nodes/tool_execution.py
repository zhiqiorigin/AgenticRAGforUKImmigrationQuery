from langgraph.prebuilt import ToolNode
from langgraph.runtime import Runtime

from app.core.agent_v2.contracts import RetrievalBundle, RetrievalPass
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.runtime.context import AgentV2RuntimeContext
from app.core.agent_v2.tools.registry import AGENT_V2_TOOLS


def build_tool_execution_node() -> ToolNode:
    return ToolNode(AGENT_V2_TOOLS, name="tool_execution", handle_tool_errors=False)


def advance_tool_queue(state: AgentV2GraphState) -> dict:
    return {"tool_queue": state.get("tool_queue", [])[1:]}


def assemble_retrieval_bundle(
    state: AgentV2GraphState,
    runtime: Runtime[AgentV2RuntimeContext],
) -> dict:
    active_pass_id = state.get("active_pass_id", "initial")
    active_results = [
        result for result in state.get("tool_results", []) if result.pass_id == active_pass_id
    ]
    results, citations, traces, rule_evidence = collect_tool_outputs(active_results)

    search_tools = runtime.context.search_tools
    fused_results = search_tools.fuse_results(results)
    bundle = RetrievalBundle(
        query_plan=state["query_plan"],
        retrieval_plan=state["retrieval_plan"],
        candidates=fused_results,
        citations=search_tools.citations_for_results(results=fused_results, citations=citations),
        rule_evidence=rule_evidence,
        tool_calls=traces,
        active_pass_id=active_pass_id,
    )
    retrieval_pass = RetrievalPass(
        pass_id=active_pass_id,
        query=(state["retrieval_plan"].semantic_queries or [state["question"]])[0],
        route=state["retrieval_plan"].primary_namespace,
        section_targets=state["retrieval_plan"].section_targets,
        candidates=bundle.candidates,
        citations=bundle.citations,
        tool_calls=traces,
        started_reason=state["retrieval_plan"].fallback_reason or "initial",
        failure_reason=(
            "namespace_mismatch"
            if state["retrieval_plan"].primary_namespace is None
            else "no_candidate"
            if not bundle.candidates and rule_evidence is None
            else None
        ),
    )
    return {"bundle": bundle, "retrieval_passes": [retrieval_pass]}


def collect_tool_outputs(tool_results) -> tuple[list, list, list, object | None]:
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
    return results, citations, traces, rule_evidence
