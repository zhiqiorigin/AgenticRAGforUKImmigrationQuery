from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


TOP_CATEGORY_SLUGS = [
    "what-you-need-to-do",
    "tourist-short-stay-visas",
    "work-visas",
    "student-visas",
    "family-visas",
    "eu-eea-swiss",
    "ukrainian-nationals",
    "commonwealth-british-nationals-overseas",
    "settle-in-the-uk",
    "asylum",
    "immigration-appeals",
    "arriving-in-the-uk",
]

DEFAULT_START_URL = "https://www.gov.uk/browse/visas-immigration"

DIRECT_ROUTE_SEEDS = {
    "ukrainian-nationals": [
        "https://www.gov.uk/guidance/applying-to-the-ukraine-permission-extension-scheme",
    ],
}

SCRAPY_SETTINGS = {
    "DOWNLOAD_DELAY": 1,
    "USER_AGENT": "Mozilla/5.0 (UKImmigrationCompassGovUkResearchBot/1.0)",
    "DEFAULT_REQUEST_HEADERS": {
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Encoding": "gzip, deflate",
    },
    "DEPTH_LIMIT": 4,
    "CLOSESPIDER_PAGECOUNT": 1200,
}


@dataclass
class SpiderOptions:
    use_mongodb: bool
    output_file: Path
    max_branch_depth: int = 3
    max_top_categories: int = len(TOP_CATEGORY_SLUGS)


def default_extraction_dir() -> Path:
    return Path(__file__).resolve().parents[5] / "data" / "extraction"


def default_raw_output_file() -> Path:
    return default_extraction_dir() / "raw" / "govuk_pages.jsonl"


def parse_bool(value: str | bool | None) -> bool:
    return str(value).lower() in {"1", "true", "yes", "y"}


def build_options(
    use_mongodb: str | bool = "false",
    output_file: str | Path | None = None,
    max_branch_depth: int = 3,
    max_top_categories: int | None = None,
) -> SpiderOptions:
    return SpiderOptions(
        use_mongodb=parse_bool(use_mongodb),
        output_file=Path(output_file).resolve() if output_file else default_raw_output_file(),
        max_branch_depth=max_branch_depth,
        max_top_categories=max_top_categories or len(TOP_CATEGORY_SLUGS),
    )
