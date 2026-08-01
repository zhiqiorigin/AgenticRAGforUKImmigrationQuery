from __future__ import annotations

import json
import math
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable

from sqlalchemy.orm import Session

from app.core.rag.route_hints import RAGRouteHintResolver
from app.core.rag.vector_service import get_vector_rag_service
from app.core.retrieval.bm25 import BM25Scorer
from app.core.retrieval.namespaces import RetrievalNamespaceRegistry
from app.core.retrieval.query_expansion import expand_retrieval_query
from app.core.retrieval.service import RetrievalResult, RetrievalService
from app.database import SessionLocal
from app.domain.immigration.categories import vector_namespace_for_category
from app.evaluation.core.artifacts import prepare_run_directory
from app.evaluation.core.systems import EvaluationCase, load_cases, resolve_run_id, runtime_provenance


RETRIEVAL_SYSTEM_BM25 = "bm25_retrieval"
RETRIEVAL_SYSTEM_DENSE = "dense_vector_retrieval"
RETRIEVAL_SYSTEM_HYBRID_CANDIDATES = "hybrid_candidates_retrieval"
RETRIEVAL_SYSTEM_HYBRID = "hybrid_rerank_retrieval"
RETRIEVAL_SYSTEMS = [
    RETRIEVAL_SYSTEM_BM25,
    RETRIEVAL_SYSTEM_DENSE,
    RETRIEVAL_SYSTEM_HYBRID_CANDIDATES,
    RETRIEVAL_SYSTEM_HYBRID,
]

HYBRID_STAGE_VECTOR = "vector_candidates"
HYBRID_STAGE_BM25 = "bm25_candidates"
HYBRID_STAGE_MERGED = "merged_candidates"
HYBRID_STAGE_RERANKED_TOP_K = "reranked_top_k"
HYBRID_STAGE_RETRIEVAL_SELECTED = "retrieval_selected"
HYBRID_STAGE_FINAL_EVIDENCE = "final_evidence"
HYBRID_EVIDENCE_STAGES = [
    HYBRID_STAGE_VECTOR,
    HYBRID_STAGE_BM25,
    HYBRID_STAGE_MERGED,
    HYBRID_STAGE_RERANKED_TOP_K,
    HYBRID_STAGE_RETRIEVAL_SELECTED,
]


@dataclass(frozen=True)
class RetrievalCandidate:
    chunk_id: str
    title: str
    url: str
    content: str
    rank: int
    score: float | None = None
    section_title: str | None = None

    @classmethod
    def from_result(cls, result: RetrievalResult, *, rank: int) -> "RetrievalCandidate":
        return cls(
            chunk_id=result.chunk_id,
            title=result.title,
            url=result.url,
            content=result.content,
            rank=rank,
            score=result.score,
            section_title=result.section_title,
        )

    @classmethod
    def from_trace(cls, raw: dict[str, Any], *, rank: int | None = None) -> "RetrievalCandidate":
        return cls(
            chunk_id=str(raw.get("chunk_id") or ""),
            title=str(raw.get("title") or ""),
            url=str(raw.get("url") or ""),
            content=str(raw.get("content") or raw.get("snippet") or ""),
            rank=int(rank or raw.get("rank") or 0),
            score=float(raw["score"]) if isinstance(raw.get("score"), int | float) else None,
            section_title=raw.get("section_title"),
        )

    def to_json(self) -> dict[str, Any]:
        return {
            "chunk_id": self.chunk_id,
            "title": self.title,
            "url": self.url,
            "section_title": self.section_title,
            "rank": self.rank,
            "score": self.score,
        }


async def run_retrieval_evaluation(
    *,
    cases_path: Path,
    output_dir: Path,
    run_id: str,
    top_k: int,
    knowledge_base_id: str | None,
    category_mode: str,
    limit: int | None = None,
) -> Path:
    cases = load_cases(cases_path, limit=limit)
    target_dir = output_dir / resolve_run_id(run_id) / "retrieval" / "e1"
    prepare_run_directory(target_dir)

    db = SessionLocal()
    try:
        rows = await evaluate_retrieval_cases(
            db=db,
            cases=cases,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category_mode=category_mode,
        )
    finally:
        db.close()

    summary = summarize_retrieval_evaluation(rows)
    (target_dir / "retrieval_scores.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    (target_dir / "retrieval_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (target_dir / "config.json").write_text(
        json.dumps(
            {
                "generated_at": datetime.now(UTC).isoformat(),
                "stage": "chapter5_retrieval_evaluation",
                "run_id": run_id,
                "cases_path": str(cases_path),
                "case_count": len(cases),
                "top_k": top_k,
                "knowledge_base_id": knowledge_base_id,
                "category_mode": category_mode,
                "provenance": runtime_provenance(),
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return target_dir


async def evaluate_retrieval_cases(
    *,
    db: Session,
    cases: list[EvaluationCase],
    top_k: int,
    knowledge_base_id: str | None,
    category_mode: str,
) -> list[dict[str, Any]]:
    vector_service = get_vector_rag_service()
    retrieval_service = RetrievalService()
    route_hint_resolver = RAGRouteHintResolver()
    namespace_registry = RetrievalNamespaceRegistry()
    rows: list[dict[str, Any]] = []

    for case in cases:
        if case.acceptable_answer_type != "direct_answer":
            continue
        category = case.category if category_mode == "expected" else None
        relevant_sources = list(case.retrieval_relevant_sources or case.gold_sources)

        bm25_candidates = bm25_retrieve(
            db=db,
            service=retrieval_service,
            query=case.question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=category,
        )
        rows.append(retrieval_metric_row(case=case, system=RETRIEVAL_SYSTEM_BM25, candidates=bm25_candidates, relevant_sources=relevant_sources))

        dense_results = await vector_service.search(
            db=db,
            query=case.question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=category,
        )
        rows.append(
            retrieval_metric_row(
                case=case,
                system=RETRIEVAL_SYSTEM_DENSE,
                candidates=[RetrievalCandidate.from_result(result, rank=index) for index, result in enumerate(dense_results, start=1)],
                relevant_sources=relevant_sources,
            )
        )

        route_hint = route_hint_resolver.resolve(case.question)
        effective_category = category or route_hint.category
        effective_namespace = namespace_registry.primary(
            route_namespace=route_hint.namespace,
            category_namespace=vector_namespace_for_category(effective_category),
        )
        hybrid = await retrieval_service.search_with_trace(
            db=db,
            query=case.question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=effective_category,
            namespace=effective_namespace,
        )
        hybrid_candidates = candidates_from_hybrid_trace(hybrid.trace, top_k=top_k)
        rows.append(
            retrieval_metric_row(
                case=case,
                system=RETRIEVAL_SYSTEM_HYBRID_CANDIDATES,
                candidates=hybrid_candidates[HYBRID_STAGE_MERGED],
                relevant_sources=relevant_sources,
            )
        )
        rows.append(
            retrieval_metric_row(
                case=case,
                system=RETRIEVAL_SYSTEM_HYBRID,
                candidates=hybrid_candidates[HYBRID_STAGE_RERANKED_TOP_K],
                relevant_sources=relevant_sources,
            )
        )
    return rows


def bm25_retrieve(
    *,
    db: Session,
    service: RetrievalService,
    query: str,
    top_k: int,
    knowledge_base_id: str | None,
    category: str | None,
) -> list[RetrievalCandidate]:
    service.bm25 = getattr(service, "bm25", BM25Scorer())
    rows = service._lexical_candidate_rows(
        db=db,
        query=expand_retrieval_query(query),
        knowledge_base_id=knowledge_base_id,
        retrieval_category=category,
        limit=top_k,
    )
    return [
        RetrievalCandidate(
            chunk_id=str(row.id),
            title=str(row.title or ""),
            url=str(row.url or ""),
            content=str(row.content or ""),
            rank=index,
            section_title=getattr(row, "section_title", None),
        )
        for index, row in enumerate(rows, start=1)
    ]


def candidates_from_hybrid_trace(trace: dict[str, Any], *, top_k: int) -> dict[str, list[RetrievalCandidate]]:
    vector = unique_candidates(
        RetrievalCandidate.from_trace(raw, rank=index)
        for index, raw in enumerate(trace.get("vector_candidates") or [], start=1)
    )
    bm25 = unique_candidates(
        RetrievalCandidate.from_trace(raw, rank=index)
        for index, raw in enumerate(trace.get("bm25_candidates") or [], start=1)
    )
    route_title = unique_candidates(
        RetrievalCandidate.from_trace(raw, rank=index)
        for index, raw in enumerate(trace.get("route_title_candidates") or [], start=1)
    )
    route_identity = unique_candidates(
        RetrievalCandidate.from_trace(raw, rank=index)
        for index, raw in enumerate(trace.get("route_identity_candidates") or [], start=1)
    )
    constraint = unique_candidates(
        RetrievalCandidate.from_trace(raw, rank=index)
        for index, raw in enumerate(trace.get("constraint_candidates") or [], start=1)
    )
    merged = unique_candidates([*vector, *bm25, *route_title, *route_identity, *constraint])
    reranked = unique_candidates(
        RetrievalCandidate.from_trace(raw, rank=index)
        for index, raw in enumerate(trace.get("reranked_candidates") or [], start=1)
    )
    selected_ids = {str(item) for item in trace.get("selected_candidate_ids") or []}
    retrieval_selected = [candidate for candidate in reranked if candidate.chunk_id in selected_ids]
    return {
        HYBRID_STAGE_VECTOR: vector,
        HYBRID_STAGE_BM25: bm25,
        HYBRID_STAGE_MERGED: merged,
        HYBRID_STAGE_RERANKED_TOP_K: reranked[:top_k],
        HYBRID_STAGE_RETRIEVAL_SELECTED: retrieval_selected,
    }


def retrieval_metric_row(
    *,
    case: EvaluationCase,
    system: str,
    candidates: list[RetrievalCandidate],
    relevant_sources: list[Any],
) -> dict[str, Any]:
    metrics = retrieval_metrics(candidates=candidates, relevant_sources=relevant_sources)
    return {
        "row_type": "retrieval",
        "case_id": case.id,
        "system": system,
        "candidate_count": len(candidates),
        **metrics,
        "matched_source_count": matched_source_count(candidates=candidates, relevant_sources=relevant_sources),
        "relevant_source_count": len(relevant_sources),
    }


def evidence_stage_row(
    *,
    case: EvaluationCase,
    stage: str,
    candidates: list[RetrievalCandidate],
    relevant_sources: list[Any],
) -> dict[str, Any]:
    return {
        "row_type": "evidence_selection",
        "case_id": case.id,
        "system": RETRIEVAL_SYSTEM_HYBRID,
        "stage": stage,
        "candidate_count": len(candidates),
        "gold_source_retained_rate": recall_at_k(
            candidates=candidates,
            relevant_sources=relevant_sources,
            k=len(candidates),
        ),
        "matched_source_count": matched_source_count(candidates=candidates, relevant_sources=relevant_sources),
        "relevant_source_count": len(relevant_sources),
    }


def retrieval_metrics(*, candidates: list[RetrievalCandidate], relevant_sources: list[Any]) -> dict[str, float | None]:
    return {
        "precision_at_3": precision_at_k(candidates=candidates, relevant_sources=relevant_sources, k=3),
        "precision_at_5": precision_at_k(candidates=candidates, relevant_sources=relevant_sources, k=5),
        "recall_at_3": recall_at_k(candidates=candidates, relevant_sources=relevant_sources, k=3),
        "recall_at_5": recall_at_k(candidates=candidates, relevant_sources=relevant_sources, k=5),
        "recall_at_10": recall_at_k(candidates=candidates, relevant_sources=relevant_sources, k=10),
        "mrr": reciprocal_rank(candidates=candidates, relevant_sources=relevant_sources),
        "ndcg_at_3": ndcg_at_k(candidates=candidates, relevant_sources=relevant_sources, k=3),
        "ndcg_at_5": ndcg_at_k(candidates=candidates, relevant_sources=relevant_sources, k=5),
        "ndcg_at_10": ndcg_at_k(candidates=candidates, relevant_sources=relevant_sources, k=10),
        "hit_rate_at_3": hit_rate_at_k(candidates=candidates, relevant_sources=relevant_sources, k=3),
        "hit_rate_at_5": hit_rate_at_k(candidates=candidates, relevant_sources=relevant_sources, k=5),
        "hit_rate_at_10": hit_rate_at_k(candidates=candidates, relevant_sources=relevant_sources, k=10),
    }


def summarize_retrieval_evaluation(rows: list[dict[str, Any]]) -> dict[str, Any]:
    retrieval_rows = [row for row in rows if row.get("row_type") == "retrieval"]
    return {
        "retrieval_only": summarize_by_key(
            retrieval_rows,
            key="system",
            fields=[
                "precision_at_3",
                "precision_at_5",
                "recall_at_3",
                "recall_at_5",
                "recall_at_10",
                "mrr",
                "ndcg_at_3",
                "ndcg_at_5",
                "ndcg_at_10",
                "hit_rate_at_3",
                "hit_rate_at_5",
                "hit_rate_at_10",
            ],
        ),
    }


def summarize_by_key(rows: list[dict[str, Any]], *, key: str, fields: list[str]) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = {}
    for row in rows:
        grouped.setdefault(str(row.get(key) or ""), []).append(row)
    return {
        group: {
            "case_count": len(items),
            **{field: mean_number(item.get(field) for item in items) for field in fields},
        }
        for group, items in grouped.items()
    }


def recall_at_k(*, candidates: list[RetrievalCandidate], relevant_sources: list[Any], k: int) -> float | None:
    if not relevant_sources:
        return None
    return round(matched_source_count(candidates=candidates[:k], relevant_sources=relevant_sources) / len(relevant_sources), 4)


def precision_at_k(*, candidates: list[RetrievalCandidate], relevant_sources: list[Any], k: int) -> float | None:
    if not relevant_sources:
        return None
    inspected = candidates[:k]
    if not inspected:
        return 0.0
    matched_candidates = sum(
        1
        for candidate in inspected
        if any(source_matches_candidate(source=source, candidate=candidate) for source in relevant_sources)
    )
    return round(matched_candidates / len(inspected), 4)


def hit_rate_at_k(*, candidates: list[RetrievalCandidate], relevant_sources: list[Any], k: int) -> float | None:
    if not relevant_sources:
        return None
    return 1.0 if matched_source_count(candidates=candidates[:k], relevant_sources=relevant_sources) > 0 else 0.0


def reciprocal_rank(*, candidates: list[RetrievalCandidate], relevant_sources: list[Any]) -> float | None:
    if not relevant_sources:
        return None
    for index, candidate in enumerate(candidates, start=1):
        if any(source_matches_candidate(source=source, candidate=candidate) for source in relevant_sources):
            return round(1 / index, 4)
    return 0.0


def ndcg_at_k(*, candidates: list[RetrievalCandidate], relevant_sources: list[Any], k: int) -> float | None:
    if not relevant_sources:
        return None
    gains = []
    matched_sources: set[int] = set()
    for candidate in candidates[:k]:
        matched_index = next(
            (
                index
                for index, source in enumerate(relevant_sources)
                if index not in matched_sources and source_matches_candidate(source=source, candidate=candidate)
            ),
            None,
        )
        if matched_index is None:
            gains.append(0.0)
            continue
        matched_sources.add(matched_index)
        gains.append(1.0)
    dcg = sum(gain / math.log2(index + 2) for index, gain in enumerate(gains))
    ideal_hits = min(k, len(relevant_sources))
    idcg = sum(1.0 / math.log2(index + 2) for index in range(ideal_hits))
    return round(min(1.0, dcg / idcg), 4) if idcg else None


def matched_source_count(*, candidates: list[RetrievalCandidate], relevant_sources: list[Any]) -> int:
    return sum(
        1
        for source in relevant_sources
        if any(source_matches_candidate(source=source, candidate=candidate) for candidate in candidates)
    )


def source_matches_candidate(*, source: Any, candidate: RetrievalCandidate) -> bool:
    source_url = normalize_url(str(getattr(source, "url", "") or ""))
    candidate_url = normalize_url(candidate.url)
    if source_url and source_url == candidate_url:
        return True
    source_snippet = normalize_text(str(getattr(source, "supporting_snippet", "") or ""))
    candidate_text = normalize_text(" ".join([candidate.title, candidate.section_title or "", candidate.content]))
    if source_snippet and source_snippet in candidate_text:
        return True
    source_title = normalize_text(str(getattr(source, "title", "") or ""))
    return bool(source_title and source_title in candidate_text)


def unique_candidates(candidates: Iterable[RetrievalCandidate]) -> list[RetrievalCandidate]:
    seen: set[str] = set()
    unique: list[RetrievalCandidate] = []
    for candidate in candidates:
        key = candidate.chunk_id or f"{candidate.url}:{candidate.rank}"
        if key in seen:
            continue
        seen.add(key)
        unique.append(candidate)
    return unique


def normalize_url(url: str) -> str:
    return url.rstrip("/").lower()


def normalize_text(text: str) -> str:
    return " ".join(str(text).lower().split())


def mean_number(values: Iterable[Any]) -> float | None:
    numeric = [float(value) for value in values if isinstance(value, int | float) and not isinstance(value, bool)]
    return round(sum(numeric) / len(numeric), 4) if numeric else None
