# Analysis

The current `govukEvidenceTestSet.jsonl` has 60 cases. The evaluation loader expects JSONL with:

- `id`, `question`, `category`, `intent`, `difficulty`, `tags`
- direct-answer control fields such as `acceptable_answer_type`, `expected_tool`, `expected_reflection_verdict`, `expected_next_action`
- `gold_answer_points`
- `gold_sources`
- `retrieval_relevant_sources`

`tests/test_research_evaluation.py` currently asserts the set length is 60 and that every case uses canonical `GOVUK_TOPICS` categories with at least two gold and retrieval-relevant sources.

The repository already contains local GOV.UK extraction data in `apps/backend-python/data/extraction/text/govuk_pages_text_v2.jsonl`. It includes official page URLs, titles, topic slugs, and extracted section text. Using this source keeps the expansion reproducible without relying on live network state.

Risk:

- Automatically generated questions can be too generic. The generator should include route/page and section context in each question.
- Some extracted text contains mojibake from earlier ingestion. The generator should prefer readable lines and avoid obvious corrupted characters where possible.
- Retrieval diagnostics may depend on snippet text overlap. Snippets should stay close to the extracted page text.
