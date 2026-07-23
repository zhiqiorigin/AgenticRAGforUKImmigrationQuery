"""Normalize an existing objective evaluation run without repeating model calls."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "apps/backend-python"
if str(BACKEND) not in sys.path:
    sys.path.insert(0, str(BACKEND))

from app.evaluation.core.outputs import validate_frozen_outputs  # noqa: E402
from app.evaluation.core.scoring import (  # noqa: E402
    extract_objective_answer,
    objective_response_format_valid,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dataset", type=Path, required=True)
    parser.add_argument("--frozen-outputs", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    cases = {
        row["id"]: row
        for row in (
            json.loads(line)
            for line in args.dataset.read_text(encoding="utf-8-sig").splitlines()
            if line.strip()
        )
    }
    records = json.loads(args.frozen_outputs.read_text(encoding="utf-8-sig"))
    for record in records:
        case = cases[str(record["case_id"])]
        raw_answer = str(record.get("raw_answer") or record.get("answer") or "")
        answer_type = str(case.get("objective_answer_type") or "")
        options = {str(key).upper(): str(value) for key, value in case.get("options", {}).items()}
        predicted = extract_objective_answer(
            answer=raw_answer,
            answer_type=answer_type,
            options=options,
        )
        strict = objective_response_format_valid(
            answer=raw_answer,
            answer_type=answer_type,
            options=options,
        )
        record.update(
            {
                "raw_answer": raw_answer,
                "raw_answer_length": len(raw_answer),
                "answer": predicted or "",
                "answer_length": len(predicted or ""),
                "objective_predicted_answer": predicted,
                "objective_response_format_valid": strict,
                "objective_normalization_status": (
                    "strict" if strict else "normalized" if predicted else "unparseable"
                ),
            }
        )

    validation = validate_frozen_outputs(records)
    if validation["error_count"]:
        raise ValueError(validation)
    args.frozen_outputs.write_text(
        json.dumps(records, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    (args.frozen_outputs.parent / "output_contract_validation.json").write_text(
        json.dumps(validation, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )
    print(f"Normalized {len(records)} records")


if __name__ == "__main__":
    main()
