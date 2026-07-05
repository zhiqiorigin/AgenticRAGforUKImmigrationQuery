from __future__ import annotations

import json
from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from app.evaluation.pipelines.retrieval_metrics import normalize_url

TRACE_RETRIEVAL_STRATEGIES = {"bm25", "dense", "hybrid", "hybrid_rerank"}
AGENTIC_RETRIEVAL_STRATEGY = "agentic"
DEFAULT_RETRIEVAL_STRATEGIES = ["bm25", "dense", "hybrid", "agentic"]

STRATEGY_DEFINITIONS = {
    "bm25": "Sparse lexical retrieval candidates from search_with_trace.bm25_candidates.",
    "dense": "Vector similarity retrieval candidates from search_with_trace.vector_candidates.",
    "hybrid": "Reciprocal-rank fusion over dense and BM25 candidates.",
    "hybrid_rerank": "Retriever reranked candidates from search_with_trace.reranked_candidates.",
    "agentic": "Agentic retrieval accepted evidence from frozen traces, or live AgenticRetrievalService output.",
}


def trace_strategy_names(strategies: list[str]) -> list[str]:
    return [strategy for strategy in strategies if strategy in TRACE_RETRIEVAL_STRATEGIES]


def needs_agentic_outputs(strategies: list[str]) -> bool:
    return AGENTIC_RETRIEVAL_STRATEGY in strategies


def candidates_by_strategy(trace: dict[str, Any], *, strategies: list[str]) -> dict[str, list[dict[str, Any]]]:
    by_strategy: dict[str, list[dict[str, Any]]] = {}
    if "dense" in strategies:
        by_strategy["dense"] = normalize_candidate_rows(
            trace.get("vector_candidates") or [],
            rank_key="rank",
            score_key=None,
        )
    if "bm25" in strategies:
        by_strategy["bm25"] = normalize_candidate_rows(
            trace.get("bm25_candidates") or [],
            rank_key="rank",
            score_key="bm25_score",
        )
    if "hybrid" in strategies:
        by_strategy["hybrid"] = reciprocal_rank_fusion(
            dense=by_strategy.get("dense")
            or normalize_candidate_rows(trace.get("vector_candidates") or [], rank_key="rank", score_key=None),
            bm25=by_strategy.get("bm25")
            or normalize_candidate_rows(trace.get("bm25_candidates") or [], rank_key="rank", score_key="bm25_score"),
        )
    if "hybrid_rerank" in strategies:
        by_strategy["hybrid_rerank"] = normalize_candidate_rows(
            trace.get("reranked_candidates") or [],
            rank_key=None,
            score_key="score",
        )
    return by_strategy


def normalize_candidate_rows(
    rows: list[dict[str, Any]],
    *,
    rank_key: str | None,
    score_key: str | None,
) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for index, row in enumerate(rows, start=1):
        rank = int(row.get(rank_key) or index) if rank_key else index
        candidates.append(candidate_row(
            row,
            rank=rank,
            score=row.get(score_key) if score_key else None,
            stage=row.get("stage"),
            chunk_key="chunk_id",
        )
        )
    candidates.sort(key=lambda item: item["rank"])
    return deduplicate_candidates(candidates)


def reciprocal_rank_fusion(
    *,
    dense: list[dict[str, Any]],
    bm25: list[dict[str, Any]],
    rrf_k: int = 60,
) -> list[dict[str, Any]]:
    by_id: dict[str, dict[str, Any]] = {}
    scores: dict[str, float] = defaultdict(float)
    for source_name, rows in [("dense", dense), ("bm25", bm25)]:
        for index, row in enumerate(rows, start=1):
            key = candidate_key(row)
            if not key:
                continue
            by_id.setdefault(key, {**row, "stage": "hybrid"})
            by_id[key][f"{source_name}_rank"] = row.get("rank") or index
            scores[key] += 1.0 / (rrf_k + index)
    fused = []
    for key, row in by_id.items():
        fused.append({**row, "score": round(scores[key], 6)})
    fused.sort(key=lambda item: item["score"], reverse=True)
    return [{**row, "rank": index} for index, row in enumerate(fused, start=1)]


def deduplicate_candidates(candidates: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    deduplicated: list[dict[str, Any]] = []
    for candidate in candidates:
        key = candidate_key(candidate)
        if not key or key in seen:
            continue
        deduplicated.append(candidate)
        seen.add(key)
    return deduplicated


def candidate_key(candidate: dict[str, Any]) -> str:
    return str(candidate.get("chunk_id") or normalize_url(str(candidate.get("url") or "")))


def load_agentic_candidates(path: Path | None) -> dict[str, list[dict[str, Any]]]:
    if path is None:
        return {}
    raw_records = json.loads(path.read_text(encoding="utf-8"))
    by_case: dict[str, list[dict[str, Any]]] = {}
    for record in raw_records:
        if record.get("system") != "agentic_rag" or record.get("error"):
            continue
        by_case[str(record.get("case_id"))] = candidates_from_agentic_record(record)
    return by_case


def candidates_from_agentic_record(record: dict[str, Any]) -> list[dict[str, Any]]:
    accepted = accepted_candidates_from_trace(record.get("retrieval_trace") or [])
    if accepted:
        return accepted
    return candidates_from_final_citations(record.get("citations") or [])


def accepted_candidates_from_trace(retrieval_trace: list[dict[str, Any]]) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for retrieval in retrieval_trace:
        for candidate in retrieval.get("candidates") or []:
            if candidate.get("evidence_status") != "accepted":
                continue
            candidates.append(candidate_row(
                candidate,
                rank=len(candidates) + 1,
                score=candidate.get("score"),
                stage="agentic_accepted_evidence",
                chunk_key="chunk_id",
            )
            )
    return deduplicate_candidates(candidates)


def candidates_from_final_citations(citations: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return deduplicate_candidates(
        candidate_row(
            citation,
            rank=index,
            score=None,
            stage="agentic_final_citation",
            chunk_key="source_id",
        )
        for index, citation in enumerate(citations, start=1)
    )


def candidate_row(
    row: dict[str, Any],
    *,
    rank: int,
    score: Any,
    stage: str | None,
    chunk_key: str,
) -> dict[str, Any]:
    return {
        "chunk_id": str(row.get(chunk_key) or row.get("source_id") or ""),
        "url": str(row.get("url") or ""),
        "title": row.get("title"),
        "section_title": row.get("section_title"),
        "rank": rank,
        "score": score,
        "stage": stage,
    }
