from langchain_core.tools import BaseTool

from app.core.agent_v2.tools.retrieval import route_search, same_page_expand, section_lookup
from app.core.agent_v2.tools.rules import fee_rule_lookup


AGENT_V2_TOOLS: list[BaseTool] = [route_search, section_lookup, same_page_expand, fee_rule_lookup]
AGENT_V2_TOOL_BY_NAME = {tool.name: tool for tool in AGENT_V2_TOOLS}
