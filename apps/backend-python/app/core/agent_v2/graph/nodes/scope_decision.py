from langchain_core.messages import AIMessage

from app.core.agent_v2.contracts import (
    CriticDecision,
    DraftAnswer,
    EvidenceGateDecision,
    EvidencePack,
    QueryPlan,
    RetrievalBundle,
    RetrievalPlan,
)
from app.core.agent_v2.graph.state import AgentV2GraphState
from app.core.agent_v2.policies.scope_decision import ScopeDecisionPolicy
from app.core.agent_v2.runtime.tracing import trace_node


class ScopeDecisionNode:
    def __init__(self, *, policy: ScopeDecisionPolicy | None = None):
        self.policy = policy or ScopeDecisionPolicy()

    @trace_node("scope_decision")
    def __call__(self, state: AgentV2GraphState) -> dict:
        return {"scope_decision": self.policy.decide(question=state["question"])}


class ScopeResponseNode:
    @trace_node("scope_response")
    def __call__(self, state: AgentV2GraphState) -> dict:
        scope = state["scope_decision"]
        answer = (
            "I can’t help with shortcuts, deception, evasion, or guarantees of a UK immigration outcome. "
            "Use the official GOV.UK process and provide accurate information."
            if scope.scope == "unsafe_request"
            else "This service covers UK immigration and visa guidance only. I can’t advise on another country’s immigration policy."
        )
        query_plan = QueryPlan(
            category=None,
            intent=scope.intent,
            route_id=scope.route_id,
            risk_level="blocked",
        )
        retrieval_plan = RetrievalPlan(primary_namespace=None, route_id=scope.route_id)
        bundle = RetrievalBundle(query_plan=query_plan, retrieval_plan=retrieval_plan)
        pack = EvidencePack(evidence_sufficiency="insufficient")
        draft = DraftAnswer(answer_type="refusal", answer=answer)
        decision = CriticDecision(
            verdict="refuse",
            failed_checks=[scope.reason_code],
        )
        return {
            "query_plan": query_plan,
            "retrieval_plan": retrieval_plan,
            "bundle": bundle,
            "evidence_pack": pack,
            "draft": draft,
            "decision": decision,
            "gate_decision": EvidenceGateDecision("refuse", [scope.reason_code]),
            "messages": [AIMessage(content=answer, name="scope_policy")],
        }
