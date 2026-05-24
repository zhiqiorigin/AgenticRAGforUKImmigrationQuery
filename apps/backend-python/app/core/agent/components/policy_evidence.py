"""Policy Evidence Agent boundary for the thesis-stage Agentic RAG flow."""

from app.core.agent.components.planner import PolicyTaskPlanner
from app.core.agent.components.router import AgentRoute
from app.core.agent.components.state import AgentWorkingState
from app.core.agent.components.tool_policy import AgentToolPolicy


class PolicyEvidenceAgent:
    """Owns the deterministic policy-evidence preparation steps.

    In the current compatibility slice, `AgentService` still performs API
    orchestration and tool execution. This class defines the code boundary that
    Stage 02 is moving toward:

    - build or receive the working state assembled from request and memory;
    - plan route, intent, extracted facts, and missing facts through
      `PolicyTaskPlanner`;
    - isolate selected-tool policy through `AgentToolPolicy`;
    - leave answer generation, evidence packaging, and reflection as explicit
      downstream boundaries instead of embedding them inside routing.
    """

    def __init__(
        self,
        planner: PolicyTaskPlanner | None = None,
        tool_policy: AgentToolPolicy | None = None,
    ):
        self.planner = planner or PolicyTaskPlanner()
        self.tool_policy = tool_policy or AgentToolPolicy()

    def plan(self, state: AgentWorkingState) -> AgentRoute:
        return self.planner.plan(state)

    def select_tool(self, route: AgentRoute) -> str:
        return self.tool_policy.selected_tool(route)
