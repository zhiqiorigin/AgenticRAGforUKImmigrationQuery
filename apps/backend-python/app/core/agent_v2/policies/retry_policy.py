from app.core.agent_v2.contracts import CriticDecision


def route_after_critic(*, decision: CriticDecision, retry_count: int, revision_count: int) -> str:
    if decision.verdict == "retry_retrieval" and retry_count == 0:
        return "retry_retrieval"
    if decision.verdict == "revise_once" and revision_count == 0:
        return "revise_once"
    return "finish"

