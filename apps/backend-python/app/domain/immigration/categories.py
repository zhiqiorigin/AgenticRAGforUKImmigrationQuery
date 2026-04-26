from __future__ import annotations

import re


VISA_CATEGORIES = {
    "work-visas": {
        "keywords": ["work visa", "skilled worker", "seasonal worker", "sponsor", "job offer", "salary"],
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
    "tourist-short-stay-visas": {
        "keywords": ["visitor", "tourist", "short stay", "visit visa", "holiday"],
        "required_fact_questions": {
            "duration": "How long do you plan to stay in the UK?",
            "purpose": "What is the main purpose of your visit?",
        },
    },
}


VECTOR_NAMESPACES = {
    category: category for category in VISA_CATEGORIES
}

MISSING_FACT_KEYS = {
    "family-visas": {
        "relationship": "relationship",
        "location": "application_location",
        "sponsor_status": "sponsor_status",
    },
    "work-visas": {
        "job_offer": "has_job_offer_or_sponsor",
        "salary": "salary_or_occupation",
        "location": "application_location",
    },
    "student-visas": {
        "cas": "has_cas",
        "location": "application_location",
    },
    "tourist-short-stay-visas": {
        "duration": "visit_duration",
        "purpose": "visit_purpose",
    },
}


FEE_INTENT = {"fee", "fees", "cost", "costs", "charge", "price", "pay", "surcharge"}
ELIGIBILITY_INTENT = {"eligible", "eligibility", "qualify", "apply", "requirement", "requirements"}
DOCUMENT_INTENT = {"document", "documents", "provide", "evidence", "paperwork"}


def detect_category(question: str) -> str | None:
    normalized = _normalize(question)
    for slug, config in VISA_CATEGORIES.items():
        if any(keyword in normalized for keyword in config["keywords"]):
            return slug
    return None


def vector_namespace_for_category(category: str | None) -> str | None:
    if not category:
        return None
    return VECTOR_NAMESPACES.get(category)


def missing_fact_key_for_question(category: str | None, question: str | None) -> str | None:
    if not category or not question or category not in VISA_CATEGORIES:
        return None

    questions = VISA_CATEGORIES[category]["required_fact_questions"]
    for raw_key, configured_question in questions.items():
        if configured_question == question:
            return MISSING_FACT_KEYS.get(category, {}).get(raw_key, raw_key)
    return None


def detect_intent(question: str) -> str:
    tokens = set(_tokens(question))
    if tokens & FEE_INTENT:
        return "fees"
    if tokens & DOCUMENT_INTENT:
        return "documents"
    if tokens & ELIGIBILITY_INTENT:
        return "eligibility"
    return "general"


def missing_required_facts(question: str, category: str | None) -> list[str]:
    facts = facts_from_question(question, category)
    intent = detect_intent(question)
    return missing_required_facts_from_facts(category=category, intent=intent, facts=facts)


def missing_required_facts_from_facts(category: str | None, intent: str, facts: dict) -> list[str]:
    if not category or category not in VISA_CATEGORIES:
        return []

    if category == "family-visas":
        return _missing_family_facts_from_facts(intent, facts)
    if category == "work-visas":
        return _missing_work_facts_from_facts(intent, facts)
    if category == "student-visas":
        return _missing_student_facts_from_facts(intent, facts)
    if category == "tourist-short-stay-visas":
        return _missing_visitor_facts_from_facts(intent, facts)
    return []


def facts_from_question(question: str, category: str | None) -> dict:
    normalized = _normalize(question)
    facts = {}

    if _has_location(question):
        facts["application_location"] = "known"

    if category == "family-visas":
        if _has_family_relationship(question):
            facts["relationship"] = "known"
        if _has_sponsor_status(question):
            facts["sponsor_status"] = "known"
    elif category == "work-visas":
        if _has_any(normalized, ["job offer", "sponsor", "sponsored"]):
            facts["has_job_offer_or_sponsor"] = True
        if _has_any(normalized, ["salary", "occupation code", "soc code"]):
            facts["has_salary_or_occupation"] = True
    elif category == "student-visas":
        if _has_any(normalized, ["cas", "confirmation of acceptance"]):
            facts["has_cas"] = True
    elif category == "tourist-short-stay-visas":
        if _has_any(normalized, ["holiday", "family", "business", "study", "medical", "tourism", "visit"]):
            facts["visit_purpose"] = "known"
        if _has_any(normalized, ["day", "week", "month", "6 months", "six months"]):
            facts["visit_duration"] = "known"

    return facts


def _missing_family_facts(question: str, intent: str) -> list[str]:
    return _missing_family_facts_from_facts(intent, facts_from_question(question, "family-visas"))


def _missing_family_facts_from_facts(intent: str, facts: dict) -> list[str]:
    questions = VISA_CATEGORIES["family-visas"]["required_fact_questions"]
    missing = []

    if not facts.get("relationship"):
        missing.append(questions["relationship"])

    if intent in {"fees", "eligibility"} and not facts.get("application_location"):
        missing.append(questions["location"])

    if intent == "eligibility" and not facts.get("sponsor_status"):
        missing.append(questions["sponsor_status"])

    return missing[:2]


def _missing_work_facts(question: str, intent: str) -> list[str]:
    normalized = _normalize(question)
    if "seasonal worker" in normalized:
        return []
    return _missing_work_facts_from_facts(intent, facts_from_question(question, "work-visas"))


def _missing_work_facts_from_facts(intent: str, facts: dict) -> list[str]:
    questions = VISA_CATEGORIES["work-visas"]["required_fact_questions"]

    missing = []
    if intent == "eligibility" and not facts.get("has_job_offer_or_sponsor"):
        missing.append(questions["job_offer"])
    if intent == "eligibility" and not (facts.get("has_salary") or facts.get("has_occupation_code") or facts.get("has_salary_or_occupation")):
        missing.append(questions["salary"])
    return missing[:2]


def _missing_student_facts(question: str, intent: str) -> list[str]:
    return _missing_student_facts_from_facts(intent, facts_from_question(question, "student-visas"))


def _missing_student_facts_from_facts(intent: str, facts: dict) -> list[str]:
    questions = VISA_CATEGORIES["student-visas"]["required_fact_questions"]

    if intent == "documents":
        return []

    if intent == "eligibility" and not facts.get("has_cas"):
        return [questions["cas"]]

    return []


def _missing_visitor_facts(question: str, intent: str) -> list[str]:
    return _missing_visitor_facts_from_facts(intent, facts_from_question(question, "tourist-short-stay-visas"))


def _missing_visitor_facts_from_facts(intent: str, facts: dict) -> list[str]:
    questions = VISA_CATEGORIES["tourist-short-stay-visas"]["required_fact_questions"]

    if intent not in {"eligibility", "general"}:
        return []

    missing = []
    if not facts.get("visit_purpose"):
        missing.append(questions["purpose"])
    if not facts.get("visit_duration"):
        missing.append(questions["duration"])
    return missing[:1]


def _has_family_relationship(question: str) -> bool:
    normalized = _normalize(question)
    return _has_any(
        normalized,
        [
            "spouse",
            "partner",
            "fiance",
            "fiancee",
            "child",
            "parent",
            "relative",
            "family member",
        ],
    )


def _has_location(question: str) -> bool:
    normalized = _normalize(question)
    return _has_any(
        normalized,
        [
            "outside the uk",
            "inside the uk",
            "from the uk",
            "in the uk",
            "overseas",
            "abroad",
        ],
    )


def _has_sponsor_status(question: str) -> bool:
    normalized = _normalize(question)
    return _has_any(
        normalized,
        [
            "british citizen",
            "settled",
            "ilr",
            "indefinite leave",
            "refugee",
            "humanitarian protection",
            "pre-settled",
        ],
    )


def _has_any(value: str, markers: list[str]) -> bool:
    return any(marker in value for marker in markers)


def _normalize(value: str) -> str:
    return value.lower()


def _tokens(value: str) -> list[str]:
    return re.findall(r"[a-z0-9]+", _normalize(value))
