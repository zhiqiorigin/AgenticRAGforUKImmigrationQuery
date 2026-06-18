"""High-confidence retrieval hints for standard RAG route queries."""

from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class RAGRouteHint:
    category: str | None = None
    namespace: str | None = None


class RAGRouteHintResolver:
    """Adds light route awareness to standard RAG without using the agent router."""

    _simple_hints: tuple[tuple[tuple[str, ...], RAGRouteHint], ...] = (
        (("global talent",), RAGRouteHint(category="work-visas", namespace="global-talent")),
        (("homes for ukraine", "ukraine sponsorship scheme"), RAGRouteHint(category="ukrainian-nationals")),
        (("right to rent", "prove my right to rent", "prove your right to rent"), RAGRouteHint(category="what-you-need-to-do", namespace="prove-right-to-rent")),
        (("bno", "bn(o)", "british national overseas", "hong kong"), RAGRouteHint(category="commonwealth-british-nationals-overseas", namespace="british-national-overseas-bno-visa")),
        (("claim asylum", "asylum in the uk"), RAGRouteHint(category="asylum", namespace="claim-asylum")),
        (("border control", "passport control", "arriving in the uk"), RAGRouteHint(category="arriving-in-the-uk", namespace="uk-border-control")),
        (("eu settlement scheme", "settled status", "pre-settled"), RAGRouteHint(category="eu-eea-swiss")),
    )

    def resolve(self, question: str) -> RAGRouteHint:
        normalized = f" {question.lower()} "
        if "skilled worker" in normalized and any(
            marker in normalized
            for marker in ["indefinite leave", "settlement", "settle permanently"]
        ) or ("skilled worker" in normalized and re.search(r"\bilr\b", normalized)):
            return RAGRouteHint(category="settle-in-the-uk")
        for markers, hint in self._simple_hints:
            if any(marker in normalized for marker in markers):
                return hint
        return RAGRouteHint()
