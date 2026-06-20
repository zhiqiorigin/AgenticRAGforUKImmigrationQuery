from __future__ import annotations

import re
from typing import Any, Literal

from app.core.retrieval.route_support import RouteEvidenceMatcher
EvidenceSupportStatus = Literal["supported", "adjacent", "conflicting", "irrelevant"]


class RouteIntentSupportRegistry:
    """Single retrieval-owned classifier for route and answer-point support."""

    def __init__(self, matcher: RouteEvidenceMatcher | None = None):
        self.matcher = matcher or RouteEvidenceMatcher()

    def classify(
        self,
        *,
        category: str | None,
        question: str,
        answer_point: str,
        citation: Any,
    ) -> EvidenceSupportStatus:
        evidence = [citation]
        if self.matcher.has_adjacent_only(category=category, question=question, evidence=evidence):
            return "adjacent"
        profile = self.matcher.matching_profile(category=category, question=question)
        if profile and not self.matcher.supports_route(category=category, question=question, evidence=evidence):
            return "irrelevant"
        if self._impossible_question_without_matching_evidence(question=question, citation=citation):
            return "irrelevant"
        target_terms = self._terms(f"{question} {answer_point}")
        evidence_terms = self._terms(self._citation_text(citation))
        return "supported" if target_terms & evidence_terms else "irrelevant"

    def _impossible_question_without_matching_evidence(self, *, question: str, citation: Any) -> bool:
        markers = {"mars", "moon", "planet", "interplanetary"}
        question_markers = markers & self._terms(question)
        return bool(question_markers and not question_markers & self._terms(self._citation_text(citation)))

    def _citation_text(self, citation: Any) -> str:
        return " ".join(
            item
            for item in [
                getattr(citation, "title", ""),
                getattr(citation, "section_title", ""),
                getattr(citation, "snippet", ""),
                getattr(citation, "content", ""),
                getattr(citation, "category", ""),
                getattr(citation, "topic_name", ""),
                getattr(citation, "topic_slug", ""),
                getattr(citation, "url", ""),
                " ".join(getattr(citation, "category_path", []) or []),
                " ".join(getattr(citation, "section_path", []) or []),
            ]
            if item
        )

    def _terms(self, value: str) -> set[str]:
        stopwords = {
            "about", "answer", "apply", "direct", "does", "from", "need", "requested",
            "requirement", "the", "user", "visa", "what", "when", "with", "your",
        }
        return {
            token
            for token in re.findall(r"[a-z0-9]+", value.lower())
            if len(token) >= 3 and token not in stopwords
        }
