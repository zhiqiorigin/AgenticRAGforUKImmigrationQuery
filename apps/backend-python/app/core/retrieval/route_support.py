"""Route-level evidence support checks for retrieval fallback decisions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Protocol


class EvidenceLike(Protocol):
    title: str
    url: str
    category: str | None
    topic_name: str | None
    topic_slug: str | None
    category_path: list[str]
    section_path: list[str]
    section_title: str | None


@dataclass(frozen=True)
class RouteSupportProfile:
    category: str
    question_markers: tuple[str, ...]
    support_markers: tuple[str, ...]
    adjacent_markers: tuple[str, ...] = ()


class RouteEvidenceMatcher:
    """Conservative route support matcher for high-risk retrieval fallbacks."""

    _profiles = (
        RouteSupportProfile(
            category="ukrainian-nationals",
            question_markers=("homes for ukraine", "ukrainian", "ukraine scheme"),
            support_markers=(
                "homes for ukraine",
                "ukraine sponsorship scheme",
                "apply for a visa under the ukraine sponsorship scheme",
                "ukrainian",
            ),
            adjacent_markers=("creative worker", "certificate of sponsorship", "eu settlement scheme family permit"),
        ),
        RouteSupportProfile(
            category="immigration-appeals",
            question_markers=("appeal", "refused", "refusal", "decision letter"),
            support_markers=("appeal against a visa or immigration decision", "decision letter"),
            adjacent_markers=("upper tribunal", "first-tier tribunal refuses", "permission to appeal"),
        ),
        RouteSupportProfile(
            category="commonwealth-british-nationals-overseas",
            question_markers=("bno", "bn(o)", "british national overseas", "hong kong"),
            support_markers=("british national (overseas)", "british national overseas", "bno", "hong kong"),
            adjacent_markers=("tb test certificate",),
        ),
        RouteSupportProfile(
            category="what-you-need-to-do",
            question_markers=("right to rent",),
            support_markers=("right to rent", "prove your right to rent"),
            adjacent_markers=("right to work", "employer"),
        ),
        RouteSupportProfile(
            category="arriving-in-the-uk",
            question_markers=("border control", "passport control", "arriving in the uk"),
            support_markers=("border control", "passport", "identity document", "entering the uk"),
            adjacent_markers=("right to work", "student visa"),
        ),
        RouteSupportProfile(
            category="settle-in-the-uk",
            question_markers=("skilled worker", "ilr", "indefinite leave", "settlement"),
            support_markers=(
                "indefinite leave to remain if you have a skilled worker visa",
                "skilled worker",
                "settle permanently",
                "5 years",
            ),
            adjacent_markers=("priority service", "super priority", "faster decision", "eu settlement scheme"),
        ),
        RouteSupportProfile(
            category="work-visas",
            question_markers=("skilled worker", "document", "documents", "certificate of sponsorship"),
            support_markers=(
                "skilled worker visa",
                "certificate of sponsorship reference number",
                "valid passport",
                "job title",
                "occupation code",
            ),
            adjacent_markers=("seasonal worker", "temporary work", "horticulture", "health and care worker"),
        ),
        RouteSupportProfile(
            category="tourist-short-stay-visas",
            question_markers=("standard visitor", "study", "course"),
            support_markers=("standard visitor", "visit to study", "permitted study", "up to 6 months"),
            adjacent_markers=("student visa", "child student", "confirmation of acceptance for studies"),
        ),
        RouteSupportProfile(
            category="asylum",
            question_markers=("claim asylum", "asylum"),
            support_markers=("claim asylum", "screening", "as soon as possible", "unsafe for you to return"),
            adjacent_markers=("cancel your asylum claim", "refused asylum", "get a decision"),
        ),
    )

    def matching_profile(self, *, category: str | None, question: str) -> RouteSupportProfile | None:
        if not category:
            return None
        normalized_question = question.lower()
        for profile in self._profiles:
            if profile.category != category:
                continue
            if any(marker in normalized_question for marker in profile.question_markers):
                return profile
        return None

    def supports_route(
        self,
        *,
        category: str | None,
        question: str,
        evidence: Iterable[EvidenceLike],
    ) -> bool:
        profile = self.matching_profile(category=category, question=question)
        if profile is None:
            return True
        text = self._evidence_text(evidence)
        return any(marker in text for marker in profile.support_markers)

    def has_adjacent_only(
        self,
        *,
        category: str | None,
        question: str,
        evidence: Iterable[EvidenceLike],
    ) -> bool:
        profile = self.matching_profile(category=category, question=question)
        if profile is None:
            return False
        text = self._evidence_text(evidence)
        has_support = any(marker in text for marker in profile.support_markers)
        has_adjacent = any(marker in text for marker in profile.adjacent_markers)
        return has_adjacent and not has_support

    def _evidence_text(self, evidence: Iterable[EvidenceLike]) -> str:
        return " ".join(self._item_text(item) for item in evidence).lower()

    def _item_text(self, item: EvidenceLike) -> str:
        return " ".join(
            part
            for part in [
                item.title,
                item.url,
                item.category or "",
                item.topic_name or "",
                item.topic_slug or "",
                " ".join(item.category_path),
                " ".join(item.section_path),
                item.section_title or "",
                getattr(item, "content", ""),
                getattr(item, "snippet", ""),
            ]
            if part
        )
