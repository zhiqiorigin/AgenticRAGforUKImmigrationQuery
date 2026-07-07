# Requirements

Expand `apps/backend-python/app/evaluation/cases/govukEvidenceTestSet.jsonl` from 60 to 250 cases.

- Preserve the existing JSONL schema.
- Build new cases from official GOV.UK page content already extracted under `apps/backend-python/data/extraction/text/`.
- For each new case, choose source snippets first, then create the user question from those snippets.
- Keep canonical `category` values from the GOV.UK topic taxonomy.
- Keep at least two `gold_sources` and `retrieval_relevant_sources` per case.
- Update tests that assert the case-set size.
- Run focused evaluation dataset tests.
