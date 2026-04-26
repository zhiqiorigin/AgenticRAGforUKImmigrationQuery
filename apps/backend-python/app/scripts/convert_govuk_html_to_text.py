from __future__ import annotations

import argparse

from app.ingestion.govuk.extraction.service import convert_govuk_html_to_text


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Convert extracted GOV.UK HTML JSONL to cleaned text JSONL.")
    parser.add_argument("--input", required=True, help="Raw HTML JSONL input path.")
    parser.add_argument("--output", default=None, help="Clean text JSONL output path.")
    parser.add_argument("--min-chars", type=int, default=120)
    return parser


def main() -> None:
    args = build_parser().parse_args()
    result = convert_govuk_html_to_text(
        input_file=args.input,
        output_file=args.output,
        min_chars=args.min_chars,
    )
    print(f"Input records: {result['input_records']}")
    print(f"Output records: {result['output_records']}")
    print(f"Saved text JSONL to: {result['output_path']}")


if __name__ == "__main__":
    main()

