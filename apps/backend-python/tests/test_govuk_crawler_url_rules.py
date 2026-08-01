import pytest
from scrapy.http import HtmlResponse

from app.ingestion.govuk.extraction.crawler.spider import GovUkSpider, SafeSelectorResponse
from app.ingestion.govuk.extraction.crawler.url_rules import (
    extract_second_level_links,
    is_strict_second_level_candidate,
    should_follow,
)


def test_what_you_need_to_do_keeps_right_to_rent_service_page():
    assert (
        is_strict_second_level_candidate(
            "/prove-right-to-rent",
            "/browse/visas-immigration/what-you-need-to-do",
        )
        is True
    )


def test_what_you_need_to_do_still_rejects_unrelated_help_pages():
    assert (
        is_strict_second_level_candidate(
            "/help/cookies",
            "/browse/visas-immigration/what-you-need-to-do",
        )
        is False
    )


@pytest.mark.parametrize(
    ("path", "root"),
    [
        ("/global-talent", "/browse/visas-immigration/work-visas"),
        (
            "/guidance/applying-to-the-ukraine-permission-extension-scheme",
            "/browse/visas-immigration/ukrainian-nationals",
        ),
        (
            "/indefinite-leave-to-remain-tier-2-t2-skilled-worker-visa",
            "/browse/visas-immigration/settle-in-the-uk",
        ),
    ],
)
def test_immigration_route_paths_do_not_need_to_repeat_the_category_slug(path, root):
    assert is_strict_second_level_candidate(path, root) is True


def test_unrelated_guidance_page_is_not_an_immigration_route_candidate():
    assert (
        is_strict_second_level_candidate(
            "/guidance/teacher-training",
            "/browse/visas-immigration/work-visas",
        )
        is False
    )


def test_related_cross_branch_link_is_followed_within_depth_budget():
    assert should_follow(
        "https://www.gov.uk/prove-right-to-rent",
        max_branch_depth=3,
        top_root="https://www.gov.uk/browse/visas-immigration/what-you-need-to-do",
        next_level=3,
        branch_root="https://www.gov.uk/prove-right-to-work",
    ) is True


def test_cross_branch_follow_still_rejects_unrelated_and_over_depth_links():
    kwargs = {
        "max_branch_depth": 3,
        "top_root": "https://www.gov.uk/browse/visas-immigration/what-you-need-to-do",
        "branch_root": "https://www.gov.uk/prove-right-to-work",
    }

    assert should_follow("https://www.gov.uk/help/cookies", next_level=3, **kwargs) is False
    assert should_follow("https://www.gov.uk/prove-right-to-rent", next_level=4, **kwargs) is False


def test_translated_and_interactive_form_pages_are_not_followed():
    kwargs = {
        "max_branch_depth": 3,
        "top_root": "https://www.gov.uk/browse/visas-immigration/ukrainian-nationals",
        "branch_root": "https://www.gov.uk/guidance/applying-to-the-ukraine-permission-extension-scheme",
        "next_level": 3,
    }

    assert (
        should_follow(
            "https://www.gov.uk/guidance/applying-to-the-ukraine-permission-extension-scheme.uk",
            **kwargs,
        )
        is False
    )
    assert (
        should_follow(
            "https://www.gov.uk/guidance/applying-to-the-ukraine-permission-extension-scheme.ru",
            **kwargs,
        )
        is False
    )
    assert (
        should_follow(
            "https://www.gov.uk/check-uk-visa/y",
            max_branch_depth=3,
            top_root="https://www.gov.uk/browse/visas-immigration/student-visas",
            branch_root="https://www.gov.uk/check-uk-visa",
            next_level=3,
        )
        is False
    )


def test_relevant_guidance_link_is_discovered_from_approved_category_page():
    response = SafeSelectorResponse(
        HtmlResponse(
            url="https://www.gov.uk/browse/visas-immigration/ukrainian-nationals",
            body=(
                b'<main><a href="/guidance/apply-to-stay-in-the-uk-under-the-'
                b'ukraine-permission-extension-scheme">Extend permission</a></main>'
            ),
            encoding="utf-8",
        )
    )

    assert extract_second_level_links(response, response.url) == [
        "https://www.gov.uk/guidance/apply-to-stay-in-the-uk-under-the-ukraine-permission-extension-scheme"
    ]


def test_spider_schedules_direct_route_seeds_for_sparse_category_pages():
    response = SafeSelectorResponse(
        HtmlResponse(
            url="https://www.gov.uk/browse/visas-immigration",
            body=(
                b'<main><a href="/browse/visas-immigration/ukrainian-nationals">'
                b"Ukrainian nationals</a></main>"
            ),
            encoding="utf-8",
        )
    )

    spider = GovUkSpider(max_top_categories=12)
    requests = list(spider.parse(response))
    urls = [request.url for request in requests]

    assert "https://www.gov.uk/browse/visas-immigration/ukrainian-nationals" in urls
    assert (
        "https://www.gov.uk/guidance/applying-to-the-ukraine-permission-extension-scheme"
        in urls
    )
