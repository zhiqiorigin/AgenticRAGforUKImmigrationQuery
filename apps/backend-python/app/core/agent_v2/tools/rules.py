from langchain.tools import ToolRuntime, tool
from langgraph.types import Command

from app.core.agent_v2.runtime.context import AgentV2RuntimeContext
from app.core.agent_v2.runtime.events import trace_public_tool
from app.schemas.agent_events import PublicAgentTool
from app.core.agent_v2.tools.schemas import ToolExecutionResult, tool_result_command


@tool
@trace_public_tool(PublicAgentTool.FEE_RULE_LOOKUP)
def fee_rule_lookup(runtime: ToolRuntime[AgentV2RuntimeContext, dict]) -> Command:
    """Look up a deterministic supported UK visa fee from graph-state facts."""
    context: AgentV2RuntimeContext = runtime.context
    plan = runtime.state["query_plan"]
    evidence, trace = context.rule_tools.fee_rule_lookup(
        category=plan.category,
        intent=plan.intent,
        facts=plan.facts,
    )
    return tool_result_command(
        ToolExecutionResult(
            citations=[evidence.citation] if evidence else [],
            rule_evidence=evidence,
            trace=trace,
        ),
        runtime,
    )
