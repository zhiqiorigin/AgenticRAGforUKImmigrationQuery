from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.ingestion.govuk.extraction.crawler.config import default_extraction_dir, default_raw_output_file
from app.ingestion.govuk.extraction.html_to_text import convert_html_jsonl_to_text


@dataclass
class ExtractionPaths:
    raw_output_file: Path
    text_output_file: Path


def default_text_output_file() -> Path:
    return default_extraction_dir() / "text" / "govuk_pages_text.jsonl"


def build_extraction_paths(
    raw_output_file: str | Path | None = None,
    text_output_file: str | Path | None = None,
) -> ExtractionPaths:
    return ExtractionPaths(
        raw_output_file=Path(raw_output_file).resolve() if raw_output_file else default_raw_output_file(),
        text_output_file=Path(text_output_file).resolve() if text_output_file else default_text_output_file(),
    )


def crawl_govuk_pages(
    output_file: str | Path | None = None,
    use_mongodb: bool = False,
    max_branch_depth: int = 3,
    max_top_categories: int | None = None,
) -> Path:
    from app.ingestion.govuk.extraction.crawler.run import run_spider

    paths = build_extraction_paths(raw_output_file=output_file)
    run_spider(
        output_file=paths.raw_output_file,
        use_mongodb=use_mongodb,
        max_branch_depth=max_branch_depth,
        max_top_categories=max_top_categories,
    )
    return paths.raw_output_file


def convert_govuk_html_to_text(
    input_file: str | Path,
    output_file: str | Path | None = None,
    min_chars: int = 120,
) -> dict:
    input_path = Path(input_file).resolve()
    output_path = Path(output_file).resolve() if output_file else default_text_output_file()
    return convert_html_jsonl_to_text(input_path=input_path, output_path=output_path, min_chars=min_chars)


def run_extraction_pipeline(
    raw_output_file: str | Path | None = None,
    text_output_file: str | Path | None = None,
    use_mongodb: bool = False,
    max_branch_depth: int = 3,
    max_top_categories: int | None = None,
    min_chars: int = 120,
) -> dict:
    paths = build_extraction_paths(raw_output_file=raw_output_file, text_output_file=text_output_file)
    crawl_govuk_pages(
        output_file=paths.raw_output_file,
        use_mongodb=use_mongodb,
        max_branch_depth=max_branch_depth,
        max_top_categories=max_top_categories,
    )
    conversion = convert_html_jsonl_to_text(
        input_path=paths.raw_output_file,
        output_path=paths.text_output_file,
        min_chars=min_chars,
    )
    return {
        "raw_output_file": str(paths.raw_output_file),
        "text_output_file": str(paths.text_output_file),
        "conversion": conversion,
    }

