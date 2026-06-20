from langchain.tools import ToolRuntime, tool
from langgraph.types import Command

from app.core.agent_v2.runtime.context import AgentV2RuntimeContext
from app.core.agent_v2.tools.schemas import SearchToolInput, ToolExecutionResult, tool_result_command


@tool(args_schema=SearchToolInput)
async def hybrid_search(
    query: str,
    namespace: str | None,
    runtime: ToolRuntime[AgentV2RuntimeContext, dict],
) -> Command:
    """Search indexed GOV.UK guidance with hybrid semantic and lexical retrieval."""
    plan = runtime.state["retrieval_plan"]
    allowed = {plan.primary_namespace, *plan.alternate_namespaces} - {None}
    safe_namespace = namespace if namespace in allowed else plan.primary_namespace
    context: AgentV2RuntimeContext = runtime.context
    results, citations, trace = await context.search_tools.hybrid_search(
        db=context.db,
        query=query,
        top_k=context.top_k,
        knowledge_base_id=context.knowledge_base_id,
        namespace=safe_namespace,
    )
    return tool_result_command(
        ToolExecutionResult(candidates=results, citations=citations, trace=trace),
        runtime,
    )


@tool(args_schema=SearchToolInput)
async def govuk_section_lookup(
    query: str,
    namespace: str | None,
    runtime: ToolRuntime[AgentV2RuntimeContext, dict],
) -> Command:
    """Search GOV.UK sections globally after route-scoped evidence is insufficient."""
    context: AgentV2RuntimeContext = runtime.context
    decision = runtime.state.get("decision")
    fallback_reason = "scoped_evidence_insufficient"
    if decision and decision.unsupported_claims:
        fallback_reason = "; ".join(decision.unsupported_claims)
    results, citations, trace = await context.search_tools.govuk_section_lookup(
        db=context.db,
        query=query,
        top_k=context.top_k,
        knowledge_base_id=context.knowledge_base_id,
        namespace=None,
        fallback_reason=fallback_reason,
    )
    return tool_result_command(
        ToolExecutionResult(candidates=results, citations=citations, trace=trace),
        runtime,
    )
