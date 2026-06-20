"""Compatibility alias for the canonical query-understanding graph node."""

from app.core.agent_v2.graph.nodes.query_understanding import QueryUnderstandingNode


class QueryRetrievalAgent(QueryUnderstandingNode):
    pass
