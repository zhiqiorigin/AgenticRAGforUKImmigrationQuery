from __future__ import annotations

from dataclasses import dataclass
import re
from typing import Literal

from app.core.agent_v2.contracts import RouteRewriteDecisionV1
from app.core.retrieval.route_registry import CanonicalRouteRegistry, DEFAULT_ROUTE_REGISTRY


@dataclass(frozen=True)
class QueryPlanningPolicyResult:
    decision: RouteRewriteDecisionV1
    route_overridden: bool = False
    rewrite_rejected: bool = False


RewriteMode = Literal["preserve", "clean_wrapper", "expand", "multi_intent"]


@dataclass(frozen=True)
class RewriteApplicabilityDecision:
    mode: RewriteMode
    reason: str

    @property
    def requires_model(self) -> bool:
        return self.mode in {"expand", "multi_intent"}


class QueryPlanningPolicy:
    """Deterministic guardrails around the model's route/rewrite proposal."""

    def __init__(self, *, route_registry: CanonicalRouteRegistry | None = None):
        self.route_registry = route_registry or DEFAULT_ROUTE_REGISTRY

    def apply(
        self,
        *,
        question: str,
        proposal: RouteRewriteDecisionV1,
    ) -> QueryPlanningPolicyResult:
        route, route_overridden = self.resolve_route(
            question=question,
            proposed_route=proposal.route,
        )
        rewritten_query, rewrite_rejected = self.guard_rewrite(
            question=question,
            route=route,
            proposed_rewrite=proposal.rewritten_query,
        )
        return QueryPlanningPolicyResult(
            decision=RouteRewriteDecisionV1(route=route, rewritten_query=rewritten_query),
            route_overridden=route_overridden,
            rewrite_rejected=rewrite_rejected,
        )

    def resolve_route(
        self,
        *,
        question: str,
        proposed_route: str,
        validated_route: str | None = None,
    ) -> tuple[str, bool]:
        if validated_route is not None:
            return validated_route, proposed_route != validated_route
        original_route = self.route_registry.resolve(question)
        route = original_route.topic_slug if original_route else proposed_route
        return route, route != proposed_route

    def rewrite_applicability(self, question: str) -> RewriteApplicabilityDecision:
        conservative = self.conservative_rewrite(question)
        if _normalize_query(conservative) != _normalize_query(question):
            return RewriteApplicabilityDecision(
                mode="clean_wrapper",
                reason="approved conversational wrapper can be removed deterministically",
            )
        terms = _content_terms(conservative)
        words = _words(conservative)
        task_markers = {
            marker
            for marker in ("apply", "extend", "switch", "prove", "appeal", "transit", "settle", "work", "study", "visit")
            if marker in words
        }
        multi_connector = bool(re.search(r"\b(?:and also|as well as|and then|both)\b", conservative.lower()))
        if multi_connector and len(task_markers) >= 2:
            return RewriteApplicabilityDecision(
                mode="multi_intent",
                reason="question contains multiple explicit immigration tasks",
            )
        if len(terms) <= 4 or _contains_vague_retrieval_language(conservative):
            return RewriteApplicabilityDecision(
                mode="expand",
                reason="question is short or uses vague retrieval language",
            )
        if len(terms) >= 7:
            return RewriteApplicabilityDecision(
                mode="preserve",
                reason="question already names a route and states a retrieval-ready task",
            )
        return RewriteApplicabilityDecision(
            mode="expand",
            reason="limited faithful normalization may improve retrieval",
        )

    def guard_rewrite(
        self,
        *,
        question: str,
        route: str,
        proposed_rewrite: str,
    ) -> tuple[str, bool]:
        original_route = self.route_registry.resolve(question)
        conservative_query = self.conservative_rewrite(question)
        rewritten_query = proposed_rewrite.strip()
        rewritten_route = self.route_registry.resolve(rewritten_query)
        cross_route_injection = bool(
            rewritten_route
            and rewritten_route.topic_slug != route
            and (original_route is None or rewritten_route.route_id != original_route.route_id)
        )
        route_anchor_removed = bool(original_route and rewritten_route is None)
        original_terms = _content_terms(conservative_query)
        rewritten_terms = _content_terms(rewritten_query)
        term_retention = (
            len(original_terms & rewritten_terms) / len(original_terms)
            if original_terms
            else 1.0
        )
        original_word_count = len(_words(conservative_query))
        rewritten_word_count = len(_words(rewritten_query))
        excessive_expansion = rewritten_word_count > max(
            original_word_count + 8,
            round(original_word_count * 1.35),
        )
        retrieval_ready = bool(
            original_route
            and len(original_terms) >= 5
            and not _contains_vague_retrieval_language(conservative_query)
        )
        unnecessary_paraphrase = bool(
            retrieval_ready
            and _normalize_query(rewritten_query) != _normalize_query(conservative_query)
        )
        rewrite_rejected = (
            cross_route_injection
            or route_anchor_removed
            or term_retention < 0.65
            or excessive_expansion
            or unnecessary_paraphrase
        )
        if rewrite_rejected:
            rewritten_query = conservative_query
        return rewritten_query, rewrite_rejected

    @staticmethod
    def conservative_rewrite(question: str) -> str:
        rewritten = question
        wrapper_pattern = re.compile(
            r"^\s*(?:please answer this gov\.uk question:|for uk immigration purposes,\s*i need to know:)\s*",
            flags=re.IGNORECASE,
        )
        while True:
            cleaned = wrapper_pattern.sub("", rewritten)
            if cleaned == rewritten:
                break
            rewritten = cleaned
        return re.sub(r"\s+", " ", rewritten).strip()


_CONTENT_STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "at",
    "can",
    "could",
    "did",
    "do",
    "does",
    "for",
    "how",
    "i",
    "if",
    "in",
    "is",
    "it",
    "me",
    "my",
    "of",
    "on",
    "or",
    "our",
    "should",
    "that",
    "the",
    "this",
    "to",
    "we",
    "what",
    "when",
    "where",
    "why",
    "with",
    "would",
    "you",
    "your",
}


def _content_terms(value: str) -> set[str]:
    return {
        token
        for token in re.findall(r"[a-z0-9]+", value.lower())
        if token not in _CONTENT_STOPWORDS
    }


def _words(value: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", value.lower())


def _normalize_query(value: str) -> str:
    return " ".join(_words(value))


def _contains_vague_retrieval_language(value: str) -> bool:
    terms = set(_words(value))
    return bool(terms & {"anything", "details", "help", "money", "something", "stuff", "things"})
