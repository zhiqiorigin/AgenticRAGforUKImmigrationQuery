"""Route-level evidence support checks for retrieval fallback decisions."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Protocol

from app.core.retrieval.route_registry import DEFAULT_ROUTE_REGISTRY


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
    route_id: str | None = None


class RouteEvidenceMatcher:
    """Conservative route support matcher for high-risk retrieval fallbacks."""

    _profiles = (
        RouteSupportProfile(
            category="ukrainian-nationals",
            route_id="homes-for-ukraine",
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
            route_id="immigration-asylum-tribunal",
            question_markers=("appeal", "refused", "refusal", "decision letter"),
            support_markers=("appeal against a visa or immigration decision", "decision letter"),
            adjacent_markers=("upper tribunal", "first-tier tribunal refuses", "permission to appeal"),
        ),
        RouteSupportProfile(
            category="immigration-appeals",
            route_id="ask-for-a-visa-administrative-review",
            question_markers=("administrative review",),
            support_markers=("ask for a visa administrative review", "administrative review"),
            adjacent_markers=("appeal against a visa", "tribunal", "eu settlement scheme"),
        ),
        RouteSupportProfile(
            category="commonwealth-british-nationals-overseas",
            route_id="british-national-overseas-bno-visa",
            question_markers=("bno", "bn(o)", "british national overseas", "hong kong"),
            support_markers=("british national (overseas)", "british national overseas", "bno", "hong kong"),
            adjacent_markers=("tb test certificate", "uk ancestry visa"),
        ),
        RouteSupportProfile(
            category="commonwealth-british-nationals-overseas",
            route_id="ancestry-visa",
            question_markers=("uk ancestry", "ancestry visa", "grandparent"),
            support_markers=("uk ancestry visa", "grandparent"),
            adjacent_markers=("family visa", "eu settlement scheme family permit", "british national overseas"),
        ),
        RouteSupportProfile(
            category="commonwealth-british-nationals-overseas",
            route_id="right-of-abode",
            question_markers=("right of abode",),
            support_markers=("right of abode", "certificate of entitlement"),
            adjacent_markers=("british national overseas", "uk ancestry visa"),
        ),
        RouteSupportProfile(
            category="what-you-need-to-do",
            route_id="prove-right-to-rent",
            question_markers=("right to rent",),
            support_markers=("right to rent", "prove your right to rent"),
            adjacent_markers=("right to work", "employer"),
        ),
        RouteSupportProfile(
            category="what-you-need-to-do",
            route_id="prove-right-to-work",
            question_markers=("right to work", "prove your right to work"),
            support_markers=("right to work", "prove your right to work"),
            adjacent_markers=("right to rent", "landlord"),
        ),
        RouteSupportProfile(
            category="what-you-need-to-do",
            route_id="healthcare-immigration-application",
            question_markers=("immigration health surcharge", "ihs", "health surcharge"),
            support_markers=("immigration health surcharge", "healthcare surcharge", "pay for uk healthcare"),
            adjacent_markers=("student visa application fee", "home office immigration and nationality fees"),
        ),
        RouteSupportProfile(
            category="arriving-in-the-uk",
            route_id="uk-border-control",
            question_markers=("border control", "passport control", "arriving in the uk", "egate", "egates"),
            support_markers=(
                "border control",
                "egate",
                "egates",
                "entering the uk",
                "identity document",
                "passport",
            ),
            adjacent_markers=(
                "direct airside transit",
                "not going through border control",
                "right to work",
                "student visa",
                "transit visa",
                "visitor in transit",
            ),
        ),
        RouteSupportProfile(
            category="arriving-in-the-uk",
            route_id="transit-visa",
            question_markers=("change flights", "changing flights", "transit", "pass through the uk"),
            support_markers=(
                "changing flights",
                "pass through the uk",
                "transit visa",
                "visitor in transit",
            ),
            adjacent_markers=("paid engagement", "permitted activities", "study as a standard visitor"),
        ),
        RouteSupportProfile(
            category="arriving-in-the-uk",
            route_id="bringing-goods-into-uk-personal-use",
            question_markers=("customs", "declare", "cash", "goods", "belongings"),
            support_markers=("customs", "declare", "goods", "cash", "moving your belongings"),
            adjacent_markers=("visa application", "right to work"),
        ),
        RouteSupportProfile(
            category="settle-in-the-uk",
            route_id="indefinite-leave-to-remain-family",
            question_markers=("family-based indefinite leave", "indefinite leave to remain through family", "family visa"),
            support_markers=(
                "/indefinite-leave-to-remain-family",
                "indefinite leave to remain if you have family in the uk",
                "fees and how long it takes",
                "costs £3,226",
                "decision within 6 months",
                "parent or a partner with a family visa",
            ),
            adjacent_markers=("skilled worker", "scale-up worker", "eu settlement scheme", "priority service"),
        ),
        RouteSupportProfile(
            category="settle-in-the-uk",
            route_id="indefinite-leave-to-remain-tier-2-t2-skilled-worker-visa",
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
            route_id="skilled-worker-visa",
            question_markers=("skilled worker", "document", "documents", "certificate of sponsorship", "salary"),
            support_markers=(
                "skilled worker visa",
                "certificate of sponsorship reference number",
                "valid passport",
                "job title",
                "occupation code",
                "going rate",
                "salary",
            ),
            adjacent_markers=("seasonal worker", "temporary work", "horticulture", "health and care worker"),
        ),
        RouteSupportProfile(
            category="student-visas",
            route_id="graduate-visa",
            question_markers=("graduate visa", "graduate route", "after my course", "after my degree"),
            support_markers=("graduate visa", "successfully completed", "student visa", "2 years"),
            adjacent_markers=("student visa documents", "confirmation of acceptance for studies", "cas"),
        ),
        RouteSupportProfile(
            category="tourist-short-stay-visas",
            route_id="standard-visitor",
            question_markers=(
                "standard visitor",
                "visitor visa",
                "holiday",
                "tourism",
                "tourist",
                "see friends",
                "visit friends",
                "see family",
                "visit family",
                "work",
                "study",
                "course",
            ),
            support_markers=(
                "standard visitor",
                "holiday",
                "tourism",
                "tourist",
                "family or friends",
                "visit family",
                "visit friends",
                "visit to study",
                "permitted study",
                "permitted activities",
                "paid or unpaid work",
                "up to 6 months",
            ),
            adjacent_markers=(
                "direct airside transit",
                "paid engagement",
                "lecturers",
                "qualified lawyers",
                "legal dispute resolution",
                "court or tribunal hearing",
                "give a lecture",
                "student visa",
                "child student",
                "confirmation of acceptance for studies",
            ),
        ),
        RouteSupportProfile(
            category="family-visas",
            question_markers=(
                "family visa",
                "spouse",
                "partner",
                "minimum income",
                "income requirement",
                "financial requirement",
                "more than 6 months",
                "settled",
            ),
            support_markers=(
                "/uk-family-visa",
                "family visas: apply",
                "apply as a partner",
                "partner or spouse",
                "proof of income",
                "minimum income",
                "combined income",
                "at least £29,000",
                "live with your partner",
                "more than 6 months",
                "/uk-family-visa/child",
                "apply as a child",
                "family visa to join your parent",
                "join your parent in the uk",
            ),
            adjacent_markers=(
                "dependants if they",
                "innovator founder",
                "minister of religion",
                "sportsperson visa",
                "turkish worker",
                "your partner and children",
            ),
        ),
        RouteSupportProfile(
            category="asylum",
            route_id="claim-asylum",
            question_markers=("claim asylum", "asylum"),
            support_markers=("claim asylum", "screening", "as soon as possible", "unsafe for you to return"),
            adjacent_markers=("cancel your asylum claim", "refused asylum", "get a decision"),
        ),
    )

    def matching_profile(
        self,
        *,
        category: str | None,
        question: str,
        route_id: str | None = None,
    ) -> RouteSupportProfile | None:
        if not category:
            return None
        if route_id:
            for profile in self._profiles:
                if profile.category == category and profile.route_id == route_id:
                    return profile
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
        route_id: str | None = None,
    ) -> bool:
        if route_id:
            if DEFAULT_ROUTE_REGISTRY.get(route_id) is not None:
                profile = self.matching_profile(category=category, question=question, route_id=route_id)
                if profile and profile.route_id == route_id:
                    text = self._evidence_text(evidence)
                    has_support = any(marker in text for marker in profile.support_markers)
                    has_adjacent = any(marker in text for marker in profile.adjacent_markers)
                    return has_support and not has_adjacent
        profile = self.matching_profile(category=category, question=question, route_id=route_id)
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
        route_id: str | None = None,
    ) -> bool:
        profile = self.matching_profile(category=category, question=question, route_id=route_id)
        if profile is None:
            return False
        text = self._evidence_text(evidence)
        has_support = any(marker in text for marker in profile.support_markers)
        has_adjacent = any(marker in text for marker in profile.adjacent_markers)
        if route_id and DEFAULT_ROUTE_REGISTRY.get(route_id) is not None and profile.route_id == route_id:
            return has_adjacent or not has_support
        return has_adjacent and not has_support

    def _route_identity_matches(self, *, route_id: str, evidence: Iterable[EvidenceLike]) -> bool:
        definition = DEFAULT_ROUTE_REGISTRY.get(route_id)
        text = self._evidence_text(evidence)
        if f"/{route_id}" in text:
            return True
        if definition is None:
            return False
        return any(marker.lower() in text for marker in definition.title_markers)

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
