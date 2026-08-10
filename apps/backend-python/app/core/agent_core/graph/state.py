from __future__ import annotations

from typing import TypedDict

from app.core.agent_core.context import ContextEnvelopeV1
from app.core.agent_core.contracts import AgentRunResult, RouteDecision


class AgentCoreGraphState(TypedDict, total=False):
    """Run-local state owned by the production LangGraph orchestration.

    The envelope remains the authoritative context container.  Runtime
    dependencies deliberately stay separate from it so prompt projections and
    checkpoints never serialize database sessions or tool executors.
    """

    envelope: ContextEnvelopeV1
    route: RouteDecision
    result: AgentRunResult
