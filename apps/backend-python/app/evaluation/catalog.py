from __future__ import annotations

from dataclasses import dataclass
from typing import Literal


ExperimentTier = Literal["formal", "supporting", "diagnostic", "legacy"]


@dataclass(frozen=True)
class DatasetEntry:
    key: str
    tier: ExperimentTier
    file_name: str
    purpose: str
    thesis_section: str | None = None


DATASETS = (
    DatasetEntry(
        "E1",
        "formal",
        "govukEvidenceTestSet250_v3.jsonl",
        "retrieval, RAGAS, and efficiency",
        "5.2, 5.3b, 5.5",
    ),
    DatasetEntry(
        "O1",
        "formal",
        "govukObjectiveAnswerAccuracySet_v2.jsonl",
        "topic-balanced deterministic objective-answer accuracy (72 cases)",
        "5.3a",
    ),
    DatasetEntry(
        "O1-MC",
        "supporting",
        "govukObjectiveMultipleChoiceSet_v1.jsonl",
        "four-option diagnostic derived from O1 v2 (72 cases; not held-out)",
        "5.3a supplement",
    ),
    DatasetEntry(
        "O1-MC-150",
        "supporting",
        "govukObjectiveMultipleChoiceSet_v2_150.jsonl",
        "150-case four-option objective diagnostic (72 O1 facts plus 78 evidence-derived facts; not held-out)",
        "5.3a supplement",
    ),
    DatasetEntry(
        "D1",
        "formal",
        "govukAgent1RouteRewriteSet_v2.jsonl",
        "Agent 1 route and rewrite evaluation",
        "5.4",
    ),
    DatasetEntry(
        "D2",
        "formal",
        "govukReflectionSafetySet_v4.jsonl",
        "v3-preserving extended isolated Reflection evaluation (140 test cases)",
        "5.4",
    ),
    DatasetEntry(
        "E2",
        "diagnostic",
        "govukScenarioControlSet.jsonl",
        "legacy response-control diagnostics",
    ),
    DatasetEntry(
        "D3",
        "diagnostic",
        "govukThreeAgentWorkflowSet_v2.jsonl",
        "integrated workflow tracing; not a thesis table",
    ),
    DatasetEntry(
        "E1-old",
        "legacy",
        "govukEvidenceTestSet.jsonl / govukEvidenceTestSet250_v2.jsonl",
        "superseded evidence-set versions",
    ),
    DatasetEntry(
        "Fee-old",
        "legacy",
        "govukFeeAccuracyTestSet_v3.jsonl",
        "superseded by O1 objective accuracy",
    ),
    DatasetEntry(
        "Robustness-old",
        "legacy",
        "govukEvidenceRobustness*.jsonl",
        "removed from the formal Chapter 5 design",
    ),
    DatasetEntry(
        "Agent-v1",
        "legacy",
        "govukAgent1RouteRewriteSet_v1.jsonl / govukReflectionSafetySet_v1.jsonl",
        "superseded Agent dataset versions",
    ),
)


def render_catalog() -> str:
    lines = [
        "Evaluation dataset catalog",
        "",
        "Tier        Key             Thesis       File / purpose",
        "----------- --------------- ------------ ----------------------------------------",
    ]
    for item in DATASETS:
        thesis = item.thesis_section or "-"
        lines.append(
            f"{item.tier:<11} {item.key:<15} {thesis:<12} "
            f"{item.file_name} - {item.purpose}"
        )
    return "\n".join(lines)
