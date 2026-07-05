from dataclasses import dataclass, field
from typing import Any, Literal


AgentName = Literal["query_understanding", "evidence_answer", "critic"]


@dataclass(frozen=True)
class AgentIORecord:
    agent: AgentName
    input: dict[str, Any] = field(default_factory=dict)
    output: dict[str, Any] = field(default_factory=dict)
    tool_requests: list[dict[str, Any]] = field(default_factory=list)

    def to_trace(self) -> dict[str, Any]:
        return {
            "agent": self.agent,
            "input": self.input,
            "output": self.output,
            "tool_requests": self.tool_requests,
        }
