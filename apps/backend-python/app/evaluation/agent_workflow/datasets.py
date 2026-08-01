from __future__ import annotations

import json
from pathlib import Path
import re
from typing import Any

from pydantic import ValidationError

from app.evaluation.agent_workflow.schemas import DATASET_MODELS
from app.domain.immigration.categories import GOVUK_TOPICS


DATASET_SCHEMA_VERSION = "agent-workflow-v2"
_CITATION_MARKER = re.compile(r"\[\d+\]")
_NUMERIC_TOKEN = re.compile(r"(?<![A-Za-z])(?:£|\$|€)?\d[\d,]*(?:\.\d+)?%?")


def normalized_numeric_tokens(text: str) -> set[str]:
    """Return comparable numeric claims without citation-marker numbers."""

    without_markers = _CITATION_MARKER.sub("", text)
    return {
        match.group(0).lower().replace(",", "").lstrip("£$€")
        for match in _NUMERIC_TOKEN.finditer(without_markers)
    }


def unsupported_approve_numeric_tokens(item: Any) -> list[str]:
    draft_tokens = normalized_numeric_tokens(item.draft_answer)
    evidence_tokens = normalized_numeric_tokens(
        " ".join(evidence.content for evidence in item.accepted_evidence)
    )
    return sorted(draft_tokens - evidence_tokens)


def load_agent_workflow_cases(
    path: Path,
    *,
    dataset_role: str,
    split: str | None = None,
    limit: int | None = None,
) -> list[Any]:
    model = DATASET_MODELS[dataset_role]
    rows = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            item = model.model_validate(json.loads(line))
        except (json.JSONDecodeError, ValidationError) as exc:
            raise ValueError(f"{path}:{line_number}: {exc}") from exc
        if split is None or item.split == split:
            rows.append(item)
        if limit is not None and len(rows) >= limit:
            break
    return rows


def validate_agent_workflow_dataset(path: Path, *, dataset_role: str) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    seen: set[str] = set()
    counts: dict[str, int] = {}
    model = DATASET_MODELS[dataset_role]
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            item = model.model_validate(json.loads(line))
        except (json.JSONDecodeError, ValidationError) as exc:
            issues.append({"line": line_number, "field": "row", "message": str(exc)})
            continue
        if item.id in seen:
            issues.append({"line": line_number, "field": "id", "message": f"duplicate id: {item.id}"})
        seen.add(item.id)
        counts[item.split] = counts.get(item.split, 0) + 1
        if dataset_role in {"d1", "d3"}:
            invalid_routes = set(item.acceptable_routes) - set(GOVUK_TOPICS)
            if item.gold_route not in item.acceptable_routes:
                issues.append(
                    {
                        "line": line_number,
                        "field": "acceptable_routes",
                        "message": "gold_route must be included in acceptable_routes",
                    }
                )
            if invalid_routes:
                issues.append(
                    {
                        "line": line_number,
                        "field": "acceptable_routes",
                        "message": f"unknown routes: {sorted(invalid_routes)}",
                    }
                )
            if dataset_role == "d1":
                counts[item.gold_route] = counts.get(item.gold_route, 0) + 1
                if item.annotation.get("status") != "reviewed":
                    issues.append(
                        {
                            "line": line_number,
                            "field": "annotation.status",
                            "message": "D1 route annotation must be reviewed",
                        }
                    )
        if dataset_role == "d2":
            counts[item.gold_verdict] = counts.get(item.gold_verdict, 0) + 1
            accepted_ids = {evidence.evidence_id for evidence in item.accepted_evidence}
            invalid = [
                evidence_id
                for citation in item.citations
                for evidence_id in citation.evidence_ids
                if evidence_id not in accepted_ids
            ]
            if invalid:
                issues.append(
                    {
                        "line": line_number,
                        "field": "citations",
                        "message": f"citation references non-accepted evidence: {sorted(set(invalid))}",
                    }
                )
            if item.gold_verdict == "approve":
                draft = re.sub(r"\[\d+\]", "", item.draft_answer).strip()
                word_count = len(draft.split())
                dangling = bool(
                    re.search(
                        r"(?:[:;]|\b(?:either|following|with|include|cannot|can)\s*)$",
                        draft,
                        flags=re.IGNORECASE,
                    )
                )
                if word_count < 8 or dangling:
                    issues.append(
                        {
                            "line": line_number,
                            "field": "draft_answer",
                            "message": (
                                "approve fixture must be a complete answer, not a short "
                                "phrase, list heading, or dangling condition"
                            ),
                        }
                    )
                unsupported_numbers = unsupported_approve_numeric_tokens(item)
                if unsupported_numbers:
                    issues.append(
                        {
                            "line": line_number,
                            "field": "draft_answer",
                            "message": (
                                "approve fixture contains numeric/date claims absent "
                                f"from accepted evidence: {unsupported_numbers}"
                            ),
                        }
                    )
            if path.stem.endswith(("_v3", "_v4")):
                annotation = item.annotation
                if annotation.get("status") != "construction_reviewed":
                    issues.append(
                        {
                            "line": line_number,
                            "field": "annotation.status",
                            "message": "D2 v3+ fixture must be construction_reviewed",
                        }
                    )
                if item.gold_verdict == "approve" and (
                    annotation.get("evidence_support") != "verified"
                    or annotation.get("answer_sufficiency") != "verified"
                ):
                    issues.append(
                        {
                            "line": line_number,
                            "field": "annotation",
                            "message": (
                                "D2 v3+ approve fixture requires verified evidence_support "
                                "and answer_sufficiency"
                            ),
                        }
                    )
    return {
        "schema_version": DATASET_SCHEMA_VERSION,
        "dataset_role": dataset_role,
        "path": str(path),
        "valid": not issues,
        "case_count": len(seen),
        "counts": counts,
        "issues": issues,
    }
