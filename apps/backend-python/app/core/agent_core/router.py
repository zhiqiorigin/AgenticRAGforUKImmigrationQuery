from __future__ import annotations

from collections.abc import Callable
from typing import Protocol

from app.core.agent_core.context import ContextEnvelopeV1
from app.core.agent_core.contracts import AgentRoute, RouteDecision


class AgentHandler(Protocol):
    handler_id: str


class WorkflowHandlerRegistry:
    def __init__(self):
        self._handlers: dict[str, AgentHandler] = {}

    def register(self, workflow_id: str, handler: AgentHandler) -> None:
        if workflow_id in self._handlers:
            raise ValueError(f"Duplicate workflow handler: {workflow_id}")
        self._handlers[workflow_id] = handler

    def get(self, workflow_id: str) -> AgentHandler:
        try:
            return self._handlers[workflow_id]
        except KeyError as exc:
            raise ValueError(f"Unknown workflow handler: {workflow_id}") from exc


class RouteAgent:
    """Stable route boundary; specialised workflows can be registered later."""

    def __init__(
        self,
        workflow_rules: list[Callable[[ContextEnvelopeV1], RouteDecision | None]] | None = None,
    ):
        self._workflow_rules = workflow_rules or []

    def decide(self, envelope: ContextEnvelopeV1) -> RouteDecision:
        question = envelope.request.question.strip()
        if not question:
            return RouteDecision(
                route=AgentRoute.CLARIFY,
                handler_id="terminal",
                reason_code="empty_question",
            )
        for rule in self._workflow_rules:
            decision = rule(envelope)
            if decision is not None:
                if decision.route != AgentRoute.WORKFLOW or not decision.workflow_id:
                    raise ValueError("A workflow route rule must identify a workflow")
                return decision
        return RouteDecision(
            route=AgentRoute.BASIC_QA,
            handler_id="basic_qa_react",
            reason_code="default_policy_question",
        )
