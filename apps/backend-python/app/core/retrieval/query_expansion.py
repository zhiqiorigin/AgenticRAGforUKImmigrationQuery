"""Route-aware query expansion for UK immigration retrieval."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class RetrievalQuery:
    """Keep recall expansion separate from relevance scoring.

    Expansion can recover route pages, but using the expanded text for the
    embedding or final ranking dilutes the user's section-level intent.
    """

    original: str
    expanded: str


def build_retrieval_query(query: str) -> RetrievalQuery:
    return RetrievalQuery(original=query, expanded=expand_retrieval_query(query))


def expand_retrieval_query(query: str) -> str:
    """Append high-value GOV.UK route terms without changing the user question.

    The RAG prompt still receives the original question. This function only
    improves recall for retrieval and reranking when the user uses short,
    ambiguous, or route-specific wording that does not match GOV.UK titles.
    """
    normalized = query.lower()
    expansions: list[str] = []

    is_euss_family_permit_query = _has_any(normalized, ["family permit"])

    if _has_any(normalized, ["eu settlement scheme", "settled status", "pre-settled"]) and not is_euss_family_permit_query:
        expansions.extend(
            [
                "EU Settlement Scheme settled status pre-settled status",
                "apply to the EU Settlement Scheme late application deadline reasonable grounds",
                "Apply to the EU Settlement Scheme after the deadline reasonable grounds",
                "EU Settlement Scheme who can apply deadline 30 June 2021",
                "This deadline does not apply if you already have pre-settled status and applying for settled status",
                "You can still apply after 30 June 2021 if reasonable grounds or later deadline applies",
            ]
        )

    if _has_any(normalized, ["skilled worker"]) and _has_any(
        normalized,
        ["ilr", "indefinite leave", "settlement", "settle"],
    ):
        expansions.extend(
            [
                "indefinite leave to remain if you have a Skilled Worker visa",
                "Indefinite leave to remain if you have a Skilled Worker visa eligibility",
                "Skilled Worker visa settle permanently in the UK after 5 years",
                "Skilled Worker continuous residence 5 years indefinite leave to remain",
                "Skilled Worker ILR continuous residence salary knowledge of English Life in the UK",
                "not priority service not faster decision processing time",
            ]
        )

    if _has_any(normalized, ["appeal", "tribunal"]) and _has_any(
        normalized,
        ["refusal", "refused", "decision letter", "visa decision"],
    ):
        expansions.extend(
            [
                "appeal against a visa or immigration decision",
                "immigration decision letter appeal deadline tribunal",
                "your decision letter will usually tell you if you can ask for an appeal",
                "appeal a visa refusal decision letter how long you have to appeal",
            ]
        )

    if _has_any(normalized, ["without applying for student visa", "without applying for a student visa"]):
        expansions.extend(
            [
                "Standard Visitor visa recreational course visit to study permitted study",
                "study as a visitor without Student visa",
            ]
        )

    if _has_any(normalized, ["homes for ukraine", "ukraine scheme"]):
        expansions.extend(
            [
                "Apply to the Homes for Ukraine Sponsorship Scheme Ukrainian national",
                "Apply for a visa under the Ukraine Sponsorship Scheme Homes for Ukraine Sponsorship Scheme",
                "gov.uk apply visa ukraine sponsorship scheme homes for ukraine eligibility",
                "guidance apply for a visa under the Ukraine Sponsorship Scheme",
                "Homes for Ukraine scheme eligibility sponsor apply to come to the UK",
                "Homes for Ukraine Sponsorship Scheme apply to come to the UK eligible",
                "Ukrainian national Homes for Ukraine sponsor permission to come to the UK",
                "not work visa not certificate of sponsorship not licensed sponsor",
            ]
        )

    if _has_any(normalized, ["ukraine permission extension", "permission extension"]):
        expansions.extend(
            [
                "Ukraine Permission Extension scheme apply permission to stay in the UK",
                "Ukraine Permission Extension eligibility extend stay in the UK",
                "Ukraine Permission Extension Ukrainian nationals permission",
            ]
        )

    if _has_any(normalized, ["border control", "passport control", "arriving in the uk"]):
        expansions.extend(
            [
                "UK border control passport identity documents eVisa",
                "Entering the UK what you need to show at the border",
                "Entering the UK At border control passport visa biometric residence permit",
                "arriving in the UK border control identity document passport eVisa",
            ]
        )

    if _has_any(normalized, ["private medical treatment", "medical treatment", "medical reasons"]):
        expansions.extend(
            [
                "Standard Visitor visit for medical reasons private medical treatment up to 6 months",
                "Visit the UK as a Standard Visitor visit for medical reasons",
                "check if you need to apply for a Standard Visitor visa medical treatment eligibility",
            ]
        )

    if _has_any(normalized, ["claim asylum", "asylum"]) and _has_any(normalized, ["in the uk", "inside the uk"]):
        expansions.extend(
            [
                "claim asylum in the UK apply at screening interview",
                "Claim asylum in the UK apply when you arrive as soon as unsafe to return",
                "claim asylum screening interview register your asylum claim",
                "asylum claim after you arrive in the UK",
            ]
        )

    if _has_any(normalized, ["right to rent", "prove right to rent"]):
        expansions.extend(
            [
                "Prove your right to rent in England GOV.UK",
                "Prove your right to rent in England landlord share code",
                "prove right to rent service share code landlord England",
                "get a share code to prove your right to rent",
                "view and prove your immigration status right to rent landlord",
                "not right to work not employer not generic share code",
            ]
        )

    if _has_any(normalized, ["right to work", "prove right to work"]):
        expansions.extend(
            [
                "Prove your right to work to an employer GOV.UK",
                "prove right to work share code employer British Irish passport current expired",
                "not British or Irish citizen prove right to work with a share code eligible immigration documents",
                "British passport Irish passport passport card current or expired right to work",
            ]
        )

    if _has_any(normalized, ["administrative review"]):
        expansions.extend(
            [
                "ask for a visa administrative review decision letter deadline",
                "administrative review if your visa application is refused",
            ]
        )

    if _has_any(normalized, ["bno", "bn(o)", "british national overseas", "hong kong"]):
        expansions.extend(
            [
                "British National Overseas visa Hong Kong BN(O)",
                "Hong Kong British National Overseas visa eligibility",
                "British National (Overseas) visa who can apply 18 or older permanent home Hong Kong",
                "BNO visa who can apply British national overseas child born on or after 1 July 1979",
            ]
        )

    if _has_any(normalized, ["ihs", "immigration health surcharge", "health surcharge"]):
        expansions.extend(
            [
                "immigration health surcharge IHS visa application",
                "pay for UK healthcare as part of your immigration application",
                "how much immigration health surcharge student visa",
                "student visa IHS healthcare surcharge cost per year",
            ]
        )

    if _has_any(normalized, ["family visa"]) and _has_any(normalized, ["cost", "fee", "fees", "how much"]):
        expansions.extend(
            [
                "Family visas apply extend or switch fees how much it costs",
                "UK family visa fees cost if joining your partner parent or child",
                "family visa apply outside the UK apply in the UK fee table",
                "not adult dependent relative not healthcare surcharge not fee waiver",
            ]
        )

    if _has_any(normalized, ["dependant", "dependent", "partner or child"]) or _has_any(
        normalized,
        ["bring my child", "bring a child", "child dependant", "child dependent"],
    ):
        expansions.extend(
            [
                "dependants partner child visa apply as a dependant",
                "bring your partner or children to the UK as dependants",
            ]
        )

    if _has_any(normalized, ["priority service", "super priority", "faster decision"]):
        expansions.extend(
            [
                "get a faster decision on your visa application priority service super priority",
                "priority visa service faster decision GOV.UK",
            ]
        )

    if _has_any(normalized, ["graduate visa", "graduate route"]) or (
        "graduate" in normalized and _has_any(normalized, ["outside the uk", "outside uk", "apply outside"])
    ):
        expansions.extend(
            [
                "Graduate visa apply inside the UK eligibility",
                "Graduate route cannot apply from outside the UK",
            ]
        )

    if _has_any(normalized, ["right of abode"]):
        expansions.extend(
            [
                "right of abode in the UK prove you have right of abode",
                "certificate of entitlement right of abode Commonwealth citizen",
                "right of abode British citizen Commonwealth citizen",
            ]
        )

    if _has_any(normalized, ["global talent"]):
        expansions.extend(
            [
                "Global Talent visa eligibility endorsement no job offer sponsor",
                "Global Talent visa does not need a job offer or certificate of sponsorship",
                "Global Talent visa work in the UK without a sponsor",
            ]
        )

    if _has_any(normalized, ["family reunion", "refugee family reunion"]):
        expansions.extend(
            [
                "refugee family reunion apply family reunion visa",
                "family reunion refugees humanitarian protection partner child",
                "apply for family reunion if you have refugee status in the UK",
            ]
        )

    if _has_any(normalized, ["salary threshold", "going rate", "minimum salary"]):
        expansions.extend(
            [
                "Skilled Worker visa salary threshold going rate",
                "Skilled Worker eligible salary occupation code",
                "Skilled Worker how much you must be paid general salary threshold",
            ]
        )

    if _has_any(normalized, ["fiance", "fiancee", "fiance visa", "fiancee visa"]):
        expansions.extend(
            [
                "family visa fiance fiancee proposed civil partner",
                "apply as a fiance partner family visa outside the UK",
            ]
        )

    if not expansions:
        return query
    return f"{query}\n{' '.join(dict.fromkeys(expansions))}"


def _has_any(value: str, markers: list[str]) -> bool:
    return any(marker in value for marker in markers)
