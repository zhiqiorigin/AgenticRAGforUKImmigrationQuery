from uuid import uuid4

from langchain_core.messages import AIMessage

from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.runtime.tracing import trace_node


class ToolDispatchNode:
    """Convert a policy-approved action into a LangChain tool call without an LLM."""

    @trace_node("tool_dispatch")
    def __call__(self, state: AgentV2GraphState) -> dict:
        request = state["tool_queue"][0]
        call = {
            "name": request["name"],
            "args": request.get("args", {}),
            "id": f"tool-{uuid4()}",
            "type": "tool_call",
        }
        return {"messages": [AIMessage(content="", tool_calls=[call], name="policy_evidence_agent")]}
