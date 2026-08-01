# GOV.UK Evidence Test Set 250 Normalization Audit

## v2 Batch Alignment

`apps/backend-python/app/evaluation/cases/govukEvidenceTestSet250_v2.jsonl`
was generated from `govukEvidenceTestSet250.jsonl`.

Goal: make rows 61-250 stylistically consistent with rows 1-60 while preserving
the evidence-first contract.

Rules applied:

- Preserve `gold_sources` and `retrieval_relevant_sources`.
- Rewrite source-referential questions into user-natural questions.
- Correct obvious `intent` and `category` mismatches from the selected source.
- Replace broad category tags with route/task tags where possible.
- Clean mojibake such as `拢`, `鈥...`, and `茅`.
- Keep all 250 questions unique.

v2 is still mostly single-page evidence. It is useful as a normalized direct
evidence benchmark, but it is not strong enough to test multi-step evidence
coverage.

## Source Concentration Finding

The v2 audit showed that gold evidence was too concentrated:

```text
v2 unique URLs per case:
1 URL  = 246 cases
2 URLs =   4 cases

v2 unique titles/sections per case:
1 title  = 244 cases
2 titles =   6 cases
```

This makes the benchmark too friendly to ordinary dense or hybrid retrieval:
once a system finds one local chunk, it often has nearly all gold evidence.

## v3 Multi-Evidence Revision

`apps/backend-python/app/evaluation/cases/govukEvidenceTestSet250_v3.jsonl`
is now the formal non-fee evidence set. It keeps the v3 multi-evidence design
but removes fee-like cases into a dedicated fee accuracy set.

Each composite case combines evidence points from 2-3 existing evidence-first
GOV.UK cases under the same route or task family. The purpose is to test whether
a system can retrieve and preserve coverage across multiple sections, not just
answer from one local snippet.

Formal v3 intent distribution:

```text
multi_evidence      68
documents           64
eligibility         47
application_steps   30
settlement           4
```

Formal v3 source diversity:

```text
unique URLs per case:
1 URL  = 141 cases
2 URLs =  43 cases
3 URLs =  29 cases

unique titles/sections per case:
1 title  = 139 cases
2 titles =  44 cases
3 titles =  30 cases
```

## Validation

`tests/test_chapter5_dataset_validation.py` now validates:

- v2 has 250 rows, unique questions, grounded late-row snippets, and balanced
  late-row intent distribution.
- formal v3 has 213 non-fee rows, unique questions, no known mojibake markers,
  at least 65 `multi_evidence` rows, and every multi-evidence row has at least
  2 distinct gold source titles.
- v3 multi-evidence gold snippets are present in the local GOV.UK corpus.

Validation command:

```powershell
cd apps/backend-python
python -m pytest tests/test_chapter5_dataset_validation.py -q
```

Result:

```text
6 passed
```

## Agentic No-Retrieval Slice

The v4 scenario-style variant was removed from the active evaluation path. The
active diversified set is now v3.

For later Agentic RAG workflow evaluation, cases where Agentic RAG did not
produce retrieved contexts are separated from the main RAGAS grounding set. The
first slice is:

`apps/backend-python/app/evaluation/cases/govukEvidenceTestSet250_v3_agentic_no_retrieval.jsonl`

It was extracted from the existing `e1_250_v3_last80` run by selecting Agentic
RAG rows whose RAGAS metadata had:

```text
ragas_skip_reason = missing_retrieved_contexts
```

This file is not intended for normal RAGAS grounding comparison. It is intended
for Agentic RAG workflow evaluation, especially route planning, clarification,
refusal/no-evidence decisions, and retry behavior.

## Fee Accuracy Slice

Fee-like questions were separated from the active v3 evidence set so that fee
answer accuracy can be evaluated independently across all systems.

Generated files:

- `apps/backend-python/app/evaluation/cases/govukEvidenceTestSet250_v3.jsonl`
- `apps/backend-python/app/evaluation/cases/govukFeeAccuracyTestSet_v3.jsonl`

Extraction rule:

- `intent == "fees"`; or
- tags include `fee`, `fees`, `cost`, or `costs`; or
- the question text contains `fee`, `fees`, `cost`, `costs`, or `how much`.

Current split:

```text
source v3 rows: 250
formal main v3 rows: 213
fee accuracy rows: 37
```

The fee accuracy set keeps the original gold sources and adds a
`fee-accuracy` tag. It is intended for a dedicated four-system fee evaluation
covering LLM-only, dense vector RAG, hybrid rerank RAG, and Agentic RAG.
