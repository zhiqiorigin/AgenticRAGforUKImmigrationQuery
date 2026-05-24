"""Tool policy component for thesis-stage Agentic RAG."""

from app.core.agent.components.router import AgentRoute


class AgentToolPolicy:
    """Keeps selected-tool decisions isolated from orchestration code."""

    def selected_tool(self, route: AgentRoute) -> str:
        return route.selected_tool
