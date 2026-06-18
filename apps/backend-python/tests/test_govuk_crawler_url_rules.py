from app.ingestion.govuk.extraction.crawler.url_rules import is_strict_second_level_candidate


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
