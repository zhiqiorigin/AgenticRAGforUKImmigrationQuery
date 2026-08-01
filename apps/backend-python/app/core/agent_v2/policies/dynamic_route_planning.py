from __future__ import annotations

from dataclasses import dataclass

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.tools import tool
from pydantic import BaseModel, Field

from app.core.agent_v2.prompts.query_understanding import (
    QUERY_UNDERSTANDING_SYSTEM_PROMPT,
    build_query_understanding_prompt,
)
from app.core.llm.service import LLMService
from app.core.retrieval.namespaces import RetrievalNamespaceRegistry
from app.domain.immigration.categories import GOVUK_TOPICS


class RouteSelectionInput(BaseModel):
    topic_slug: str | None = Field(
        default=None,
        description="One of the supplied GOV.UK Visas and immigration topic slugs.",
    )
    retrieval_namespace: str | None = Field(
        default=None,
        description="One of the supplied physical retrieval namespaces, normally the same as the topic slug.",
    )
    category: str | None = Field(default=None)
    namespace: str | None = Field(default=None)
    confidence: str = Field(default="low", description="One of high, medium, low")
    requires_clarification: bool = False
    clarification_question: str | None = None


@tool(args_schema=RouteSelectionInput)
def select_retrieval_route(
    topic_slug: str | None = None,
    retrieval_namespace: str | None = None,
    category: str | None = None,
    namespace: str | None = None,
    confidence: str = "low",
    requires_clarification: bool = False,
    clarification_question: str | None = None,
) -> dict:
    """Return a bounded UK immigration route-selection decision."""

    return {
        "topic_slug": topic_slug,
        "retrieval_namespace": retrieval_namespace,
        "category": category,
        "namespace": namespace,
        "confidence": confidence,
        "requires_clarification": requires_clarification,
        "clarification_question": clarification_question,
    }


@dataclass(frozen=True)
class DynamicRouteDecision:
    # Backward-compatible storage field. Semantically this is a GOV.UK topic slug.
    category: str | None
    # Backward-compatible storage field. Semantically this is a retrieval namespace.
    namespace: str | None
    confidence: str
    requires_clarification: bool
    clarification_question: str | None = None

    @property
    def topic_slug(self) -> str | None:
        return self.category

    @property
    def retrieval_namespace(self) -> str | None:
        return self.namespace


class DynamicRoutePlanner:
    def __init__(self, *, llm_service: LLMService, namespace_registry: RetrievalNamespaceRegistry):
        self.llm_service = llm_service
        self.namespace_registry = namespace_registry

    async def plan(self, *, question: str) -> DynamicRouteDecision:
        response = await self.llm_service.ainvoke(
            [
                SystemMessage(content=QUERY_UNDERSTANDING_SYSTEM_PROMPT),
                HumanMessage(
                    content=build_query_understanding_prompt(
                        question=question,
                        topic_slugs=sorted(GOVUK_TOPICS),
                        retrieval_namespaces=sorted(self.namespace_registry.known_namespaces),
                    )
                ),
            ],
            tools=[select_retrieval_route],
            tool_choice=select_retrieval_route.name,
        )
        call = next(
            (item for item in response.tool_calls if item.get("name") == select_retrieval_route.name),
            None,
        )
        args = dict(call.get("args") or {}) if call else {}
        topic_slug = args.get("topic_slug") or args.get("category")
        topic_slug = topic_slug if topic_slug in GOVUK_TOPICS else None
        namespace = self.namespace_registry.normalize(args.get("retrieval_namespace") or args.get("namespace"))
        confidence = str(args.get("confidence") or "low").lower()
        confidence = confidence if confidence in {"high", "medium", "low"} else "low"
        requires_clarification = bool(args.get("requires_clarification"))
        if topic_slug is None:
            requires_clarification = True
            confidence = "low"
        return DynamicRouteDecision(
            category=topic_slug,
            namespace=namespace,
            confidence=confidence,
            requires_clarification=requires_clarification,
            clarification_question=args.get("clarification_question"),
        )
