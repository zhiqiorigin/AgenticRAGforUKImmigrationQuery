from app.core.agent_v2.contracts import CriticDecision


def route_after_critic(*, decision: CriticDecision, retry_count: int, revision_count: int) -> str:
    if decision.verdict == "revise" and revision_count == 0:
        return "revise"
    return "finish"
