from __future__ import annotations

from urllib.parse import urljoin

import scrapy
import lxml.html
from scrapy.exceptions import NotSupported
from scrapy.http import TextResponse
from scrapy.selector import Selector

from app.ingestion.govuk.extraction.crawler.config import (
    DEFAULT_START_URL,
    DIRECT_ROUTE_SEEDS,
    SCRAPY_SETTINGS,
    TOP_CATEGORY_SLUGS,
    build_options,
)
from app.ingestion.govuk.extraction.crawler.storage import PageStorage
from app.ingestion.govuk.extraction.crawler.url_rules import (
    extract_second_level_links,
    extract_top_categories,
    normalize_url,
    should_follow,
)


class SafeSelectorResponse:
    def __init__(self, response: TextResponse):
        self.url = response.url
        self.encoding = "utf-8"
        self.text = response.body.decode("utf-8", errors="replace")
        self.text = self.text.replace("b'utf8'", "utf-8").replace('b"utf8"', "utf-8")
        root = lxml.html.fromstring(self.text)
        self._selector = Selector(root=root, type="html")

    def css(self, query: str):
        return self._selector.css(query)


class GovUkSpider(scrapy.Spider):
    name = "govuk_filtered"

    top_category_slugs = TOP_CATEGORY_SLUGS
    start_urls = [DEFAULT_START_URL]
    custom_settings = SCRAPY_SETTINGS

    def __init__(
        self,
        use_mongodb="false",
        output_file=None,
        max_branch_depth=3,
        max_top_categories=None,
        *args,
        **kwargs,
    ):
        super().__init__(*args, **kwargs)
        self.visited = set()

        options = build_options(
            use_mongodb=use_mongodb,
            output_file=output_file,
            max_branch_depth=int(max_branch_depth),
            max_top_categories=int(max_top_categories) if max_top_categories else None,
        )
        self.max_branch_depth = options.max_branch_depth
        self.max_top_categories = options.max_top_categories
        self.storage = PageStorage(options.use_mongodb, options.output_file)

    def _normalize_response_encoding(self, response: TextResponse):
        try:
            response.css("title::text").get()
            return response
        except LookupError:
            self.logger.warning(
                "Invalid response encoding '%s' detected for %s; fallback to utf-8",
                response.encoding,
                response.url,
            )
            return SafeSelectorResponse(response)

    def parse(self, response):
        if isinstance(response, TextResponse):
            response = self._normalize_response_encoding(response)

        top_categories = extract_top_categories(response, self.top_category_slugs)
        for item in top_categories[: self.max_top_categories]:
            category_id = self.storage.save_category(item["name"], item["url"], parent=None, level=1)
            yield scrapy.Request(
                item["url"],
                callback=self.parse_page,
                cb_kwargs={
                    "parent": category_id,
                    "level": 1,
                    "top_root": item["url"],
                },
            )

            slug = item["url"].rstrip("/").rsplit("/", 1)[-1]
            for seed_url in DIRECT_ROUTE_SEEDS.get(slug, []):
                yield scrapy.Request(
                    seed_url,
                    callback=self.parse_page,
                    cb_kwargs={
                        "parent": category_id,
                        "level": 2,
                        "top_root": item["url"],
                        "branch_root": seed_url,
                    },
                )

    def classify_page(self, response):
        text = response.text.lower()
        has_content = bool(response.css(".govuk-govspeak"))
        has_start_button = bool(response.css("a.govuk-button"))

        if has_start_button and "apply" in text:
            return "process"

        if "immigration rules" in text:
            return "rules"

        if has_content and any(
            keyword in text
            for keyword in [
                "eligibility",
                "requirements",
                "documents",
                "cost",
                "salary",
                "apply for",
            ]
        ):
            return "guidance"

        return "other"

    def parse_page(self, response, parent, level=1, top_root=None, branch_root=None):
        if not isinstance(response, TextResponse):
            return

        response = self._normalize_response_encoding(response)

        try:
            _ = response.text
        except NotSupported:
            return

        url = response.url
        if not should_follow(
            url,
            max_branch_depth=self.max_branch_depth,
            top_root=top_root,
            next_level=level,
            branch_root=branch_root,
        ):
            return

        if url in self.visited:
            return
        self.visited.add(url)

        title_parts = response.css("h1::text, h1 *::text").getall()
        title = " ".join(text.strip() for text in title_parts if text and text.strip())
        if not title:
            fallback = response.css("title::text").get()
            title = fallback.strip() if fallback else url

        page_type = self.classify_page(response)
        category_id = self.storage.save_category(title, url, parent, level=level)

        content_html = response.css(".govuk-govspeak").get()
        if not content_html:
            content_html = response.css("main").get()

        is_branch_overview = level == 2 and branch_root and url == branch_root
        if content_html and (level == 3 or is_branch_overview):
            stored_type = page_type if page_type in ["guidance", "rules", "process"] else "content"
            self.storage.save_guidance_or_rules_page(
                title=title,
                url=url,
                content_html=content_html,
                page_type=stored_type,
                category_id=category_id,
            )

        if level == 1:
            for child_url in extract_second_level_links(response, top_root):
                yield scrapy.Request(
                    child_url,
                    callback=self.parse_page,
                    cb_kwargs={
                        "parent": category_id,
                        "level": 2,
                        "top_root": top_root,
                        "branch_root": child_url,
                    },
                )
            return

        links = response.css("main a::attr(href), .govuk-main-wrapper a::attr(href)").getall()
        for link in links:
            full_url = normalize_url(urljoin(response.url, link))
            next_level = level + 1
            if should_follow(
                full_url,
                max_branch_depth=self.max_branch_depth,
                top_root=top_root,
                next_level=next_level,
                branch_root=branch_root,
            ):
                yield scrapy.Request(
                    full_url,
                    callback=self.parse_page,
                    cb_kwargs={
                        "parent": category_id,
                        "level": next_level,
                        "top_root": top_root,
                        "branch_root": branch_root,
                    },
                )

    def closed(self, reason):
        if self.storage.use_mongodb:
            return

        pages_path, categories_path = self.storage.write_local_output()
        self.logger.info(
            "Saved %d pages to %s and %d categories to %s",
            len(self.storage.local_pages),
            str(pages_path),
            len(self.storage.local_categories),
            str(categories_path),
        )
