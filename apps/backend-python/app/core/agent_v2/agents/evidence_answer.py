"""Compatibility aliases for the canonical evidence-answer graph node."""

from app.core.agent_v2.graph.nodes.evidence_answer import EvidenceAnswerNode, NO_EVIDENCE_ANSWER


class EvidenceAnswerAgent(EvidenceAnswerNode):
    pass


__all__ = ["EvidenceAnswerAgent", "NO_EVIDENCE_ANSWER"]
