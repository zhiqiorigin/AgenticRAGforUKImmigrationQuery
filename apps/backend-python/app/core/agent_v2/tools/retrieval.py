from langchain.tools import ToolRuntime, tool
from langgraph.types import Command

from app.core.agent_v2.runtime.context import AgentV2RuntimeContext
from app.core.agent_v2.runtime.events import trace_public_tool
from app.schemas.agent_events import PublicAgentTool
from app.core.agent_v2.tools.schemas import (
    SearchToolInput,
    SectionLookupInput,
    ToolExecutionResult,
    tool_result_command,
)


@tool(args_schema=SearchToolInput)
@trace_public_tool(PublicAgentTool.ROUTE_SEARCH)
async def route_search(
    query: str,
    namespace: str | None,
    route_id: str | None,
    runtime: ToolRuntime[AgentV2RuntimeContext, dict],
) -> Command:
    """Search indexed GOV.UK guidance with hybrid semantic and lexical retrieval."""
    plan = runtime.state["retrieval_plan"]
    allowed = {plan.primary_namespace, *plan.alternate_namespaces} - {None}
    safe_namespace = namespace if namespace in allowed else plan.primary_namespace
    safe_route_id = route_id if route_id in {None, plan.route_id} else plan.route_id
    context: AgentV2RuntimeContext = runtime.context
    results, citations, trace = await context.search_tools.route_search(
        db=context.db,
        query=query,
        top_k=context.top_k,
        knowledge_base_id=context.knowledge_base_id,
        namespace=safe_namespace,
        route_id=safe_route_id,
        allow_global_fallback=plan.allow_global_fallback,
        retrieval_profile=plan.retrieval_profile,
    )
    return tool_result_command(
        ToolExecutionResult(candidates=results, citations=citations, trace=trace),
        runtime,
    )

@tool(args_schema=SectionLookupInput)
@trace_public_tool(PublicAgentTool.SECTION_LOOKUP)
async def section_lookup(
    query: str,
    namespace: str | None,
    route_id: str | None,
    section: str | None,
    runtime: ToolRuntime[AgentV2RuntimeContext, dict],
) -> Command:
    """Search one allowed section inside the already validated route."""
    context: AgentV2RuntimeContext = runtime.context
    plan = runtime.state["retrieval_plan"]
    allowed_namespace = plan.primary_namespace
    if namespace != allowed_namespace or namespace is None:
        raise ValueError("section_lookup requires the active route namespace")
    if route_id != plan.route_id:
        raise ValueError("section_lookup requires the active canonical route")
    results, citations, trace = await context.search_tools.section_lookup(
        db=context.db,
        query=query,
        top_k=context.top_k,
        knowledge_base_id=context.knowledge_base_id,
        namespace=namespace,
        route_id=route_id,
        section=section,
        retrieval_profile=plan.retrieval_profile,
    )
    return tool_result_command(
        ToolExecutionResult(candidates=results, citations=citations, trace=trace),
        runtime,
    )
