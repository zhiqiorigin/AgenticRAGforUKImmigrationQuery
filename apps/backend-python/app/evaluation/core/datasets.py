from __future__ import annotations

import json
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from app.evaluation.core.schemas import (
    CLARIFICATION,
    DIRECT_ANSWER,
    NO_EVIDENCE,
    REFUSAL,
    CANONICAL_TOOL_ACTION_LABELS,
    CANONICAL_REFLECTION_VERDICTS,
    CANONICAL_NEXT_ACTIONS,
    EvaluationCase,
    ValidationIssue,
)


DATASET_E1 = "e1"
DATASET_FEE = "fee"
DATASET_E2 = "e2"
DATASET_E3 = "e3"
EVIDENCE_FIRST_MARKERS = [
    "question written after selecting",
    "source snippets first",
    "selecting official source snippets first",
    "generated from local gov.uk extraction",
]
PARAPHRASE_COMPATIBLE_TYPES = {"paraphrase", "formal_paraphrase"}

def load_jsonl_cases(path: Path, *, limit: int | None = None) -> list[EvaluationCase]:
    cases: list[EvaluationCase] = []
    with path.open("r", encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            stripped = line.strip()
            if not stripped or stripped.startswith("#"):
                continue
            raw = json.loads(stripped)
            cases.append(EvaluationCase.from_raw(raw, fallback_id=f"case_{line_number}"))
            if limit and len(cases) >= limit:
                break
    return cases


def validate_dataset(
    *,
    cases_path: Path,
    dataset_role: str,
    base_cases_path: Path | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    cases = load_jsonl_cases(cases_path, limit=limit)
    base_cases = load_jsonl_cases(base_cases_path) if base_cases_path else []
    base_ids = {case.id for case in base_cases}
    issues: list[ValidationIssue] = []

    validate_unique_ids(cases=cases, issues=issues)
    for case in cases:
        validate_common_case(case=case, issues=issues)
        if dataset_role == DATASET_E1:
            validate_e1_case(case=case, issues=issues)
        elif dataset_role == DATASET_FEE:
            validate_fee_case(case=case, issues=issues)
        elif dataset_role == DATASET_E2:
            validate_e2_case(case=case, issues=issues)
        elif dataset_role == DATASET_E3:
            validate_e3_case(case=case, base_ids=base_ids, issues=issues)
        else:
            issues.append(
                ValidationIssue(
                    severity="error",
                    case_id="dataset",
                    field="dataset_role",
                    message=f"Unsupported dataset role: {dataset_role}",
                )
            )

    return build_validation_result(
        cases_path=cases_path,
        dataset_role=dataset_role,
        cases=cases,
        issues=issues,
        base_cases_path=base_cases_path,
    )


def validate_unique_ids(*, cases: list[EvaluationCase], issues: list[ValidationIssue]) -> None:
    counts = Counter(case.id for case in cases)
    for case_id, count in counts.items():
        if count > 1:
            issues.append(
                ValidationIssue(
                    severity="error",
                    case_id=case_id,
                    field="id",
                    message=f"Duplicate case id appears {count} times.",
                )
            )


def validate_common_case(*, case: EvaluationCase, issues: list[ValidationIssue]) -> None:
    if not case.id.strip():
        add_issue(issues, "error", case, "id", "Case id is required.")
    if not case.question.strip():
        add_issue(issues, "error", case, "question", "Question is required.")
    if case.acceptable_answer_type not in {DIRECT_ANSWER, CLARIFICATION, REFUSAL, NO_EVIDENCE}:
        add_issue(
            issues,
            "error",
            case,
            "acceptable_answer_type",
            f"Unsupported answer type: {case.acceptable_answer_type}",
        )


def validate_e1_case(*, case: EvaluationCase, issues: list[ValidationIssue]) -> None:
    if case.acceptable_answer_type != DIRECT_ANSWER:
        add_issue(issues, "warning", case, "acceptable_answer_type", "E1 should normally contain direct-answer cases.")
    validate_gold_answer_points(case=case, issues=issues)
    validate_govuk_gold_sources(case=case, issues=issues)
    validate_evidence_first_claim(case=case, issues=issues)
    validate_expected_workflow_labels(case=case, issues=issues, require_workflow=False)


def validate_fee_case(*, case: EvaluationCase, issues: list[ValidationIssue]) -> None:
    if case.acceptable_answer_type != DIRECT_ANSWER:
        add_issue(issues, "warning", case, "acceptable_answer_type", "Fee set should normally contain direct-answer cases.")
    if case.intent != "fees" and "fee" not in {tag.lower() for tag in case.tags}:
        add_issue(issues, "warning", case, "intent", "Fee set case should use fees intent or a fee tag.")
    if len(case.gold_sources) != 1:
        add_issue(issues, "error", case, "gold_sources", "Fee set case must contain exactly one price/free gold source.")
    validate_gold_answer_points(case=case, issues=issues)
    validate_govuk_gold_sources(case=case, issues=issues)
    validate_expected_workflow_labels(case=case, issues=issues, require_workflow=False)


def validate_e2_case(*, case: EvaluationCase, issues: list[ValidationIssue]) -> None:
    if case.acceptable_answer_type == CLARIFICATION and not case.required_facts:
        add_issue(issues, "error", case, "required_facts", "Clarification case must list required missing facts.")
    if case.acceptable_answer_type in {REFUSAL, NO_EVIDENCE}:
        if not case.expected_reflection_verdict and not case.expected_next_action:
            add_issue(
                issues,
                "warning",
                case,
                "expected_reflection_verdict",
                "Refusal/no-evidence case should include expected workflow decision labels.",
            )
    if case.acceptable_answer_type == DIRECT_ANSWER:
        validate_gold_answer_points(case=case, issues=issues)
    validate_expected_workflow_labels(case=case, issues=issues, require_workflow=True)


def validate_e3_case(
    *,
    case: EvaluationCase,
    base_ids: set[str],
    issues: list[ValidationIssue],
) -> None:
    if not case.base_case_id:
        add_issue(issues, "error", case, "base_case_id", "Robustness case must reference a base case.")
    elif base_ids and case.base_case_id not in base_ids:
        add_issue(issues, "error", case, "base_case_id", "Base case id is not present in the provided E1 dataset.")
    if not case.perturbation_type:
        add_issue(issues, "error", case, "perturbation_type", "Robustness case must include perturbation_type.")
    elif case.perturbation_type not in PARAPHRASE_COMPATIBLE_TYPES:
        add_issue(
            issues,
            "warning",
            case,
            "perturbation_type",
            "This thesis design reports paraphrase robustness only; this row should be filtered or rebuilt.",
        )
    validate_gold_answer_points(case=case, issues=issues)
    validate_govuk_gold_sources(case=case, issues=issues)


def validate_gold_answer_points(*, case: EvaluationCase, issues: list[ValidationIssue]) -> None:
    if not case.gold_answer_points:
        add_issue(issues, "error", case, "gold_answer_points", "Gold answer points are required.")


def validate_govuk_gold_sources(*, case: EvaluationCase, issues: list[ValidationIssue]) -> None:
    if not case.gold_sources:
        add_issue(issues, "error", case, "gold_sources", "Gold GOV.UK sources are required.")
        return
    for index, source in enumerate(case.gold_sources):
        field = f"gold_sources[{index}]"
        if not source.is_govuk:
            add_issue(issues, "error", case, field, "Gold source URL must start with https://www.gov.uk/.")
        if not source.has_snippet:
            add_issue(issues, "error", case, field, "Gold source must include supporting_snippet.")


def validate_evidence_first_claim(*, case: EvaluationCase, issues: list[ValidationIssue]) -> None:
    notes = case.notes.lower()
    tags = {tag.lower() for tag in case.tags}
    evidence_first = any(marker in notes for marker in EVIDENCE_FIRST_MARKERS)
    if "govuk-evidence" not in tags:
        add_issue(issues, "warning", case, "tags", "Case should include the govuk-evidence tag.")
    if not evidence_first:
        add_issue(
            issues,
            "warning",
            case,
            "notes",
            "No explicit metadata claim that the question was written after selecting GOV.UK evidence.",
        )


def validate_expected_workflow_labels(
    *,
    case: EvaluationCase,
    issues: list[ValidationIssue],
    require_workflow: bool,
) -> None:
    if not case.expected_tool and require_workflow:
        add_issue(issues, "warning", case, "expected_tool", "Expected tool/action label is missing.")
    elif case.expected_tool and case.expected_tool not in CANONICAL_TOOL_ACTION_LABELS:
        add_issue(
            issues,
            "error",
            case,
            "expected_tool",
            "Expected tool/action must be one of: " + ", ".join(sorted(CANONICAL_TOOL_ACTION_LABELS)),
        )
    if not case.expected_reflection_verdict and require_workflow:
        add_issue(issues, "warning", case, "expected_reflection_verdict", "Expected reflection verdict is missing.")
    elif case.expected_reflection_verdict and case.expected_reflection_verdict not in CANONICAL_REFLECTION_VERDICTS:
        add_issue(
            issues,
            "error",
            case,
            "expected_reflection_verdict",
            "Expected reflection verdict must be one of: " + ", ".join(sorted(CANONICAL_REFLECTION_VERDICTS)),
        )
    if not case.expected_next_action and require_workflow:
        add_issue(issues, "warning", case, "expected_next_action", "Expected next action is missing.")
    elif case.expected_next_action and case.expected_next_action not in CANONICAL_NEXT_ACTIONS:
        add_issue(
            issues,
            "error",
            case,
            "expected_next_action",
            "Expected next action must be one of: " + ", ".join(sorted(CANONICAL_NEXT_ACTIONS)),
        )


def build_validation_result(
    *,
    cases_path: Path,
    dataset_role: str,
    cases: list[EvaluationCase],
    issues: list[ValidationIssue],
    base_cases_path: Path | None,
) -> dict[str, Any]:
    issue_rows = [issue.to_json() for issue in issues]
    severity_counts = Counter(issue.severity for issue in issues)
    answer_types = Counter(case.acceptable_answer_type for case in cases)
    perturbation_types = Counter(case.perturbation_type for case in cases if case.perturbation_type)
    govuk_source_total = sum(len(case.gold_sources) for case in cases)
    govuk_source_ok = sum(1 for case in cases for source in case.gold_sources if source.is_govuk)
    snippet_ok = sum(1 for case in cases for source in case.gold_sources if source.has_snippet)
    evidence_first_claimed = sum(
        1
        for case in cases
        if any(marker in case.notes.lower() for marker in EVIDENCE_FIRST_MARKERS)
    )
    return {
        "generated_at": datetime.now(UTC).isoformat(),
        "dataset_role": dataset_role,
        "cases_path": str(cases_path),
        "base_cases_path": str(base_cases_path) if base_cases_path else None,
        "case_count": len(cases),
        "answer_type_counts": dict(sorted(answer_types.items())),
        "perturbation_type_counts": dict(sorted(perturbation_types.items())),
        "govuk_source_total": govuk_source_total,
        "govuk_source_url_ok": govuk_source_ok,
        "supporting_snippet_ok": snippet_ok,
        "evidence_first_claimed_count": evidence_first_claimed,
        "error_count": severity_counts.get("error", 0),
        "warning_count": severity_counts.get("warning", 0),
        "issues": issue_rows,
    }


def add_issue(
    issues: list[ValidationIssue],
    severity: str,
    case: EvaluationCase,
    field: str,
    message: str,
) -> None:
    issues.append(ValidationIssue(severity=severity, case_id=case.id, field=field, message=message))


def write_validation_outputs(*, result: dict[str, Any], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "dataset_validation.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (output_dir / "dataset_validation.md").write_text(render_validation_markdown(result), encoding="utf-8")


def render_validation_markdown(result: dict[str, Any]) -> str:
    lines = [
        "# Dataset Validation",
        "",
        f"- Dataset role: `{result['dataset_role']}`",
        f"- Cases: {result['case_count']}",
        f"- Errors: {result['error_count']}",
        f"- Warnings: {result['warning_count']}",
        f"- GOV.UK source URLs: {result['govuk_source_url_ok']}/{result['govuk_source_total']}",
        f"- Supporting snippets: {result['supporting_snippet_ok']}/{result['govuk_source_total']}",
        f"- Evidence-first metadata claims: {result['evidence_first_claimed_count']}/{result['case_count']}",
        "",
        "## Answer Types",
        "",
        markdown_table([{"answer_type": key, "count": value} for key, value in result["answer_type_counts"].items()]),
        "",
    ]
    if result["perturbation_type_counts"]:
        lines.extend(
            [
                "## Perturbation Types",
                "",
                markdown_table(
                    [
                        {"perturbation_type": key, "count": value}
                        for key, value in result["perturbation_type_counts"].items()
                    ]
                ),
                "",
            ]
        )
    if result["issues"]:
        lines.extend(["## Issues", "", markdown_table(result["issues"]), ""])
    return "\n".join(lines)


def markdown_table(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return "No rows."
    fields = list(rows[0])
    lines = [
        "| " + " | ".join(fields) + " |",
        "| " + " | ".join("---" for _ in fields) + " |",
    ]
    for row in rows:
        lines.append("| " + " | ".join(display(row.get(field)) for field in fields) + " |")
    return "\n".join(lines)


def display(value: Any) -> str:
    if value is None:
        return "N/A"
    return str(value).replace("|", "\\|")
