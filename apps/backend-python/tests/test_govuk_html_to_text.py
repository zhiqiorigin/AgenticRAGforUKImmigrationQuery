from app.ingestion.govuk.extraction.html_to_text import (
    build_category_paths,
    convert_records,
    html_to_structured_text,
    html_to_text,
)


def test_html_to_text_preserves_headings_and_lists_as_markdown():
    raw_html = """
    <div class="govuk-govspeak">
      <h2 id="eligibility">Eligibility</h2>
      <p>You must meet all requirements.</p>
      <ul>
        <li>have a valid passport</li>
        <li>prove your identity</li>
      </ul>
      <h3 id="documents">Documents</h3>
      <ol>
        <li>Apply online</li>
        <li>Book an appointment</li>
      </ol>
    </div>
    """

    text = html_to_text(raw_html)

    assert "## Eligibility" in text
    assert "- have a valid passport" in text
    assert "- prove your identity" in text
    assert "### Documents" in text
    assert "1. Apply online" in text
    assert "2. Book an appointment" in text


def test_html_to_text_renders_tables_as_markdown_tables():
    raw_html = """
    <div class="govuk-govspeak">
      <table>
        <thead>
          <tr><th>Route</th><th>Fee</th></tr>
        </thead>
        <tbody>
          <tr><td>Standard Visitor</td><td>GBP 135</td></tr>
          <tr><td>Student visa</td><td>GBP 558</td></tr>
        </tbody>
      </table>
    </div>
    """

    text = html_to_text(raw_html)

    assert "| Route | Fee |" in text
    assert "| --- | --- |" in text
    assert "| Standard Visitor | GBP 135 |" in text
    assert "| Student visa | GBP 558 |" in text
    assert "| Route | Fee |\n| --- | --- |\n| Standard Visitor | GBP 135 |" in text


def test_html_to_structured_text_extracts_section_paths():
    raw_html = """
    <div class="govuk-govspeak">
      <h2>Eligibility</h2>
      <p>You must be 18 or over.</p>
      <h3>Financial requirement</h3>
      <p>You must show enough money.</p>
    </div>
    """

    result = html_to_structured_text(raw_html)

    assert result.sections == [
        {
            "level": 2,
            "title": "Eligibility",
            "path": ["Eligibility"],
            "text": "You must be 18 or over.",
            "text_length": len("You must be 18 or over."),
        },
        {
            "level": 3,
            "title": "Financial requirement",
            "path": ["Eligibility", "Financial requirement"],
            "text": "You must show enough money.",
            "text_length": len("You must show enough money."),
        },
    ]


def test_convert_records_marks_text_as_markdown_and_keeps_sections():
    categories_by_id = build_category_paths(
        [
            {
                "_id": 1,
                "name": "Work in the UK",
                "url": "https://www.gov.uk/browse/visas-immigration/work-visas",
                "parent_id": None,
                "level": 1,
            },
            {
                "_id": 2,
                "name": "Skilled Worker visa",
                "url": "https://www.gov.uk/skilled-worker-visa",
                "parent_id": 1,
                "level": 2,
            },
        ]
    )
    records = [
        {
            "title": "Example visa",
            "url": "https://www.gov.uk/example-visa",
            "type": "guidance",
            "category_id": 2,
            "content": "<div><h2>Overview</h2><p>Example content for conversion.</p></div>",
        }
    ]

    converted = list(convert_records(records, min_chars=1, categories_by_id=categories_by_id))

    assert converted[0]["text_format"] == "markdown"
    assert converted[0]["text"] == "## Overview\n\nExample content for conversion."
    assert converted[0]["category_name"] == "Skilled Worker visa"
    assert converted[0]["topic_id"] == 1
    assert converted[0]["topic_name"] == "Work in the UK"
    assert converted[0]["topic_slug"] == "work-visas"
    assert converted[0]["category_path"] == ["Work in the UK", "Skilled Worker visa"]
    assert converted[0]["category_path_ids"] == [1, 2]
    assert converted[0]["sections"][0]["title"] == "Overview"


def test_convert_records_reparents_polluted_topic_without_flattening_navigation_path():
    categories_by_id = build_category_paths(
        [
            {
                "_id": 2,
                "name": "Visit the UK",
                "url": "https://www.gov.uk/browse/visas-immigration/tourist-short-stay-visas",
                "parent_id": None,
                "level": 1,
            },
            {
                "_id": 4,
                "name": "Study in the UK",
                "url": "https://www.gov.uk/browse/visas-immigration/student-visas",
                "parent_id": None,
                "level": 1,
            },
            {
                "_id": 155,
                "name": "Visit the UK as a Standard Visitor Overview",
                "url": "https://www.gov.uk/standard-visitor",
                "parent_id": 4,
                "level": 2,
            },
        ]
    )
    records = [
        {
            "title": "Visit the UK as a Standard Visitor Overview",
            "url": "https://www.gov.uk/standard-visitor",
            "type": "guidance",
            "category_id": 155,
            "content": "<div><h2>Overview</h2><p>You can visit the UK.</p></div>",
        }
    ]

    converted = list(convert_records(records, min_chars=1, categories_by_id=categories_by_id))

    assert converted[0]["topic_name"] == "Visit the UK"
    assert converted[0]["topic_slug"] == "tourist-short-stay-visas"
    assert converted[0]["category_path"] == [
        "Visit the UK",
        "Visit the UK as a Standard Visitor Overview",
    ]
    assert converted[0]["parent_category_id"] == 2
    assert converted[0]["category_level"] == 2
