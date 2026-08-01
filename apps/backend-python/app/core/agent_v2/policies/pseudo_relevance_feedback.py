from __future__ import annotations

from collections import defaultdict
import re

from app.core.retrieval.service import RetrievalResult


PRF_STOPWORDS = {
    "about", "after", "apply", "application", "before", "being", "check",
    "does", "from", "guidance", "have", "immigration", "information", "inside",
    "need", "official", "other", "requirements", "route", "service", "their",
    "this", "through", "visa", "visas", "what", "when", "where", "which",
    "with", "your", "gov", "government", "kingdom", "united",
}


def extract_bounded_prf_terms(
    *,
    candidates: list[RetrievalResult],
    selected_topic: str | None,
    limit: int = 4,
) -> list[str]:
    """Return repeated title/section terms from distinct same-topic sources."""

    sources_by_term: dict[str, set[str]] = defaultdict(set)
    for candidate in candidates[:8]:
        topic = candidate.topic_slug or candidate.category
        if selected_topic is None or topic != selected_topic:
            continue
        source = candidate.url.split("#", 1)[0].rstrip("/").lower()
        text = " ".join([candidate.title, candidate.section_title or ""])
        for token in re.findall(r"[a-z][a-z-]{3,}", text.lower()):
            if token in PRF_STOPWORDS:
                continue
            sources_by_term[token].add(source)
    ranked = sorted(
        (
            (len(sources), term)
            for term, sources in sources_by_term.items()
            if len(sources) >= 2
        ),
        key=lambda item: (-item[0], item[1]),
    )
    return [term for _, term in ranked[:limit]]


def build_prf_query(*, original_query: str, terms: list[str]) -> str | None:
    if not terms:
        return None
    existing = set(re.findall(r"[a-z][a-z-]{3,}", original_query.lower()))
    additions = [term for term in terms if term not in existing]
    if not additions:
        return None
    return f"{original_query.strip()} {' '.join(additions)}"
