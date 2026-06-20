"""Compatibility alias for the canonical critic graph node."""

from app.core.agent_v2.graph.nodes.critic import CriticNode


class CriticAgent(CriticNode):
    pass
