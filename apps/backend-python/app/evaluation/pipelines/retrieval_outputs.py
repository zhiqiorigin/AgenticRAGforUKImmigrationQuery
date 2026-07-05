from __future__ import annotations

from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session

from app.core.agent_v2.retrieval_service import AgenticRetrievalService
from app.core.retrieval.service import RetrievalService
from app.database import SessionLocal
from app.evaluation.pipelines.retrieval_metrics import (
    empty_retrieval_metrics,
    score_retrieval,
)
from app.evaluation.pipelines.retrieval_strategies import (
    AGENTIC_RETRIEVAL_STRATEGY,
    DEFAULT_RETRIEVAL_STRATEGIES,
    candidates_by_strategy,
    candidates_from_final_citations,
    load_agentic_candidates,
    needs_agentic_outputs,
    trace_strategy_names,
)
from app.evaluation.pipelines.retrieval_writers import (
    write_retrieval_outputs,
)
from app.evaluation.pipelines.system_outputs import (
    DEFAULT_RUN_ID,
    EvaluationCase,
    load_cases,
    resolve_run_id,
    sanitize_for_export,
)
from app.evaluation.run_artifacts import prepare_run_directory


async def evaluate_retrieval_baselines(
    *,
    cases_path: Path,
    output_dir: Path,
    run_id: str = DEFAULT_RUN_ID,
    top_k: int = 10,
    knowledge_base_id: str | None = None,
    limit: int | None = None,
    category_mode: str = "none",
    strategies: list[str] | None = None,
    agentic_outputs_path: Path | None = None,
    retrieval_service: RetrievalService | None = None,
    agentic_retrieval_service: AgenticRetrievalService | None = None,
    db: Session | None = None,
) -> Path:
    cases = load_cases(cases_path, limit=limit)
    selected_strategies = strategies or DEFAULT_RETRIEVAL_STRATEGIES
    retrieval_dir = output_dir / resolve_run_id(run_id)
    prepare_run_directory(retrieval_dir)
    agentic_candidates = load_agentic_candidates(agentic_outputs_path)

    owns_db = db is None
    session = db or SessionLocal()
    service = retrieval_service or RetrievalService()
    agentic_service = agentic_retrieval_service
    if needs_agentic_outputs(selected_strategies) and not agentic_candidates:
        agentic_service = agentic_service or AgenticRetrievalService()
    try:
        records = await collect_retrieval_records(
            cases=cases,
            db=session,
            retrieval_service=service,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category_mode=category_mode,
            strategies=selected_strategies,
            agentic_candidates=agentic_candidates,
            agentic_retrieval_service=agentic_service,
        )
    finally:
        if owns_db:
            session.close()

    write_retrieval_outputs(
        output_dir=retrieval_dir,
        cases_path=cases_path,
        records=records,
        strategies=selected_strategies,
        top_k=top_k,
        knowledge_base_id=knowledge_base_id,
        category_mode=category_mode,
        agentic_outputs_path=agentic_outputs_path,
    )
    return retrieval_dir


async def collect_retrieval_records(
    *,
    cases: list[EvaluationCase],
    db: Session,
    retrieval_service: RetrievalService,
    top_k: int,
    knowledge_base_id: str | None,
    category_mode: str,
    strategies: list[str],
    agentic_candidates: dict[str, list[dict[str, Any]]] | None = None,
    agentic_retrieval_service: AgenticRetrievalService | None = None,
) -> list[dict[str, Any]]:
    records: list[dict[str, Any]] = []
    agentic_candidates = agentic_candidates or {}
    trace_strategies = trace_strategy_names(strategies)
    for case in cases:
        if trace_strategies:
            records.extend(
                await collect_trace_strategy_records(
                    case=case,
                    db=db,
                    retrieval_service=retrieval_service,
                    top_k=top_k,
                    knowledge_base_id=knowledge_base_id,
                    category_mode=category_mode,
                    strategies=trace_strategies,
                )
            )
        if needs_agentic_outputs(strategies):
            records.append(
                await collect_agentic_strategy_record(
                    case=case,
                    db=db,
                    top_k=top_k,
                    knowledge_base_id=knowledge_base_id,
                    category_mode=category_mode,
                    frozen_candidates=agentic_candidates.get(case.id),
                    agentic_retrieval_service=agentic_retrieval_service,
                )
            )
    return sanitize_for_export(records)


async def collect_agentic_strategy_record(
    *,
    case: EvaluationCase,
    db: Session,
    top_k: int,
    knowledge_base_id: str | None,
    category_mode: str,
    frozen_candidates: list[dict[str, Any]] | None,
    agentic_retrieval_service: AgenticRetrievalService | None,
) -> dict[str, Any]:
    if frozen_candidates is not None:
        return build_retrieval_record(
            case=case,
            strategy=AGENTIC_RETRIEVAL_STRATEGY,
            top_k=top_k,
            candidates=frozen_candidates[:top_k],
            error=None,
        )
    if agentic_retrieval_service is None:
        return build_retrieval_record(
            case=case,
            strategy=AGENTIC_RETRIEVAL_STRATEGY,
            top_k=top_k,
            candidates=[],
            error="agentic_retrieval_service_missing",
        )
    try:
        category = case.category if category_mode == "expected" else None
        result = await agentic_retrieval_service.retrieve(
            db=db,
            question=case.question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=category,
        )
        return build_retrieval_record(
            case=case,
            strategy=AGENTIC_RETRIEVAL_STRATEGY,
            top_k=top_k,
            candidates=candidates_from_final_citations(
                [citation.model_dump(mode="json") for citation in result.evidence_pack.accepted_citations]
            )[:top_k],
            error=None,
        )
    except Exception as exc:  # noqa: BLE001 - keep evaluating remaining cases.
        return build_retrieval_record(
            case=case,
            strategy=AGENTIC_RETRIEVAL_STRATEGY,
            top_k=top_k,
            candidates=[],
            error=repr(exc),
        )


async def collect_trace_strategy_records(
    *,
    case: EvaluationCase,
    db: Session,
    retrieval_service: RetrievalService,
    top_k: int,
    knowledge_base_id: str | None,
    category_mode: str,
    strategies: list[str],
) -> list[dict[str, Any]]:
    category = case.category if category_mode == "expected" else None
    try:
        response = await retrieval_service.search_with_trace(
            db=db,
            query=case.question,
            top_k=top_k,
            knowledge_base_id=knowledge_base_id,
            category=category,
        )
        strategy_candidates = candidates_by_strategy(response.trace, strategies=strategies)
        return [
            build_retrieval_record(
                case=case,
                strategy=strategy,
                top_k=top_k,
                candidates=(strategy_candidates.get(strategy) or [])[:top_k],
                error=None,
            )
            for strategy in strategies
        ]
    except Exception as exc:  # noqa: BLE001 - keep evaluating remaining cases.
        return [
            build_retrieval_record(
                case=case,
                strategy=strategy,
                top_k=top_k,
                candidates=[],
                error=repr(exc),
            )
            for strategy in strategies
        ]


def build_retrieval_record(
    *,
    case: EvaluationCase,
    strategy: str,
    top_k: int,
    candidates: list[dict[str, Any]],
    error: str | None,
) -> dict[str, Any]:
    return {
        "case_id": case.id,
        "question": case.question,
        "category": case.category,
        "intent": case.intent,
        "acceptable_answer_type": case.acceptable_answer_type,
        "strategy": strategy,
        "top_k": top_k,
        "gold_sources": [source.__dict__ for source in case.gold_sources],
        "retrieval_relevant_sources": [
            source.__dict__ for source in case.retrieval_relevant_sources
        ],
        "candidates": candidates,
        "metrics": (
            empty_retrieval_metrics()
            if error
            else score_retrieval(
                candidates=candidates,
                gold_sources=case.gold_sources,
                retrieval_relevant_sources=case.retrieval_relevant_sources,
                hit_k=5,
                recall_k=5,
                precision_cutoffs=[5, 10],
                recall_cutoffs=[5, 10],
                mrr_k=10,
                ndcg_k=10,
            )
        ),
        "error": error,
    }
