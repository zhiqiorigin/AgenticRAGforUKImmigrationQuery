from __future__ import annotations

from app.domain.immigration.intent import detect_intent
from app.domain.immigration.taxonomy import VISA_CATEGORIES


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


def missing_fact_key_for_question(category: str | None, question: str | None) -> str | None:
    if not category or not question or category not in VISA_CATEGORIES:
        return None

    questions = VISA_CATEGORIES[category]["required_fact_questions"]
    for raw_key, configured_question in questions.items():
        if configured_question == question:
            return MISSING_FACT_KEYS.get(category, {}).get(raw_key, raw_key)
    return None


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
    normalized = question.lower()
    facts = {}
    asks_overview_checklist = _asks_overview_checklist(normalized)

    if _has_location(question):
        facts["application_location"] = "known"

    if _has_any(normalized, ["immigration health surcharge", "ihs", "health surcharge"]):
        facts["fee_kind"] = "health_surcharge"
    elif _has_any(normalized, ["application fee", "visa fee", "visa cost", "cost", "fee", "fees", "how much"]):
        facts["fee_kind"] = "application_fee"

    if category == "family-visas":
        if _has_family_relationship(question):
            facts["relationship"] = "known"
        if _has_sponsor_status(question):
            facts["sponsor_status"] = "known"
        if asks_overview_checklist or _asks_family_general_rule(normalized):
            facts["asks_general_rule"] = True
    elif category == "work-visas":
        if _has_any(normalized, ["graduate visa", "graduate route"]):
            facts["work_route"] = "graduate"
        if _has_any(normalized, ["skilled worker"]):
            facts["work_route"] = "skilled_worker"
        if _has_any(normalized, ["job offer", "sponsor", "sponsored"]):
            facts["has_job_offer_or_sponsor"] = True
        if _has_any(normalized, ["salary", "occupation code", "soc code"]):
            facts["has_salary_or_occupation"] = True
        if _has_any(normalized, ["partner", "dependant", "dependent"]):
            facts["relationship"] = "partner"
        if _has_any(normalized, ["same as a family visa", "same as family visa", "family visa"]):
            facts["route_comparison"] = "family_visa"
        if asks_overview_checklist or _asks_work_general_rule(normalized):
            facts["asks_general_rule"] = True
    elif category == "student-visas":
        if _has_any(normalized, ["cas", "confirmation of acceptance"]):
            facts["has_cas"] = True
        if asks_overview_checklist or _asks_student_general_rule(normalized):
            facts["asks_general_rule"] = True
    elif category == "tourist-short-stay-visas":
        if _has_any(normalized, ["holiday", "family", "business", "study", "medical", "tourism", "visit"]):
            facts["visit_purpose"] = "known"
        if _has_any(normalized, ["day", "week", "month", "6 months", "six months"]):
            facts["visit_duration"] = "known"

    return facts


def _missing_family_facts_from_facts(intent: str, facts: dict) -> list[str]:
    questions = VISA_CATEGORIES["family-visas"]["required_fact_questions"]
    missing = []

    if facts.get("asks_general_rule"):
        return []

    if not facts.get("relationship"):
        missing.append(questions["relationship"])

    if intent in {"fees", "eligibility"} and not facts.get("application_location"):
        missing.append(questions["location"])

    if intent == "eligibility" and not facts.get("sponsor_status"):
        missing.append(questions["sponsor_status"])

    return missing[:2]


def _missing_work_facts_from_facts(intent: str, facts: dict) -> list[str]:
    questions = VISA_CATEGORIES["work-visas"]["required_fact_questions"]

    if facts.get("work_route") == "graduate" or facts.get("asks_general_rule"):
        return []

    missing = []
    if intent == "eligibility" and not facts.get("has_job_offer_or_sponsor"):
        missing.append(questions["job_offer"])
    if intent == "eligibility" and not (
        facts.get("has_salary") or facts.get("has_occupation_code") or facts.get("has_salary_or_occupation")
    ):
        missing.append(questions["salary"])
    return missing[:2]


def _missing_student_facts_from_facts(intent: str, facts: dict) -> list[str]:
    questions = VISA_CATEGORIES["student-visas"]["required_fact_questions"]

    if intent == "documents":
        return []

    if facts.get("asks_general_rule"):
        return []

    if intent == "eligibility" and not facts.get("has_cas"):
        return [questions["cas"]]

    return []


def _missing_visitor_facts_from_facts(intent: str, facts: dict) -> list[str]:
    questions = VISA_CATEGORIES["tourist-short-stay-visas"]["required_fact_questions"]

    if intent != "eligibility":
        return []

    missing = []
    if not facts.get("visit_purpose"):
        missing.append(questions["purpose"])
    if not facts.get("visit_duration"):
        missing.append(questions["duration"])
    return missing[:1]


def _has_family_relationship(question: str) -> bool:
    normalized = question.lower()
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
    normalized = question.lower()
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
    normalized = question.lower()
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


def _asks_family_general_rule(normalized: str) -> bool:
    return _has_any(
        normalized,
        [
            "income requirement",
            "financial requirement",
            "minimum income",
            "fiance",
            "fiancee",
            "parent of a child",
            "parent route",
            "apply as a parent",
        ],
    )


def _asks_work_general_rule(normalized: str) -> bool:
    return _has_any(
        normalized,
        [
            "salary threshold",
            "salary requirement",
            "salary requirements",
            "going rate",
            "minimum salary",
            "certificate of sponsorship",
            "global talent",
            "no sponsor",
            "without a sponsor",
            "seasonal worker",
            "dependant",
            "dependent",
        ],
    )


def _asks_student_general_rule(normalized: str) -> bool:
    return _has_any(
        normalized,
        [
            "dependant",
            "dependent",
            "partner and children",
            "bring my child",
            "graduate route",
            "graduate visa",
            "after my course",
            "after my degree",
            "finished a uk degree",
            "finished uk degree",
            "completed a uk degree",
        ],
    )


def _asks_overview_checklist(normalized: str) -> bool:
    return _has_any(
        normalized,
        [
            "what should i know",
            "main points i should check",
            "avoid missing an important condition",
            "one practical answer",
            "whether the route fits",
            "what matters for",
        ],
    )


def _has_any(value: str, markers: list[str]) -> bool:
    return any(marker in value for marker in markers)
