from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CanonicalRouteDefinition:
    route_id: str
    category: str
    aliases: tuple[str, ...]
    title_markers: tuple[str, ...]
    required_marker_groups: tuple[tuple[str, ...], ...] = ()

    def matches(self, question: str) -> bool:
        normalized = question.lower()
        if self.required_marker_groups:
            return all(any(marker in normalized for marker in group) for group in self.required_marker_groups)
        return any(alias in normalized for alias in self.aliases)


class CanonicalRouteRegistry:
    """Single data-owned registry for logical GOV.UK routes used by retrieval."""

    def __init__(self, definitions: tuple[CanonicalRouteDefinition, ...] | None = None):
        self.definitions = definitions or DEFAULT_ROUTE_DEFINITIONS
        self._by_id = {definition.route_id: definition for definition in self.definitions}

    def resolve(self, question: str) -> CanonicalRouteDefinition | None:
        matches = [definition for definition in self.definitions if definition.matches(question)]
        if not matches:
            return None
        return max(matches, key=lambda item: max(map(len, item.aliases), default=0))

    def get(self, route_id: str | None) -> CanonicalRouteDefinition | None:
        return self._by_id.get(route_id or "")

    def title_markers(self, *, question: str, route_id: str | None = None) -> list[str]:
        definition = self.get(route_id) or self.resolve(question)
        return list(definition.title_markers) if definition else []


DEFAULT_ROUTE_DEFINITIONS = (
    CanonicalRouteDefinition(
        route_id="indefinite-leave-to-remain-tier-2-t2-skilled-worker-visa",
        category="settle-in-the-uk",
        aliases=("skilled worker settlement", "skilled worker ilr", "skilled worker indefinite leave"),
        title_markers=("Indefinite leave to remain if you have a Skilled Worker visa",),
        required_marker_groups=(("skilled worker",), ("ilr", "indefinite leave", "settlement")),
    ),
    CanonicalRouteDefinition(
        route_id="immigration-asylum-tribunal",
        category="immigration-appeals",
        aliases=("appeal against a visa", "immigration decision appeal", "decision letter appeal"),
        title_markers=("Appeal against a visa or immigration decision",),
        required_marker_groups=(("appeal",), ("refus", "decision letter", "immigration decision")),
    ),
    CanonicalRouteDefinition(
        route_id="ask-for-a-visa-administrative-review",
        category="immigration-appeals",
        aliases=("administrative review",),
        title_markers=("Ask for a visa administrative review",),
    ),
    CanonicalRouteDefinition(
        route_id="global-talent",
        category="work-visas",
        aliases=("global talent",),
        title_markers=("Global Talent visa",),
    ),
    CanonicalRouteDefinition(
        route_id="prove-right-to-rent",
        category="what-you-need-to-do",
        aliases=("right to rent", "prove my right to rent", "prove your right to rent"),
        title_markers=("Prove your right to rent",),
    ),
    CanonicalRouteDefinition(
        route_id="apply-to-stay-in-the-uk-under-the-ukraine-permission-extension-scheme",
        category="ukrainian-nationals",
        aliases=("ukraine permission extension",),
        title_markers=("Ukraine Permission Extension",),
    ),
    CanonicalRouteDefinition(
        route_id="homes-for-ukraine",
        category="ukrainian-nationals",
        aliases=("homes for ukraine", "ukraine sponsorship scheme"),
        title_markers=("Homes for Ukraine", "Ukraine Sponsorship Scheme"),
    ),
    CanonicalRouteDefinition(
        route_id="british-national-overseas-bno-visa",
        category="commonwealth-british-nationals-overseas",
        aliases=("british national overseas", "bn(o)", "bno", "hong kong"),
        title_markers=("British National (Overseas) visa",),
    ),
    CanonicalRouteDefinition(
        route_id="claim-asylum",
        category="asylum",
        aliases=("claim asylum", "asylum in the uk"),
        title_markers=("Claim asylum",),
    ),
    CanonicalRouteDefinition(
        route_id="uk-border-control",
        category="arriving-in-the-uk",
        aliases=("border control", "passport control", "arriving in the uk"),
        title_markers=("Entering the UK",),
    ),
    CanonicalRouteDefinition(
        route_id="settled-status-eu-citizens-families",
        category="eu-eea-swiss",
        aliases=("eu settlement scheme", "settled status", "pre-settled"),
        title_markers=("Apply to the EU Settlement Scheme",),
    ),
)


DEFAULT_ROUTE_REGISTRY = CanonicalRouteRegistry()
