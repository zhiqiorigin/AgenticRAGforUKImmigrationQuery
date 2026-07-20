from dataclasses import dataclass
from sqlalchemy.orm import Session

from app.core.agent_v2.tools.rule_tools import AgentV2RuleTools
from app.core.agent_v2.tools.search_tools import AgentV2SearchTools


@dataclass(frozen=True)
class AgentV2RuntimeContext:
    """Request dependencies injected into graph nodes and tools by LangGraph."""

    db: Session | None
    top_k: int
    knowledge_base_id: str | None
    search_tools: AgentV2SearchTools
    rule_tools: AgentV2RuleTools
    user_id: str | None = None
