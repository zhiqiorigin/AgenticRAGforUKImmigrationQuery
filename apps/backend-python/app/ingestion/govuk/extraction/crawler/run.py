from __future__ import annotations

from pathlib import Path


def run_spider(
    output_file: str | Path | None = None,
    use_mongodb: bool = False,
    max_branch_depth: int = 3,
    max_top_categories: int | None = None,
) -> None:
    from scrapy.crawler import CrawlerProcess

    from app.ingestion.govuk.extraction.crawler.spider import GovUkSpider

    process = CrawlerProcess()
    process.crawl(
        GovUkSpider,
        use_mongodb=str(use_mongodb).lower(),
        output_file=str(output_file) if output_file else None,
        max_branch_depth=max_branch_depth,
        max_top_categories=max_top_categories,
    )
    process.start(stop_after_crawl=True, install_signal_handlers=False)

