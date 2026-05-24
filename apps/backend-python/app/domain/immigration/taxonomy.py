from __future__ import annotations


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
