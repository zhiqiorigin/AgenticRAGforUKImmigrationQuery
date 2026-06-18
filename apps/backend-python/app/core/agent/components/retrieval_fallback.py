"""Retrieval fallback policy for Agentic RAG namespace retries."""

from dataclasses import dataclass
from typing import Any

from sqlalchemy.orm import Session

from app.core.agent.components.router import AgentRoute
from app.core.agent.reflection.evidence import LOW_EVIDENCE_SCORE_THRESHOLD
from app.core.retrieval.route_support import RouteEvidenceMatcher
from app.schemas.chat import RAGQueryResponse


@dataclass(frozen=True)
class RetrievalRequest:
    db: Session
    question: str
    top_k: int
    knowledge_base_id: str | None
    system_prompt: str | None


class RetrievalFallbackPolicy:
    """Chooses namespace fallbacks when primary Agentic retrieval is weak."""

    def __init__(self, *, route_matcher: RouteEvidenceMatcher | None = None):
        self.route_matcher = route_matcher or RouteEvidenceMatcher()

    async def best_response(
        self,
        *,
        rag_service: Any,
        request: RetrievalRequest,
        route: AgentRoute,
        primary_response: RAGQueryResponse,
    ) -> RAGQueryResponse:
        if not self.should_retry(response=primary_response, route=route):
            return primary_response

        best_response = await self._best_alternate_namespace_response(
            rag_service=rag_service,
            request=request,
            route=route,
            current_response=primary_response,
        )
        if not self.should_retry(response=best_response, route=route):
            return best_response

        global_response = await rag_service.query(
            db=request.db,
            question=request.question,
            top_k=request.top_k,
            knowledge_base_id=request.knowledge_base_id,
            category=None,
            namespace=None,
            system_prompt=request.system_prompt,
        )
        if self.is_better_response(
            response=best_response,
            candidate=global_response,
            route=route,
            question=request.question,
        ):
            return global_response
        return best_response

    async def _best_alternate_namespace_response(
        self,
        *,
        rag_service: Any,
        request: RetrievalRequest,
        route: AgentRoute,
        current_response: RAGQueryResponse,
    ) -> RAGQueryResponse:
        best_response = current_response
        for category, namespace in zip(route.alternate_categories, route.alternate_namespaces):
            alternate_response = await rag_service.query(
                db=request.db,
                question=request.question,
                top_k=request.top_k,
                knowledge_base_id=request.knowledge_base_id,
                category=category,
                namespace=namespace,
                system_prompt=request.system_prompt,
            )
            if self.is_better_response(response=best_response, candidate=alternate_response, route=route, question=request.question):
                best_response = alternate_response
        return best_response

    def should_retry(self, *, response: RAGQueryResponse, route: AgentRoute) -> bool:
        if not route.selected_namespace:
            return False
        return (
            not response.citations
            or self.has_low_evidence(response)
            or self.answer_admits_insufficient_evidence(response.answer)
            or self.has_route_mismatch(response=response, route=route)
        )

    def is_better_response(
        self,
        *,
        response: RAGQueryResponse,
        candidate: RAGQueryResponse,
        route: AgentRoute,
        question: str,
    ) -> bool:
        if not candidate.citations:
            return False
        candidate_supports_route = self.route_matcher.supports_route(
            category=route.category,
            question=question,
            evidence=candidate.citations,
        )
        if not candidate_supports_route:
            return False
        if not response.citations:
            return True
        response_supports_route = self.route_matcher.supports_route(
            category=route.category,
            question=question,
            evidence=response.citations,
        )
        if not response_supports_route:
            return True
        if self.answer_admits_insufficient_evidence(response.answer) and not self.answer_admits_insufficient_evidence(
            candidate.answer
        ):
            return True
        if self.has_low_evidence(response) and not self.has_low_evidence(candidate):
            return True
        return len(candidate.citations) > len(response.citations)

    def has_low_evidence(self, response: RAGQueryResponse) -> bool:
        if not response.citations:
            return False
        return max(citation.score for citation in response.citations) < LOW_EVIDENCE_SCORE_THRESHOLD

    def has_route_mismatch(self, *, response: RAGQueryResponse, route: AgentRoute) -> bool:
        if not response.citations:
            return False
        return self.route_matcher.has_adjacent_only(
            category=route.category,
            question=response.question,
            evidence=response.citations,
        )

    def answer_admits_insufficient_evidence(self, answer: str) -> bool:
        normalized = answer.lower()
        return any(
            phrase in normalized
            for phrase in [
                "could not find enough relevant gov.uk evidence",
                "available gov.uk evidence is not enough",
                "not enough relevant gov.uk evidence",
                "not enough to answer reliably",
                "no gov.uk context or evidence",
                "available gov.uk evidence does not cover",
                "no information on uk visas",
            ]
        )
