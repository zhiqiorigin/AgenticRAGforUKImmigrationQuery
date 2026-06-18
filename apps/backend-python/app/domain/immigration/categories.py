"""Compatibility facade for immigration query classification helpers."""

from app.domain.immigration.facts import (
    MISSING_FACT_KEYS,
    facts_from_question,
    missing_fact_key_for_question,
    missing_required_facts,
    missing_required_facts_from_facts,
)
from app.domain.immigration.intent import DOCUMENT_INTENT, ELIGIBILITY_INTENT, FEE_INTENT, detect_intent
from app.domain.immigration.taxonomy import (
    TOPIC_NAMES,
    VECTOR_NAMESPACES,
    VISA_CATEGORIES,
    detect_category,
    ranked_category_candidates,
    topic_name_for_slug,
    vector_namespace_for_category,
)


__all__ = [
    "DOCUMENT_INTENT",
    "ELIGIBILITY_INTENT",
    "FEE_INTENT",
    "MISSING_FACT_KEYS",
    "TOPIC_NAMES",
    "VECTOR_NAMESPACES",
    "VISA_CATEGORIES",
    "detect_category",
    "detect_intent",
    "facts_from_question",
    "missing_fact_key_for_question",
    "missing_required_facts",
    "missing_required_facts_from_facts",
    "ranked_category_candidates",
    "topic_name_for_slug",
    "vector_namespace_for_category",
]
