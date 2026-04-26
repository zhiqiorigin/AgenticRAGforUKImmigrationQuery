from __future__ import annotations

import argparse

from app.ingestion.govuk.extraction.service import run_extraction_pipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Crawl GOV.UK immigration pages and convert extracted HTML JSONL to text JSONL."
    )
    parser.add_argument("--raw-output", default=None, help="Raw HTML JSONL output path.")
    parser.add_argument("--text-output", default=None, help="Clean text JSONL output path.")
    parser.add_argument("--use-mongodb", action="store_true", help="Store crawler results in MongoDB instead of JSONL.")
    parser.add_argument("--max-branch-depth", type=int, default=3)
    parser.add_argument("--max-top-categories", type=int, default=None)
    parser.add_argument("--min-chars", type=int, default=120)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = run_extraction_pipeline(
        raw_output_file=args.raw_output,
        text_output_file=args.text_output,
        use_mongodb=args.use_mongodb,
        max_branch_depth=args.max_branch_depth,
        max_top_categories=args.max_top_categories,
        min_chars=args.min_chars,
    )
    print(f"Raw HTML JSONL: {result['raw_output_file']}")
    print(f"Text JSONL: {result['text_output_file']}")
    print(f"Input records: {result['conversion']['input_records']}")
    print(f"Output records: {result['conversion']['output_records']}")


if __name__ == "__main__":
    main()

