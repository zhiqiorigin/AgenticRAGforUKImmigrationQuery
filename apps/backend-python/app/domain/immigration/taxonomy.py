from __future__ import annotations


VISA_CATEGORIES = {
    "tourist-short-stay-visas": {
        "keywords": ["visitor", "tourist", "short stay", "visit visa", "holiday", "business meeting", "medical treatment", "transit"],
        "required_fact_questions": {
            "duration": "How long do you plan to stay in the UK?",
            "purpose": "What is the main purpose of your visit?",
        },
    },
    "work-visas": {
        "keywords": ["work visa", "skilled worker", "seasonal worker", "health and care", "global talent", "sponsor", "job offer", "salary"],
        "required_fact_questions": {
            "job_offer": "Do you already have a job offer from a UK licensed sponsor?",
            "salary": "Do you know the salary and occupation code for the role?",
            "location": "Are you applying from inside or outside the UK?",
        },
    },
    "student-visas": {
        "keywords": ["student visa", "study", "cas", "course", "university"],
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
        "keywords": ["arriving in the uk", "border control", "passport control", "evisa", "eta", "electronic travel authorisation"],
        "required_fact_questions": {},
    },
    "what-you-need-to-do": {
        "keywords": ["check if you need a visa", "what you need to do", "right to work", "prove your right", "view and prove"],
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


VECTOR_NAMESPACES = {
    category: category for category in VISA_CATEGORIES
}


def detect_category(question: str) -> str | None:
    normalized = question.lower()
    for slug, config in VISA_CATEGORIES.items():
        if any(keyword in normalized for keyword in config["keywords"]):
            return slug
    return None


def vector_namespace_for_category(category: str | None) -> str | None:
    if not category:
        return None
    return VECTOR_NAMESPACES.get(category)


def topic_name_for_slug(topic_slug: str | None) -> str | None:
    if not topic_slug:
        return None
    return TOPIC_NAMES.get(topic_slug)
