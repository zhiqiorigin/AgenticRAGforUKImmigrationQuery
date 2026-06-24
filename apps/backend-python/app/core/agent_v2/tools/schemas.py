import json
from dataclasses import dataclass, field

from langchain.tools import ToolRuntime
from langchain_core.messages import ToolMessage
from langgraph.types import Command
from pydantic import BaseModel, Field

from app.core.agent_v2.contracts import RuleEvidence
from app.core.agent_v2.runtime.tracing import ToolCallTrace
from app.core.retrieval.service import RetrievalResult
from app.schemas.citation import Citation


class SearchToolInput(BaseModel):
    query: str = Field(description="A concise search query for relevant GOV.UK guidance.")
    namespace: str | None = Field(
        default=None,
        description="The UK immigration route namespace supplied by the retrieval plan.",
    )
    route_id: str | None = Field(
        default=None,
        pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$",
        description="Canonical GOV.UK route or category identity approved by the retrieval plan.",
    )


class SectionLookupInput(SearchToolInput):
    section: str | None = Field(default=None, description="A policy-approved GOV.UK section family.")


class SamePageExpandInput(BaseModel):
    source_id: str = Field(description="A chunk ID already accepted from the active retrieval pass.")
    direction: str = Field(default="both", pattern="^(before|after|both)$")


@dataclass
class ToolExecutionResult:
    candidates: list[RetrievalResult] = field(default_factory=list)
    citations: list[Citation] = field(default_factory=list)
    rule_evidence: RuleEvidence | None = None
    trace: ToolCallTrace | None = None
    tool_call_id: str | None = None
    pass_id: str = "initial"

    def message_content(self) -> str:
        return json.dumps(
            {
                "tool": self.trace.tool if self.trace else None,
                "result_count": self.trace.result_count if self.trace else 0,
                "namespace": self.trace.namespace if self.trace else None,
                "rule_id": self.rule_evidence.rule_id if self.rule_evidence else None,
                "citation_ids": [citation.source_id for citation in self.citations],
            }
        )


def tool_result_command(
    result: ToolExecutionResult,
    runtime: ToolRuntime[object, dict],
) -> Command:
    result.tool_call_id = runtime.tool_call_id
    result.pass_id = runtime.state.get("active_pass_id", "initial")
    return Command(
        update={
            "tool_results": [result],
            "messages": [
                ToolMessage(
                    content=result.message_content(),
                    tool_call_id=runtime.tool_call_id or "missing-tool-call-id",
                )
            ],
        }
    )
