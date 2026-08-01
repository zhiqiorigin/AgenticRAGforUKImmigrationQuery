from __future__ import annotations

from dataclasses import dataclass
import re


@dataclass(frozen=True)
class CanonicalRouteDefinition:
    route_id: str
    # Backward-compatible storage field. Semantically this is the GOV.UK
    # Visas and immigration topic slug that owns the route.
    category: str
    aliases: tuple[str, ...]
    title_markers: tuple[str, ...]
    required_marker_groups: tuple[tuple[str, ...], ...] = ()

    def matches(self, question: str) -> bool:
        normalized = question.lower()
        if self.required_marker_groups:
            return all(any(marker in normalized for marker in group) for group in self.required_marker_groups)
        return any(_alias_matches(normalized, alias) for alias in self.aliases)

    @property
    def topic_slug(self) -> str:
        return self.category


def _alias_matches(normalized_question: str, alias: str) -> bool:
    normalized_alias = alias.lower()
    if len(normalized_alias) <= 3 and normalized_alias.isalnum():
        return re.search(rf"\b{re.escape(normalized_alias)}\b", normalized_question) is not None
    return normalized_alias in normalized_question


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
        route_id="immigration-advice-authority-registration",
        category="immigration-appeals",
        aliases=(
            "immigration advice authority",
            "register with the iaa",
            "provide immigration advice",
            "provide immigration services",
        ),
        title_markers=("Immigration advice authority",),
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
        route_id="graduate-visa",
        category="work-visas",
        aliases=(
            "graduate visa",
            "graduate route",
            "after my course",
            "after my degree",
            "finished a uk degree",
            "finished uk degree",
            "completed a uk degree",
        ),
        title_markers=("Graduate visa",),
        required_marker_groups=(
            (
                "graduate visa",
                "graduate route",
                "after my course",
                "after my degree",
                "finished a uk degree",
                "finished uk degree",
                "completed a uk degree",
            ),
        ),
    ),
    CanonicalRouteDefinition(
        route_id="student-visa/family-members",
        category="student-visas",
        aliases=("student dependant", "student dependent", "student visa dependant", "student visa dependent"),
        title_markers=("Student visa: Your partner and children",),
    ),
    CanonicalRouteDefinition(
        route_id="child-study-visa",
        category="student-visas",
        aliases=("child student", "child study visa", "child student visa"),
        title_markers=("Child Student visa",),
    ),
    CanonicalRouteDefinition(
        route_id="skilled-worker-visa",
        category="work-visas",
        aliases=(
            "switch from standard visitor to skilled worker",
            "skilled worker certificate of sponsorship",
            "licensed sponsor for a skilled worker",
            "skilled worker sponsor",
            "skilled worker visa",
            "skilled worker salary",
            "skilled worker",
        ),
        title_markers=("Skilled Worker visa",),
        required_marker_groups=(
            ("skilled worker",),
            (
                "salary",
                "going rate",
                "dependant",
                "dependent",
                "partner",
                "sponsor",
                "certificate of sponsorship",
                "job offer",
                "switch",
                "switching",
                "visit visa",
                "standard visitor",
            ),
        ),
    ),
    CanonicalRouteDefinition(
        route_id="indefinite-leave-to-remain-uk-ancestry",
        category="settle-in-the-uk",
        aliases=("uk ancestry indefinite leave to remain", "uk ancestry settlement"),
        title_markers=("Indefinite leave to remain if you have a UK Ancestry visa",),
        required_marker_groups=(
            ("uk ancestry",),
            ("ilr", "indefinite leave", "settlement"),
        ),
    ),
    CanonicalRouteDefinition(
        route_id="ancestry-visa",
        category="commonwealth-british-nationals-overseas",
        aliases=("uk ancestry", "ancestry visa", "grandparent was born in the uk"),
        title_markers=("UK Ancestry visa",),
    ),
    CanonicalRouteDefinition(
        route_id="standard-visitor",
        category="tourist-short-stay-visas",
        aliases=(
            "standard visitor",
            "standard visitor visa",
            "holiday",
            "visit friends",
            "business meeting",
            "business meetings",
            "contract negotiations",
        ),
        title_markers=("Visit the UK as a Standard Visitor",),
    ),
    CanonicalRouteDefinition(
        route_id="eta",
        category="what-you-need-to-do",
        aliases=("electronic travel authorisation", "eta"),
        title_markers=("Electronic travel authorisation",),
    ),
    CanonicalRouteDefinition(
        route_id="prove-right-to-rent",
        category="what-you-need-to-do",
        aliases=("right to rent", "prove my right to rent", "prove your right to rent"),
        title_markers=("Prove your right to rent",),
    ),
    CanonicalRouteDefinition(
        route_id="prove-right-to-work",
        category="what-you-need-to-do",
        aliases=("right to work", "prove my right to work", "prove your right to work"),
        title_markers=("Prove your right to work",),
    ),
    CanonicalRouteDefinition(
        route_id="healthcare-immigration-application",
        category="what-you-need-to-do",
        aliases=("immigration health surcharge", "ihs", "healthcare surcharge", "health surcharge"),
        title_markers=("Pay for UK healthcare as part of your immigration application",),
    ),
    CanonicalRouteDefinition(
        route_id="applying-to-the-ukraine-permission-extension-scheme",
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
        route_id="right-of-abode",
        category="commonwealth-british-nationals-overseas",
        aliases=("right of abode", "certificate of entitlement"),
        title_markers=("Right of abode",),
    ),
    CanonicalRouteDefinition(
        route_id="claim-asylum",
        category="asylum",
        aliases=("claim asylum", "asylum in the uk", "asylum claim"),
        title_markers=("Claim asylum",),
    ),
    CanonicalRouteDefinition(
        route_id="asylum-support",
        category="asylum",
        aliases=("asylum support", "section 95 support", "dependants in asylum claim"),
        title_markers=("Asylum support",),
    ),
    CanonicalRouteDefinition(
        route_id="uk-family-visa",
        category="family-visas",
        aliases=(
            "family visa",
            "spouse visa",
            "fiance visa",
            "fiancee visa",
            "partner is british",
            "british partner",
            "live together permanently",
        ),
        title_markers=("Family visas",),
    ),
    CanonicalRouteDefinition(
        route_id="indefinite-leave-to-remain-family",
        category="settle-in-the-uk",
        aliases=(
            "family-based indefinite leave to remain",
            "indefinite leave to remain family",
            "indefinite leave to remain through family",
            "applying for indefinite leave to remain through family",
            "family ilr",
        ),
        title_markers=("Indefinite leave to remain if you have family in the UK",),
    ),
    CanonicalRouteDefinition(
        route_id="family-permit",
        category="eu-eea-swiss",
        aliases=("eu settlement scheme family permit", "family permit"),
        title_markers=("Apply for an EU Settlement Scheme family permit",),
    ),
    CanonicalRouteDefinition(
        route_id="view-prove-immigration-status",
        category="what-you-need-to-do",
        aliases=("evisa", "view and prove", "share code", "prove immigration status"),
        title_markers=("View and prove your immigration status",),
    ),
    CanonicalRouteDefinition(
        route_id="biometric-residence-permits",
        category="what-you-need-to-do",
        aliases=("brp", "biometric residence permit", "expired brp"),
        title_markers=("Biometric residence permits",),
    ),
    CanonicalRouteDefinition(
        route_id="uk-border-control",
        category="arriving-in-the-uk",
        aliases=("border control", "passport control", "arriving in the uk", "egate", "egates"),
        title_markers=("Entering the UK",),
    ),
    CanonicalRouteDefinition(
        route_id="transit-visa",
        category="tourist-short-stay-visas",
        aliases=(
            "change flights",
            "changing flights",
            "pass through the uk",
            "transit visa",
            "transiting",
        ),
        title_markers=("Visa to pass through the UK in transit",),
    ),
    CanonicalRouteDefinition(
        route_id="bringing-goods-into-uk-personal-use",
        category="arriving-in-the-uk",
        aliases=("declare cash", "declare goods", "customs", "moving your belongings"),
        title_markers=("Bringing goods into the UK for personal use",),
    ),
    CanonicalRouteDefinition(
        route_id="settled-status-eu-citizens-families",
        category="eu-eea-swiss",
        aliases=("eu settlement scheme", "settled status", "pre-settled"),
        title_markers=("Apply to the EU Settlement Scheme",),
    ),
)


DEFAULT_ROUTE_REGISTRY = CanonicalRouteRegistry()
