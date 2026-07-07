# Plan

1. Expand the JSONL dataset directly from local GOV.UK extraction data.
2. Preserve existing 60 hand-authored cases.
3. Add cases `govuk_ev_061_*` through `govuk_ev_250_*`.
4. Copy selected snippets into both `gold_sources` and `retrieval_relevant_sources`.
5. Rewrite generated questions directly from the selected `gold_sources.supporting_snippet` facts rather than from page-title templates.
6. Update the size assertion from 60 to 250.
7. Run focused pytest for evaluation dataset loading and schema checks.
