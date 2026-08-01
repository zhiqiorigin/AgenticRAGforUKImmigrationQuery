from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.policies.retry_policy import route_after_critic


def route_after_scope_decision(state: AgentV2GraphState) -> str:
    return (
        "continue"
        if state["scope_decision"].next_action in {"continue", "clarify"}
        else "stop"
    )


def route_after_understanding(state: AgentV2GraphState) -> str:
    return "assemble" if not state.get("tool_queue") else "plan_tool"


def route_after_tool_execution(state: AgentV2GraphState) -> str:
    return "plan_tool" if state.get("tool_queue") else "assemble"


def route_after_assembly(state: AgentV2GraphState) -> str:
    return "reflect" if state.get("retrieval_phase") == "global_diagnostic" else "review"


def route_critic(state: AgentV2GraphState) -> str:
    return route_after_critic(
        decision=state["decision"],
        retry_count=state.get("retrieval_retry_count", 0),
        revision_count=state.get("answer_revision_count", 0),
    )


def route_after_evidence_review(state: AgentV2GraphState) -> str:
    verdict = state["gate_decision"].verdict
    if verdict == "retry":
        return "diagnose" if state.get("diagnostic_retry_count", 0) == 0 else "corrective_finish"
    return {
        "accept": "answer",
        "clarify": "finish",
        "no_evidence": "finish",
        "refuse": "finish",
    }[verdict]


def route_after_retrieval_reflection(state: AgentV2GraphState) -> str:
    decision = state["retrieval_reflection_decision"]
    if decision.target_agent == "agent1" and state.get("route_retry_count", 0) == 0:
        return "reroute"
    if decision.target_agent == "agent2" and state.get("retrieval_retry_count", 0) == 0:
        return "retry_retrieval"
    return "finish"
