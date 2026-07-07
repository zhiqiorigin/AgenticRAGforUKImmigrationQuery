from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.evaluation.core.classifiers import classify_answer_type
from app.evaluation.core.schemas import (
    FROZEN_OUTPUT_FIELDS,
    SYSTEM_AGENTIC_RAG,
    SYSTEM_LLM_BASELINE,
    SYSTEMS,
    ValidationIssue,
)
from app.evaluation.core.systems import estimate_agentic_model_call_count, sanitize_for_export
from app.evaluation.core.artifacts import prepare_run_directory
from app.evaluation.core.systems import runtime_provenance


def normalize_frozen_output(record: dict[str, Any]) -> dict[str, Any]:
    system = str(record.get("system") or "")
    answer = str(record.get("answer") or "")
    agent_state = dict(record.get("agent_state") or {})
    normalized = {
        "case_id": record.get("case_id"),
        "base_case_id": record.get("base_case_id"),
        "perturbation_type": record.get("perturbation_type"),
        "system": system,
        "question": record.get("question"),
        "answer": answer,
        "answer_type": record.get("answer_type") or classify_answer_type(answer=answer, agent_state=agent_state),
        "citations": list(record.get("citations") or []),
        "retrieved_contexts": list(record.get("retrieved_contexts") or []),
        "retrieval_diagnostics": dict(record.get("retrieval_diagnostics") or {}),
        "agent_state": agent_state,
        "latency_ms": numeric_or_none(record.get("latency_ms")),
        "input_tokens": numeric_or_none(record.get("input_tokens") or record.get("agent_input_tokens")),
        "output_tokens": numeric_or_none(record.get("output_tokens") or record.get("agent_output_tokens")),
        "total_tokens": numeric_or_none(record.get("total_tokens") or record.get("agent_total_tokens")),
        "llm_call_count": record.get("llm_call_count") or estimate_llm_call_count(system=system, answer=answer, agent_state=agent_state),
        "retrieval_call_count": record.get("retrieval_call_count")
        or estimate_retrieval_call_count(system=system, record=record, agent_state=agent_state),
        "estimated_cost": record.get("estimated_cost"),
        "error": record.get("error"),
    }
    passthrough = {
        key: value
        for key, value in record.items()
        if key not in normalized and key not in {"raw_outputs", "automatic_metrics"}
    }
    return sanitize_for_export({**passthrough, **normalized})


def normalize_frozen_outputs(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [normalize_frozen_output(record) for record in records]


def validate_frozen_output(record: dict[str, Any]) -> list[ValidationIssue]:
    case_id = str(record.get("case_id") or "unknown")
    issues: list[ValidationIssue] = []
    for field in FROZEN_OUTPUT_FIELDS:
        if field not in record:
            issues.append(ValidationIssue("error", case_id, field, "Frozen output field is missing."))
    if record.get("system") not in SYSTEMS:
        issues.append(ValidationIssue("error", case_id, "system", f"Unsupported system: {record.get('system')}"))
    for list_field in ["citations", "retrieved_contexts"]:
        if not isinstance(record.get(list_field), list):
            issues.append(ValidationIssue("error", case_id, list_field, "Field must be a list."))
    for dict_field in ["retrieval_diagnostics", "agent_state"]:
        if not isinstance(record.get(dict_field), dict):
            issues.append(ValidationIssue("error", case_id, dict_field, "Field must be an object."))
    return issues


def validate_frozen_outputs(records: list[dict[str, Any]]) -> dict[str, Any]:
    issues = [issue for record in records for issue in validate_frozen_output(record)]
    return {
        "record_count": len(records),
        "error_count": sum(issue.severity == "error" for issue in issues),
        "issues": [issue.to_json() for issue in issues],
    }


def write_frozen_outputs(
    *,
    output_dir: Path,
    records: list[dict[str, Any]],
    dataset: list[dict[str, Any]],
    config: dict[str, Any],
) -> None:
    normalized = normalize_frozen_outputs(records)
    validation = validate_frozen_outputs(normalized)
    prepare_run_directory(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    config_payload = {
        **config,
        "generated_at": datetime.now(UTC).isoformat(),
        "stage": "chapter5_system_outputs",
        "provenance": runtime_provenance(),
        "output_contract": "chapter5_frozen_output_v1",
        "systems": sorted({str(record.get("system")) for record in normalized}),
        "case_count": len(dataset),
        "record_count": len(normalized),
    }
    (output_dir / "config.json").write_text(json.dumps(config_payload, indent=2, ensure_ascii=False), encoding="utf-8")
    (output_dir / "dataset.json").write_text(json.dumps(dataset, indent=2, ensure_ascii=False), encoding="utf-8")
    (output_dir / "frozen_outputs.json").write_text(
        json.dumps(normalized, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "output_contract_validation.json").write_text(
        json.dumps(validation, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    if validation["error_count"]:
        raise ValueError(f"Frozen output contract validation failed with {validation['error_count']} errors.")


def estimate_llm_call_count(*, system: str, answer: str, agent_state: dict[str, Any]) -> int:
    if system == SYSTEM_AGENTIC_RAG:
        return estimate_agentic_model_call_count(agent_state=agent_state, answer=answer)
    return 0 if not answer and agent_state.get("error") else 1


def estimate_retrieval_call_count(*, system: str, record: dict[str, Any], agent_state: dict[str, Any]) -> int:
    if system == SYSTEM_LLM_BASELINE:
        return 0
    if system == SYSTEM_AGENTIC_RAG:
        passes = list(agent_state.get("retrieval_passes") or agent_state.get("retrieval_trace") or [])
        if passes:
            return len(passes)
    if int_or_zero(record.get("retrieval_count")) > 0 or record.get("retrieved_contexts") or record.get("citations"):
        return 1
    return 0


def numeric_or_none(value: Any) -> int | float | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int | float):
        return value
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def int_or_zero(value: Any) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0
