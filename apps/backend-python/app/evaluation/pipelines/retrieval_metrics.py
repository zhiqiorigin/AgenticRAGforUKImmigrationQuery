from __future__ import annotations

import math
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from app.evaluation.pipelines.system_outputs import GoldSource


def score_retrieval(
    *,
    candidates: list[dict[str, Any]],
    gold_sources: list[GoldSource],
    retrieval_relevant_sources: list[GoldSource] | None = None,
    hit_k: int = 5,
    recall_k: int = 5,
    precision_cutoffs: list[int] | None = None,
    recall_cutoffs: list[int] | None = None,
    mrr_k: int = 10,
    ndcg_k: int = 10,
) -> dict[str, Any]:
    gold_keys = gold_source_keys(gold_sources)
    if not gold_keys:
        return empty_retrieval_metrics(gold_source_count=0)

    relevant_keys = gold_source_keys(retrieval_relevant_sources or []) or gold_keys
    precision_label_source = "retrieval_relevant_sources" if retrieval_relevant_sources else "gold_sources_sparse"
    relevance = [candidate_relevance(candidate, gold_keys) for candidate in candidates]
    unique_relevance = unique_gold_relevance(candidates, gold_keys)
    hit_at_k = any(relevance[:hit_k])
    matched_gold = matched_gold_source_keys(candidates[:recall_k], gold_keys)
    recall_at_k = len(matched_gold) / len(gold_keys)
    precision_metrics = {
        f"precision_at_{cutoff}": precision_at_k(candidates, relevant_keys, cutoff)
        for cutoff in (precision_cutoffs or [5, 10])
    }
    recall_metrics = {
        f"recall_at_{cutoff}": recall_at_k_score(candidates, gold_keys, cutoff)
        for cutoff in (recall_cutoffs or [5, 10])
    }
    reciprocal_rank = 0.0
    for index, is_relevant in enumerate(relevance[:mrr_k], start=1):
        if is_relevant:
            reciprocal_rank = 1.0 / index
            break
    ndcg_at_k = ndcg(unique_relevance[:ndcg_k], relevant_count=len(gold_keys))
    return {
        "gold_source_count": len(gold_keys),
        "retrieval_relevant_source_count": len(relevant_keys),
        "precision_label_source": precision_label_source,
        **{key: round(value, 4) for key, value in precision_metrics.items()},
        f"hit_at_{hit_k}": round(float(hit_at_k), 4),
        **{key: round(value, 4) for key, value in recall_metrics.items()},
        f"recall_at_{recall_k}": round(recall_at_k, 4),
        f"mrr_at_{mrr_k}": round(reciprocal_rank, 4),
        f"ndcg_at_{ndcg_k}": round(ndcg_at_k, 4),
    }


def empty_retrieval_metrics(gold_source_count: int | None = None) -> dict[str, Any]:
    return {
        "gold_source_count": gold_source_count,
        "retrieval_relevant_source_count": None,
        "precision_label_source": None,
        "precision_at_5": None,
        "precision_at_10": None,
        "hit_at_5": None,
        "recall_at_5": None,
        "recall_at_10": None,
        "mrr_at_10": None,
        "ndcg_at_10": None,
    }


def precision_at_k(candidates: list[dict[str, Any]], gold_keys: set[str], cutoff: int) -> float:
    if cutoff <= 0:
        return 0.0
    unique_hits = unique_gold_relevance(candidates[:cutoff], gold_keys)
    return sum(unique_hits) / cutoff


def recall_at_k_score(candidates: list[dict[str, Any]], gold_keys: set[str], cutoff: int) -> float:
    if not gold_keys:
        return 0.0
    return len(matched_gold_source_keys(candidates[:cutoff], gold_keys)) / len(gold_keys)


def candidate_relevance(candidate: dict[str, Any], gold_keys: set[str]) -> int:
    keys = candidate_source_keys(candidate)
    return int(bool(keys & gold_keys))


def matched_gold_source_keys(candidates: list[dict[str, Any]], gold_keys: set[str]) -> set[str]:
    matched: set[str] = set()
    for candidate in candidates:
        matched.update(candidate_source_keys(candidate) & gold_keys)
    return matched


def unique_gold_relevance(candidates: list[dict[str, Any]], gold_keys: set[str]) -> list[int]:
    """Mark only the first hit for each gold source as relevant."""

    seen_gold: set[str] = set()
    relevance: list[int] = []
    for candidate in candidates:
        new_matches = (candidate_source_keys(candidate) & gold_keys) - seen_gold
        relevance.append(int(bool(new_matches)))
        seen_gold.update(new_matches)
    return relevance


def gold_source_keys(gold_sources: list[GoldSource]) -> set[str]:
    keys: set[str] = set()
    for source in gold_sources:
        url_key = normalize_url(source.url)
        if url_key:
            keys.add(f"url:{url_key}")
            continue
        title_key = normalize_title(source.title)
        if title_key:
            keys.add(f"title:{title_key}")
    return keys


def candidate_source_keys(candidate: dict[str, Any]) -> set[str]:
    return {
        key
        for key in [
            f"url:{normalize_url(str(candidate.get('url') or ''))}" if candidate.get("url") else "",
            f"title:{normalize_title(candidate.get('title'))}" if candidate.get("title") else "",
        ]
        if key
    }


def normalize_url(url: str) -> str:
    if not url:
        return ""
    parts = urlsplit(url.strip())
    path = parts.path.rstrip("/") or parts.path
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), path, "", ""))


def normalize_title(title: Any) -> str:
    return " ".join(str(title or "").lower().split())


def ndcg(relevance: list[int], *, relevant_count: int) -> float:
    if not relevance or relevant_count <= 0:
        return 0.0
    dcg = sum(gain / math.log2(index + 2) for index, gain in enumerate(relevance))
    ideal = [1] * min(relevant_count, len(relevance))
    idcg = sum(gain / math.log2(index + 2) for index, gain in enumerate(ideal))
    return dcg / idcg if idcg else 0.0
