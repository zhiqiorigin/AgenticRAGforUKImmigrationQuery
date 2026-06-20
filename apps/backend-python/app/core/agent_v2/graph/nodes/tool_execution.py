from langgraph.prebuilt import ToolNode
from langgraph.runtime import Runtime

from app.core.agent_v2.contracts import RetrievalBundle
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
    results = []
    citations = []
    traces = []
    rule_evidence = None
    for result in state.get("tool_results", []):
        results.extend(result.candidates)
        citations.extend(result.citations)
        if result.trace:
            traces.append(result.trace)
        if result.rule_evidence:
            rule_evidence = result.rule_evidence

    search_tools = runtime.context.search_tools
    bundle = RetrievalBundle(
        query_plan=state["query_plan"],
        retrieval_plan=state["retrieval_plan"],
        candidates=search_tools.result_deduplicate(results),
        citations=search_tools.citation_deduplicate(citations),
        rule_evidence=rule_evidence,
        tool_calls=traces,
    )
    return {"bundle": bundle}

