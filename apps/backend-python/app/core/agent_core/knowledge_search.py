"""Compatibility import for the packaged knowledge-base tool."""

from app.core.agent_core.tools.knowledge_base_search import (
    KnowledgeBaseSearchTool,
    knowledge_base_search_definition,
)

__all__ = ["KnowledgeBaseSearchTool", "knowledge_base_search_definition"]
