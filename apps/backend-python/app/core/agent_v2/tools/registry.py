from langchain_core.tools import BaseTool

from app.core.agent_v2.tools.retrieval import govuk_section_lookup, hybrid_search
from app.core.agent_v2.tools.rules import fee_rule_lookup


AGENT_V2_TOOLS: list[BaseTool] = [hybrid_search, govuk_section_lookup, fee_rule_lookup]
AGENT_V2_TOOL_BY_NAME = {tool.name: tool for tool in AGENT_V2_TOOLS}

