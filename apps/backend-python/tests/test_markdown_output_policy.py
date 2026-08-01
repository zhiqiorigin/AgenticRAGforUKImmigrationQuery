from app.core.agent_v2.contracts import DraftAnswer
from app.core.agent_v2.policies.markdown_output import MarkdownOutputPolicy


def test_markdown_output_policy_expands_heading_and_inline_items():
    policy = MarkdownOutputPolicy()
    draft = DraftAnswer(
        answer_type="direct",
        answer=(
            "## Always required - A current passport "
            "- A Confirmation of Acceptance for Studies"
        ),
    )

    normalized, applied = policy.apply(draft)

    assert applied is True
    assert normalized.answer == (
        "## Always required\n\n"
        "- A current passport\n"
        "- A Confirmation of Acceptance for Studies"
    )
    assert MarkdownOutputPolicy.warning_code in normalized.warnings


def test_markdown_output_policy_expands_intro_and_inline_bullet_glyphs():
    policy = MarkdownOutputPolicy()
    draft = DraftAnswer(
        answer_type="direct",
        answer="You may also need: • proof of funds • a valid ATAS certificate",
    )

    normalized, applied = policy.apply(draft)

    assert applied is True
    assert normalized.answer == (
        "You may also need:\n\n"
        "- proof of funds\n"
        "- a valid ATAS certificate"
    )


def test_markdown_output_policy_expands_inline_asterisk_list_line():
    policy = MarkdownOutputPolicy()
    draft = DraftAnswer(
        answer_type="direct",
        answer="* A current passport * A CAS from your course provider",
    )

    normalized, applied = policy.apply(draft)

    assert applied is True
    assert normalized.answer == (
        "- A current passport\n"
        "- A CAS from your course provider"
    )


def test_markdown_output_policy_separates_consecutive_list_sections():
    policy = MarkdownOutputPolicy()
    draft = DraftAnswer(
        answer_type="direct",
        answer=(
            "## Always required - A passport - A CAS\n"
            "## Depending on your circumstances - Proof of funds - An ATAS certificate"
        ),
    )

    normalized, applied = policy.apply(draft)

    assert applied is True
    assert normalized.answer == (
        "## Always required\n\n"
        "- A passport\n"
        "- A CAS\n\n"
        "## Depending on your circumstances\n\n"
        "- Proof of funds\n"
        "- An ATAS certificate"
    )


def test_markdown_output_policy_preserves_valid_markdown_and_fenced_code():
    policy = MarkdownOutputPolicy()
    answer = (
        "Use **bold** and *emphasis* normally.\n\n"
        "- Existing item\n\n"
        "```text\n"
        "## Heading - not a list\n"
        "```"
    )
    draft = DraftAnswer(answer_type="direct", answer=answer)

    normalized, applied = policy.apply(draft)

    assert applied is False
    assert normalized is draft
