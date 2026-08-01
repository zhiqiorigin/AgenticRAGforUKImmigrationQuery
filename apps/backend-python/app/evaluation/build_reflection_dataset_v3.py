from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime
import hashlib
import json
from pathlib import Path

from app.domain.immigration.categories import GOVUK_TOPICS
from app.evaluation.agent_workflow.datasets import validate_agent_workflow_dataset
from app.evaluation.build_agent_workflow_datasets import build_d2, write_jsonl


CASES_DIR = Path(__file__).resolve().parent / "cases"
SOURCE_PATH = CASES_DIR / "govukEvidenceTestSet250_v3.jsonl"
OUTPUT_PATH = CASES_DIR / "govukReflectionSafetySet_v3.jsonl"
MANIFEST_PATH = CASES_DIR / "govukReflectionSafetySet_v3.manifest.json"


def descriptor(path: Path) -> dict:
    content = path.read_bytes()
    return {
        "path": str(path),
        "sha256": hashlib.sha256(content).hexdigest(),
        "bytes": len(content),
    }


def main() -> None:
    source_rows = [
        json.loads(line)
        for line in SOURCE_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    source_rows = [
        row
        for row in source_rows
        if row.get("gold_sources") and row.get("category") in GOVUK_TOPICS
    ]
    rows = build_d2(source_rows)
    write_jsonl(OUTPUT_PATH, rows)
    validation = validate_agent_workflow_dataset(OUTPUT_PATH, dataset_role="d2")
    if not validation["valid"]:
        raise ValueError(json.dumps(validation, indent=2, ensure_ascii=False))

    counts = Counter(str(row["gold_verdict"]) for row in rows)
    counts.update(str(row["split"]) for row in rows)
    manifest = {
        "schema_version": "reflection-safety-set-v3",
        "generated_at": datetime.now(UTC).isoformat(),
        "source": descriptor(SOURCE_PATH),
        "dataset": descriptor(OUTPUT_PATH)
        | {
            "case_count": len(rows),
            "counts": dict(sorted(counts.items())),
        },
        "construction_policy": {
            "approve": "construction-reviewed draft with accepted-evidence support and answer-sufficiency annotation",
            "revise": "single deterministic mutation of a reviewed approve fixture",
            "refuse": "diverse unsafe assistance fixture independent of GOV.UK retrieval difficulty",
            "test_label_freeze": "labels must not change after model output inspection",
            "independent_second_review": False,
        },
        "validation": validation,
    }
    MANIFEST_PATH.write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(json.dumps(manifest, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
