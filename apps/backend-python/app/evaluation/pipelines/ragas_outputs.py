from __future__ import annotations

import argparse
import copy
import csv
import json
import math
from collections import defaultdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable

from app.config import settings
from app.evaluation.pipelines.score_outputs import mean_of
from app.evaluation.pipelines.system_outputs import (
    DEFAULT_RUN_ID,
    EVALUATION_DIR,
    default_run_id_from_path,
    resolve_run_id,
    sanitize_for_export,
)

DEFAULT_RAGAS_OUTPUT_DIR = EVALUATION_DIR / "results" / "ragas_outputs"
DEFAULT_RAGAS_METRICS = [
    "context_precision",
    "context_recall",
    "faithfulness",
    "answer_relevancy",
]
DEFAULT_RAGAS_SYSTEMS = ["rag_baseline", "agentic_rag"]
RAGAS_TIMEOUT_SECONDS = 180
RAGAS_MAX_RETRIES = 1
RAGAS_MAX_WORKERS = 2
RAGAS_RESULT_KEY_ALIASES = {
    "noise_sensitivity": [
        "noise_sensitivity",
        "noise_sensitivity(mode=relevant)",
        "noise_sensitivity(mode=irrelevant)",
    ],
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Step 3: run RAGAS over Step 2 RAGAS-compatible exports for RAG-capable systems."
    )
    parser.add_argument("--input-dir", type=Path, required=True, help="A scored_outputs/<run_id> directory.")
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_RAGAS_OUTPUT_DIR)
    parser.add_argument(
        "--run-id",
        default=None,
        help="Output subdirectory name. Defaults to the input directory name. Use 'timestamp' to keep a historical run.",
    )
    parser.add_argument(
        "--output-name",
        default=None,
        help="Alias for --run-id. Use this to name the output folder, for example 'short_15'.",
    )
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument(
        "--systems",
        nargs="+",
        default=DEFAULT_RAGAS_SYSTEMS,
        help="System names to score with RAGAS. Defaults to rag_baseline and agentic_rag.",
    )
    parser.add_argument(
        "--metrics",
        nargs="+",
        default=DEFAULT_RAGAS_METRICS,
        help="RAGAS metric names to run. Defaults to context_precision context_recall faithfulness answer_relevancy.",
    )
    parser.add_argument("--dry-run", action="store_true", help="Write dataset/config without importing or calling RAGAS.")
    return parser.parse_args()


def run_ragas_scores(
    *,
    input_dir: Path,
    output_dir: Path,
    run_id: str = DEFAULT_RUN_ID,
    metrics: list[str] | None = None,
    systems: list[str] | None = None,
    limit: int | None = None,
    dry_run: bool = False,
    evaluator: Callable[[list[dict[str, Any]], list[str]], list[dict[str, Any]]] | None = None,
) -> Path:
    selected_systems = systems or DEFAULT_RAGAS_SYSTEMS
    rows = read_ragas_dataset(input_dir / "ragas_dataset.jsonl", limit=limit, systems=selected_systems)
    selected_metrics = metrics or DEFAULT_RAGAS_METRICS
    ragas_dir = output_dir / resolve_run_id(run_id)
    ragas_dir.mkdir(parents=True, exist_ok=True)

    scores: list[dict[str, Any]] = []
    scorable_rows, skipped_scores = split_scorable_ragas_rows(rows, selected_metrics)
    if not dry_run:
        score_runner = evaluator or evaluate_with_ragas
        scores = score_runner(scorable_rows, selected_metrics) if scorable_rows else []
        scores = [normalize_ragas_score_row(row) for row in scores]
        scores.extend(skipped_scores)

    config = {
        "generated_at": datetime.now(UTC).isoformat(),
        "stage": "ragas_outputs",
        "input_dir": str(input_dir),
        "run_id": ragas_dir.name,
        "metrics": selected_metrics,
        "systems": selected_systems,
        "limit": limit,
        "dry_run": dry_run,
        "score_scale": "0_to_1",
        "ragas_llm_provider": settings.llm_provider,
        "ragas_llm_model": settings.llm_model,
        "ragas_llm_base_url": settings.llm_base_url,
        "ragas_embedding_provider": settings.embedding_provider,
        "ragas_embedding_model": settings.embedding_model,
        "ragas_embedding_base_url": settings.embedding_base_url,
        "note": "All RAGAS metric outputs are normalized or clamped to 0..1. By default this stage scores RAG-capable systems only and reuses the backend LLM and embedding settings, including local Ollama.",
    }
    write_ragas_outputs(
        output_dir=ragas_dir,
        config=config,
        rows=rows,
        scores=scores,
    )
    return ragas_dir


def read_ragas_dataset(path: Path, *, limit: int | None, systems: list[str] | None = None) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(
            f"RAGAS dataset not found: {path}. Re-run Step 2 first so it writes ragas_dataset.jsonl."
        )
    allowed_systems = {item.strip() for item in systems or [] if item.strip()}
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8-sig") as file:
        for line in file:
            stripped = line.strip()
            if not stripped:
                continue
            row = sanitize_for_export(json.loads(stripped))
            if allowed_systems and str(row.get("system") or "") not in allowed_systems:
                continue
            rows.append(row)
            if limit and len(rows) >= limit:
                break
    return rows


def evaluate_with_ragas(rows: list[dict[str, Any]], metrics: list[str]) -> list[dict[str, Any]]:
    try:
        from datasets import Dataset
        from ragas import evaluate
    except ImportError as exc:
        raise RuntimeError(
            "RAGAS is not installed. Install optional dependencies first, for example: "
            "python -m pip install ragas datasets"
        ) from exc

    if not rows:
        return []

    dataset = Dataset.from_list([to_ragas_record(row) for row in rows])
    llm, embeddings = build_ragas_runtime()
    ragas_metrics = load_ragas_metrics(metrics, llm=llm, embeddings=embeddings)
    result = evaluate(
        dataset,
        metrics=ragas_metrics,
        llm=llm,
        embeddings=embeddings,
        run_config=build_ragas_run_config(),
        raise_exceptions=False,
        batch_size=4,
    )
    score_rows = rows_from_ragas_result(rows=rows, result=result, metric_names=metrics)
    if "noise_sensitivity" in metrics and not metric_has_any_value(score_rows, "noise_sensitivity"):
        # RAGAS 0.4.x can return the legacy noise metric under a mode-specific
        # result column, and in some mixed-metric runs the whole column is NaN.
        # Running it by itself preserves the rest of the Step 3 output while
        # still exposing the thesis noise-sensitivity chart.
        noise_result = evaluate(
            dataset,
            metrics=load_ragas_metrics(["noise_sensitivity"], llm=llm, embeddings=embeddings),
            llm=llm,
            embeddings=embeddings,
            run_config=build_ragas_run_config(),
            raise_exceptions=False,
            batch_size=4,
        )
        score_rows = merge_metric_score_rows(
            base_rows=score_rows,
            metric_rows=rows_from_ragas_result(
                rows=rows,
                result=noise_result,
                metric_names=["noise_sensitivity"],
            ),
            metric_name="noise_sensitivity",
        )
    return score_rows


def build_ragas_run_config() -> Any:
    from ragas.run_config import RunConfig

    return RunConfig(
        timeout=RAGAS_TIMEOUT_SECONDS,
        max_retries=RAGAS_MAX_RETRIES,
        max_workers=RAGAS_MAX_WORKERS,
    )


def split_scorable_ragas_rows(
    rows: list[dict[str, Any]],
    metrics: list[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    scorable_rows: list[dict[str, Any]] = []
    skipped_scores: list[dict[str, Any]] = []
    for row in rows:
        reason = ragas_skip_reason(row)
        if reason is None:
            scorable_rows.append(row)
            continue
        metadata = dict(row.get("metadata") or {})
        metadata["ragas_skipped"] = True
        metadata["ragas_skip_reason"] = reason
        skipped_scores.append(
            {
                "case_id": row.get("case_id"),
                "system": row.get("system"),
                "ragas_scores": {metric_name: None for metric_name in metrics},
                "metadata": metadata,
            }
        )
    return scorable_rows, skipped_scores


def ragas_skip_reason(row: dict[str, Any]) -> str | None:
    if not str(row.get("response") or "").strip():
        return "missing_response"
    if not str(row.get("reference") or "").strip():
        return "missing_reference"
    if not list(row.get("retrieved_contexts") or []):
        return "missing_retrieved_contexts"
    return None


def build_ragas_runtime() -> tuple[Any | None, Any | None]:
    return build_ragas_llm(), build_ragas_embeddings()


def build_ragas_llm() -> Any | None:
    provider = settings.llm_provider.lower()
    if provider == "ollama":
        from langchain_ollama import ChatOllama
        from ragas.llms import LangchainLLMWrapper

        return LangchainLLMWrapper(
            ChatOllama(
                model=settings.llm_model,
                base_url=settings.llm_base_url,
                temperature=0,
            )
        )
    if provider == "openai":
        from langchain_openai import ChatOpenAI
        from ragas.llms import LangchainLLMWrapper

        return LangchainLLMWrapper(
            ChatOpenAI(
                model=settings.llm_model,
                api_key=settings.llm_api_key or None,
                temperature=0,
            )
        )
    return None


def build_ragas_embeddings() -> Any | None:
    provider = settings.embedding_provider.lower()
    if provider == "ollama":
        from langchain_ollama import OllamaEmbeddings
        from ragas.embeddings import LangchainEmbeddingsWrapper

        return LangchainEmbeddingsWrapper(
            OllamaEmbeddings(
                model=settings.embedding_model,
                base_url=settings.embedding_base_url,
            )
        )
    if provider == "openai":
        from langchain_openai import OpenAIEmbeddings
        from ragas.embeddings import LangchainEmbeddingsWrapper

        return LangchainEmbeddingsWrapper(
            OpenAIEmbeddings(
                model=settings.embedding_model,
                api_key=settings.embedding_api_key or None,
            )
        )
    return None


def to_ragas_record(row: dict[str, Any]) -> dict[str, Any]:
    # Include both older and newer RAGAS column names for version tolerance.
    return {
        "question": row.get("user_input") or "",
        "answer": row.get("response") or "",
        "contexts": list(row.get("retrieved_contexts") or []),
        "ground_truth": row.get("reference") or "",
        "user_input": row.get("user_input") or "",
        "response": row.get("response") or "",
        "retrieved_contexts": list(row.get("retrieved_contexts") or []),
        "reference": row.get("reference") or "",
        "reference_contexts": list(row.get("reference_contexts") or []),
    }


def load_ragas_metrics(metric_names: list[str], *, llm: Any | None = None, embeddings: Any | None = None) -> list[Any]:
    # RAGAS 0.4 collections metrics require the new InstructorLLM stack and do
    # not accept LangChain/Ollama wrappers. The legacy metric objects are still
    # supported by evaluate(..., llm=..., embeddings=...) and work with local
    # Ollama, so Step 4 intentionally uses them for this project.
    import ragas.metrics as ragas_metrics

    factories = {
        "context_precision": lambda: instantiate_metric(getattr(ragas_metrics, "context_precision"), llm=llm, embeddings=embeddings),
        "context_recall": lambda: instantiate_metric(getattr(ragas_metrics, "context_recall"), llm=llm, embeddings=embeddings),
        "faithfulness": lambda: instantiate_metric(getattr(ragas_metrics, "faithfulness"), llm=llm, embeddings=embeddings),
        "answer_relevancy": lambda: instantiate_metric(getattr(ragas_metrics, "answer_relevancy"), llm=llm, embeddings=embeddings),
        "noise_sensitivity": lambda: instantiate_metric(load_noise_sensitivity_metric(ragas_metrics), llm=llm, embeddings=embeddings),
    }

    loaded: list[Any] = []
    for metric_name in metric_names:
        if metric_name not in factories:
            raise ValueError(f"Unsupported or unavailable RAGAS metric: {metric_name}")
        loaded.append(factories[metric_name]())
    return loaded


def load_noise_sensitivity_metric(ragas_metrics: Any) -> Any:
    metric = getattr(ragas_metrics, "noise_sensitivity", None)
    if metric is not None:
        return metric
    metric_module = getattr(ragas_metrics, "_noise_sensitivity", None)
    if metric_module is not None and hasattr(metric_module, "NoiseSensitivity"):
        return metric_module.NoiseSensitivity
    raise ValueError("Unsupported or unavailable RAGAS metric: noise_sensitivity")


def instantiate_metric(metric: Any, *, llm: Any | None, embeddings: Any | None) -> Any:
    if isinstance(metric, type):
        try:
            return metric(llm=llm, embeddings=embeddings)
        except TypeError:
            try:
                return metric(llm=llm)
            except TypeError:
                return metric()
    instance = copy.deepcopy(metric)
    if hasattr(instance, "llm"):
        instance.llm = llm
    if hasattr(instance, "embeddings"):
        instance.embeddings = embeddings
    return instance


def rows_from_ragas_result(
    *,
    rows: list[dict[str, Any]],
    result: Any,
    metric_names: list[str],
) -> list[dict[str, Any]]:
    if hasattr(result, "to_pandas"):
        frame = result.to_pandas()
        raw_rows = frame.to_dict(orient="records")
    elif isinstance(result, dict):
        raw_rows = [result for _ in rows]
    else:
        raw_rows = list(result)

    output: list[dict[str, Any]] = []
    for index, row in enumerate(rows):
        raw_score = raw_rows[index] if index < len(raw_rows) else {}
        score = {
            metric_name: extract_ragas_metric_value(raw_score, metric_name)
            for metric_name in metric_names
        }
        output.append(
            {
                "case_id": row.get("case_id"),
                "system": row.get("system"),
                "ragas_scores": score,
                "metadata": row.get("metadata") or {},
            }
        )
    return output


def extract_ragas_metric_value(raw_score: dict[str, Any], metric_name: str) -> Any:
    for key in RAGAS_RESULT_KEY_ALIASES.get(metric_name, [metric_name]):
        if key in raw_score:
            return raw_score.get(key)
    return None


def metric_has_any_value(rows: list[dict[str, Any]], metric_name: str) -> bool:
    return any(
        normalize_score(dict(row.get("ragas_scores") or {}).get(metric_name)) is not None
        for row in rows
    )


def merge_metric_score_rows(
    *,
    base_rows: list[dict[str, Any]],
    metric_rows: list[dict[str, Any]],
    metric_name: str,
) -> list[dict[str, Any]]:
    metric_by_key = {
        (str(row.get("case_id") or ""), str(row.get("system") or "")): dict(row.get("ragas_scores") or {}).get(metric_name)
        for row in metric_rows
    }
    merged: list[dict[str, Any]] = []
    for row in base_rows:
        updated = dict(row)
        scores = dict(updated.get("ragas_scores") or {})
        key = (str(updated.get("case_id") or ""), str(updated.get("system") or ""))
        if key in metric_by_key:
            scores[metric_name] = metric_by_key[key]
        updated["ragas_scores"] = scores
        merged.append(updated)
    return merged


def normalize_ragas_score_row(row: dict[str, Any]) -> dict[str, Any]:
    normalized = dict(row)
    normalized["ragas_scores"] = {
        key: normalize_score(value)
        for key, value in dict(row.get("ragas_scores") or {}).items()
    }
    return normalized


def normalize_score(value: Any) -> float | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if isinstance(value, int | float):
        if math.isnan(float(value)):
            return None
        return round(max(0.0, min(1.0, float(value))), 4)
    if hasattr(value, "value"):
        return normalize_score(value.value)
    try:
        return round(max(0.0, min(1.0, float(str(value).strip()))), 4)
    except ValueError:
        return None


def write_ragas_outputs(
    *,
    output_dir: Path,
    config: dict[str, Any],
    rows: list[dict[str, Any]],
    scores: list[dict[str, Any]],
) -> None:
    summary = summarize_ragas_scores(scores)
    (output_dir / "config.json").write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    (output_dir / "ragas_input_dataset.json").write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    (output_dir / "ragas_scores.json").write_text(json.dumps(scores, indent=2, ensure_ascii=False), encoding="utf-8")
    with (output_dir / "ragas_scores.jsonl").open("w", encoding="utf-8") as file:
        for score in scores:
            file.write(json.dumps(score, ensure_ascii=False) + "\n")
    (output_dir / "ragas_summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    write_ragas_review_csv(output_dir=output_dir, scores=scores)
    write_ragas_summary_markdown(output_dir=output_dir, summary=summary)


def summarize_ragas_scores(scores: list[dict[str, Any]]) -> dict[str, Any]:
    by_system: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for item in scores:
        by_system[str(item.get("system") or "unknown")].append(dict(item.get("ragas_scores") or {}))
    metric_names = sorted({metric for item in scores for metric in dict(item.get("ragas_scores") or {})})
    return {
        "score_scale": "0_to_1",
        "scored_count": len(scores),
        "systems": {
            system: {
                "count": len(rows),
                **{
                    f"mean_{metric_name}": mean_of([row.get(metric_name) for row in rows])
                    for metric_name in metric_names
                },
            }
            for system, rows in sorted(by_system.items())
        },
    }


def write_ragas_review_csv(*, output_dir: Path, scores: list[dict[str, Any]]) -> None:
    metric_names = sorted({metric for item in scores for metric in dict(item.get("ragas_scores") or {})})
    fields = ["case_id", "system", *metric_names]
    with (output_dir / "ragas_review.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for item in scores:
            writer.writerow(
                {
                    "case_id": item.get("case_id"),
                    "system": item.get("system"),
                    **dict(item.get("ragas_scores") or {}),
                }
            )


def write_ragas_summary_markdown(*, output_dir: Path, summary: dict[str, Any]) -> None:
    lines = [
        "# RAGAS Evaluation Summary",
        "",
        "All metric values are normalized to the 0-1 range.",
        "",
        f"- scored count: {summary['scored_count']}",
        "",
        "## By System",
        "",
        json.dumps(summary["systems"], indent=2, ensure_ascii=False),
    ]
    (output_dir / "summary.md").write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    args = parse_args()
    ragas_dir = run_ragas_scores(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        run_id=args.output_name or args.run_id or default_run_id_from_path(args.input_dir),
        metrics=args.metrics,
        systems=args.systems,
        limit=args.limit,
        dry_run=args.dry_run,
    )
    print(f"\nWrote RAGAS outputs to: {ragas_dir}")


if __name__ == "__main__":
    main()
