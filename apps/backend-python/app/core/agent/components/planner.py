"""Planning component for Policy Evidence Agent."""

from app.core.agent.components.router import AgentRoute, AgentRouter
from app.core.agent.components.state import AgentWorkingState


class PolicyTaskPlanner:
    """Plans route, intent, facts, missing facts, and initial tool choice."""

    def __init__(self, router: AgentRouter | None = None):
        self.router = router or AgentRouter()

    def plan(self, state: AgentWorkingState) -> AgentRoute:
        return self.router.route(
            question=state.question,
            category=state.category,
            known_facts=state.known_facts,
            prior_intent=state.prior_intent,
        )
