import json

from langchain_core.messages import HumanMessage, SystemMessage

from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.tools.registry import AGENT_V2_TOOLS
from app.core.llm.service import LLMService
from app.core.agent_v2.runtime.tracing import trace_node


class ToolPlanningNode:
    def __init__(self, llm_service: LLMService):
        self.llm_service = llm_service

    @trace_node("tool_planning")
    async def __call__(self, state: AgentV2GraphState) -> dict:
        request = state["tool_queue"][0]
        tool_name = request["name"]
        response = await self.llm_service.ainvoke(
            [
                SystemMessage(
                    content=(
                        "You are the UKVisaCompass tool-routing agent. Call exactly the requested tool once. "
                        "Do not answer the user."
                    )
                ),
                HumanMessage(content=f"Required tool call: {json.dumps(request)}"),
            ],
            tools=AGENT_V2_TOOLS,
            tool_choice=tool_name,
        )
        matching_call = next((call for call in response.tool_calls if call.get("name") == tool_name), None)
        if matching_call is None:
            raise RuntimeError(f"Model did not call required tool: {tool_name}")
        normalized_call = {
            "name": tool_name,
            "args": request.get("args", {}),
            "id": matching_call["id"],
            "type": "tool_call",
        }
        return {"messages": [response.model_copy(update={"tool_calls": [normalized_call]})]}
