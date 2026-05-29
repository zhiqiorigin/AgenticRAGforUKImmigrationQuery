from __future__ import annotations

import argparse
from pathlib import Path

from app.evaluation.pipelines.score_outputs import DEFAULT_EVALUATION_OUTPUT_DIR, score_existing_outputs
from app.evaluation.pipelines.system_outputs import default_run_id_from_path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Step 2: score previously generated system outputs.")
    parser.add_argument("--input-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_EVALUATION_OUTPUT_DIR)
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
    parser.add_argument("--seed", type=int, default=7)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    score_dir = score_existing_outputs(
        input_dir=args.input_dir,
        output_dir=args.output_dir,
        run_id=args.output_name or args.run_id or default_run_id_from_path(args.input_dir),
        seed=args.seed,
    )
    print(f"\nWrote scored outputs to: {score_dir}")


if __name__ == "__main__":
    main()
