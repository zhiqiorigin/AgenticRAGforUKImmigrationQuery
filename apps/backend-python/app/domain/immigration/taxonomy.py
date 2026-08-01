from __future__ import annotations

import re


GOVUK_TOPICS = {
    "tourist-short-stay-visas": {
        "keywords": [
            "visitor",
            "tourist",
            "short stay",
            "visit visa",
            "holiday",
            "business meeting",
            "business meetings",
            "contract negotiations",
            "medical treatment",
            "transit",
            "airport transit",
        ],
        "required_fact_questions": {
            "duration": "How long do you plan to stay in the UK?",
            "purpose": "What is the main purpose of your visit?",
        },
    },
    "work-visas": {
        "keywords": [
            "work visa",
            "skilled worker",
            "seasonal worker",
            "health and care",
            "global talent",
            "graduate visa",
            "graduate route",
            "sponsor",
            "job offer",
            "salary",
        ],
        "required_fact_questions": {
            "job_offer": "Do you already have a job offer from a UK licensed sponsor?",
            "salary": "Do you know the salary and occupation code for the role?",
            "location": "Are you applying from inside or outside the UK?",
        },
    },
    "student-visas": {
        "keywords": ["student visa", "study", "cas", "course", "university", "child student", "child study"],
        "required_fact_questions": {
            "cas": "Have you received a CAS from a licensed student sponsor?",
            "location": "Are you applying from inside or outside the UK?",
        },
    },
    "family-visas": {
        "keywords": ["family visa", "spouse", "partner", "child", "parent", "fiance", "fiancee"],
        "required_fact_questions": {
            "relationship": "What is your relationship to the person you want to join in the UK?",
            "location": "Are you applying from inside or outside the UK?",
            "sponsor_status": "What is the UK immigration status of the person you want to join?",
        },
    },
    "eu-eea-swiss": {
        "keywords": ["eu settlement scheme", "settled status", "pre-settled", "eea", "swiss citizen", "family permit"],
        "required_fact_questions": {},
    },
    "ukrainian-nationals": {
        "keywords": ["ukraine", "ukrainian", "homes for ukraine", "ukraine scheme", "ukraine family scheme"],
        "required_fact_questions": {},
    },
    "commonwealth-british-nationals-overseas": {
        "keywords": ["commonwealth", "ancestry", "british national overseas", "bno", "bn(o)", "hong kong"],
        "required_fact_questions": {},
    },
    "settle-in-the-uk": {
        "keywords": ["settle", "settlement", "ilr", "indefinite leave", "permanent residence", "long residence"],
        "required_fact_questions": {},
    },
    "asylum": {
        "keywords": ["asylum", "refugee", "humanitarian protection", "claim asylum"],
        "required_fact_questions": {},
    },
    "immigration-appeals": {
        "keywords": ["appeal", "tribunal", "administrative review", "refused", "refusal"],
        "required_fact_questions": {},
    },
    "arriving-in-the-uk": {
        "keywords": [
            "travelling to the uk",
            "border control",
            "passport control",
            "entering the uk",
            "moving belongings",
            "personal belongings",
            "customs",
            "customs duty",
            "duty-free",
            "transfer of residence",
            "declare goods",
            "declare cash",
            "tax when travelling",
        ],
        "required_fact_questions": {},
    },
    "what-you-need-to-do": {
        "keywords": [
            "check if you need a visa",
            "eta",
            "electronic travel authorisation",
            "evisa",
            "what you need to do",
            "right to work",
            "right to rent",
            "prove your right",
            "view and prove",
            "prove immigration status",
            "biometric residence permit",
            "brp",
            "immigration health surcharge",
            "ihs",
            "priority service",
            "super priority",
        ],
        "required_fact_questions": {},
    },
}

TOPIC_NAMES = {
    "what-you-need-to-do": "What you need to do",
    "tourist-short-stay-visas": "Visit the UK",
    "work-visas": "Work in the UK",
    "student-visas": "Study in the UK",
    "family-visas": "Family in the UK",
    "eu-eea-swiss": "EU, EEA and Swiss citizens",
    "ukrainian-nationals": "Ukrainians and their families",
    "commonwealth-british-nationals-overseas": "Commonwealth citizens and British nationals (overseas)",
    "settle-in-the-uk": "Live permanently in the UK",
    "asylum": "Seek protection or asylum",
    "immigration-appeals": "Immigration appeals and status problems",
    "arriving-in-the-uk": "Travelling to the UK",
}

TOPIC_DESCRIPTIONS = {
    "what-you-need-to-do": (
        "Check if you need a UK Visa, electronic travel authorisation (ETA) or get access "
        "to an eVisa to prove your immigration status if you’re not a British citizen or Irish national"
    ),
    "tourist-short-stay-visas": (
        "Visit for tourism, business or a short stay (up to 6 months), airport transit visas"
    ),
    "work-visas": "Skilled Worker visa, Graduate visa, other work visas, right to work",
    "student-visas": "Student visas for courses, degrees and independent schools",
    "family-visas": "Partner, spouse, dependant and family member visas and permits",
    "eu-eea-swiss": (
        "Settled and pre-settled status, EU Settlement Scheme family permit, Frontier Worker permit"
    ),
    "ukrainian-nationals": (
        "Find the right visa, Homes for Ukraine Sponsorship scheme, Ukraine Permission "
        "Extension scheme, Ukraine Family Scheme visa"
    ),
    "commonwealth-british-nationals-overseas": "BNO visa, right of abode, UK Ancestry visa",
    "settle-in-the-uk": (
        "Ways to settle in the UK, indefinite leave to remain (ILR) and routes to British citizenship"
    ),
    "asylum": "Claiming asylum as a refugee, the asylum process and support",
    "immigration-appeals": (
        "Appeal against a visa, settlement or asylum decision, immigration status problems"
    ),
    "arriving-in-the-uk": "Moving your belongings, going through customs and tax",
}


RETRIEVAL_TOPIC_NAMESPACES = {
    topic_slug: topic_slug for topic_slug in GOVUK_TOPICS
}

STRONG_TOPIC_SIGNALS = {
    "student-visas": ["cas", "confirmation of acceptance for studies", "student visa", "child student"],
    "settle-in-the-uk": ["ilr", "indefinite leave to remain", "indefinite leave", "settlement"],
    "tourist-short-stay-visas": ["standard visitor", "visitor visa", "visit visa"],
    "work-visas": ["skilled worker visa", "certificate of sponsorship", "graduate visa", "graduate route"],
    "ukrainian-nationals": ["homes for ukraine", "ukraine permission extension", "ukraine scheme"],
    "immigration-appeals": ["appeal against a visa or immigration decision", "decision letter", "visa refusal"],
    "arriving-in-the-uk": [
        "border control",
        "passport control",
        "entering the uk",
        "moving belongings",
        "customs",
        "declare goods",
        "declare cash",
    ],
    "what-you-need-to-do": [
        "electronic travel authorisation",
        "evisa",
        "share code",
        "right to rent",
        "immigration health surcharge",
        "priority service",
        "super priority",
    ],
}


VISA_CATEGORIES = GOVUK_TOPICS
VECTOR_NAMESPACES = RETRIEVAL_TOPIC_NAMESPACES
STRONG_CATEGORY_SIGNALS = STRONG_TOPIC_SIGNALS


def detect_topic(question: str) -> str | None:
    ranked = ranked_topic_candidates(question, limit=1)
    return ranked[0] if ranked else None


def ranked_topic_candidates(question: str, *, limit: int = 3) -> list[str]:
    normalized = question.lower()
    scores = _topic_scores(normalized)

    ranked = sorted(scores.items(), key=lambda item: item[1], reverse=True)
    return [slug for slug, score in ranked[:limit] if score > 0]


def detect_category(question: str) -> str | None:
    return detect_topic(question)


def ranked_category_candidates(question: str, *, limit: int = 3) -> list[str]:
    return ranked_topic_candidates(question, limit=limit)


def _topic_scores(normalized: str) -> dict[str, int]:
    scores = {
        slug: _topic_score(normalized, slug, config["keywords"])
        for slug, config in GOVUK_TOPICS.items()
    }

    if "not standard visitor" in normalized or "not a standard visitor" in normalized:
        scores["tourist-short-stay-visas"] = max(0, scores["tourist-short-stay-visas"] - 6)

    if "eu settlement scheme" in normalized:
        scores["eu-eea-swiss"] += 8
        scores["settle-in-the-uk"] = max(0, scores["settle-in-the-uk"] - 4)

    if _has_any(normalized, ["administrative review", "appeal", "tribunal", "decision letter"]) and _has_any(
        normalized,
        ["refusal", "refused", "visa refusal", "immigration decision"],
    ):
        scores["immigration-appeals"] += 8
        scores["student-visas"] = max(0, scores["student-visas"] - 2)

    if _has_any(
        normalized,
        [
            "without applying for student visa",
            "without applying for a student visa",
            "instead of student visa",
            "instead of a student visa",
            "not student visa",
            "not a student visa",
        ],
    ):
        scores["student-visas"] = max(0, scores["student-visas"] - 7)
        if _has_any(normalized, ["standard visitor", "visitor", "recreational", "short course", "study"]):
            scores["tourist-short-stay-visas"] += 5

    if _has_any(normalized, ["student dependant", "student dependent", "student visa dependant", "student visa dependent"]):
        scores["student-visas"] += 6
        scores["family-visas"] = max(0, scores["family-visas"] - 2)

    if _has_any(normalized, ["child student", "child study visa", "child student visa"]):
        scores["student-visas"] += 9
        scores["family-visas"] = max(0, scores["family-visas"] - 5)

    if _has_any(normalized, ["interview", "interviews", "business meeting", "business meetings", "contract negotiation", "contract negotiations"]):
        scores["tourist-short-stay-visas"] += 6
        if "work visa" in normalized:
            scores["work-visas"] = max(0, scores["work-visas"] - 3)

    if _has_any(normalized, ["bno", "bn(o)", "british national overseas"]):
        scores["commonwealth-british-nationals-overseas"] += 9
        scores["student-visas"] = max(0, scores["student-visas"] - 3)

    if _has_any(normalized, ["evisa", "share code", "biometric residence permit", "brp", "prove immigration status"]):
        scores["what-you-need-to-do"] += 8

    if _has_any(normalized, ["graduate visa", "graduate route"]):
        scores["work-visas"] += 8
        scores["student-visas"] = max(0, scores["student-visas"] - 3)

    if _has_any(normalized, ["uk ancestry", "ancestry visa"]) or (
        "ancestry" in normalized and _has_any(normalized, ["grandparent", "grandparents"])
    ):
        scores["commonwealth-british-nationals-overseas"] += 10
        scores["family-visas"] = max(0, scores["family-visas"] - 5)

    if _has_any(normalized, ["skilled worker partner", "partner of a skilled worker", "skilled worker dependant", "skilled worker dependent"]):
        scores["work-visas"] += 8
        scores["family-visas"] = max(0, scores["family-visas"] - 5)

    # Settlement/ILR questions often mention the underlying work route. The
    # target route is still settlement when the user asks about ILR timing.
    if _has_any(normalized, ["ilr", "indefinite leave", "settlement"]) and _has_any(
        normalized, ["skilled worker", "work visa", "worker"]
    ):
        scores["settle-in-the-uk"] += 9
        scores["work-visas"] = max(0, scores["work-visas"] - 2)
        scores["what-you-need-to-do"] = max(0, scores["what-you-need-to-do"] - 3)

    if _has_any(normalized, ["homes for ukraine", "ukraine permission extension"]):
        scores["ukrainian-nationals"] += 9
        scores["family-visas"] = max(0, scores["family-visas"] - 2)

    if _has_any(
        normalized,
        ["border control", "passport control", "entering the uk", "moving belongings", "customs", "declare goods", "declare cash"],
    ):
        scores["arriving-in-the-uk"] += 6

    if _has_any(normalized, ["eta", "electronic travel authorisation"]):
        scores["what-you-need-to-do"] += 8

    if _has_any(normalized, ["transit visa", "airport transit", "change flights", "changing flights"]):
        scores["tourist-short-stay-visas"] += 8

    return scores


def vector_namespace_for_category(category: str | None) -> str | None:
    return retrieval_namespace_for_topic(category)


def retrieval_namespace_for_topic(topic_slug: str | None) -> str | None:
    if not topic_slug:
        return None
    return RETRIEVAL_TOPIC_NAMESPACES.get(topic_slug)


def topic_name_for_slug(topic_slug: str | None) -> str | None:
    if not topic_slug:
        return None
    return TOPIC_NAMES.get(topic_slug)


def _topic_score(normalized: str, slug: str, keywords: list[str]) -> int:
    score = 0
    for keyword in keywords:
        if keyword in normalized:
            score += 3 if " " in keyword else 1
            if _is_negated_route_mention(normalized, keyword):
                score -= 4
    for phrase in STRONG_TOPIC_SIGNALS.get(slug, []):
        if phrase in normalized:
            score += 4
    return score


def _is_negated_route_mention(normalized: str, keyword: str) -> bool:
    pattern = rf"\b(?:not|not a|not an|rather than|instead of)\s+(?:the\s+)?{re.escape(keyword)}\b"
    return re.search(pattern, normalized) is not None


def _has_any(value: str, markers: list[str]) -> bool:
    return any(marker in value for marker in markers)
