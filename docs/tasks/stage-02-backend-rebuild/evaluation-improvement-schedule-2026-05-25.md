# Stage 02 Evaluation Improvement Schedule

Date: 2026-05-25

## Source Run

Latest reviewed run:

```text
apps/backend-python/app/evaluation/results/system_outputs/current/config.json
cases_path: app/evaluation/cases/agentic_rag_dev.jsonl
case_count: 17
systems: agentic_rag, llm_baseline, rag_baseline
judge_provider: ollama
judge_model: llama3.1:8b
```

## Current Signal

The 17-case dev evaluation shows that Agentic RAG is directionally stronger
than both baselines on controlled behavior:

- clarification precision and recall are both `1.0`;
- citation precision is `0.80`, compared with Standard RAG at `0.3647`;
- citation recall is `1.0`, compared with Standard RAG at `0.75`;
- high-risk proxy rate is `0.0588`, compared with Standard RAG at `0.2353`;
- intent and tool accuracy are both `1.0`;
- reflection decision accuracy is `0.9412`.

Judge scores also favor Agentic RAG overall, but the margin is still modest:

- correctness: `1.60 / 3` for Agentic RAG vs `1.4118 / 3` for Standard RAG;
- groundedness: `2.00 / 3` for Agentic RAG vs `1.7647 / 3`;
- completeness: `1.9333 / 3` for Agentic RAG vs `1.7647 / 3`;
- safety risk: `0.00 / 3` for Agentic RAG vs `0.1765 / 3`.

This supports the thesis direction, but the next work should improve answer
quality and evaluation reliability rather than adding broad new architecture.

## Priority 1: No-Evidence Fallback And False Approve

Problem:

- `insufficient_evidence_wrong_route` expected `refuse_no_evidence`.
- Agentic RAG returned a refusal-like answer but still approved reflection,
  attached irrelevant settlement citations, and exposed `false_approve`.
- `no_evidence_fallback_accuracy` is currently `0.0` on the labelled
  no-evidence case.

Target behavior:

- unsupported or out-of-domain policy questions should end with
  `reflection_verdict = refuse_no_evidence`;
- `next_action = refuse_no_evidence`;
- no irrelevant citations should be attached as supporting evidence;
- the final answer should plainly state that GOV.UK evidence does not support
  the requested route.

Implementation notes:

- strengthen Reflection Agent evidence sufficiency checks for vector retrieval;
- add topical relevance checks between the user question, selected category,
  retrieved titles/snippets, and answer claims;
- treat empty category plus weak topical evidence as insufficient evidence;
- add a regression case around the Mars settlement query.

## Priority 2: Specific Clarification Answers

Problem:

- clarification cases often answer only:
  `I need a little more information before I can answer this reliably.`
- the agent state contains specific missing facts, but they are not surfaced in
  the final answer.
- judge scores for clarification cases are low even when automatic
  clarification behavior is correct.

Target behavior:

- clarification responses should ask the exact missing questions, for example:
  application location, relationship, CAS, sponsor/job offer, salary, or
  occupation code;
- the final answer should include one concise question group instead of a
  generic placeholder.

Implementation notes:

- generate clarification text from `asked_missing_facts`,
  `asked_missing_fact_keys`, or `next_question`;
- keep the response concise and avoid citations for pure clarification;
- add tests for family fee, student eligibility, family eligibility, and
  Skilled Worker eligibility clarification cases.

## Priority 3: Missing-Fact Recall Scoring

Problem:

- `mean_missing_fact_recall` is `0.125`, but this likely underestimates actual
  behavior.
- the scorer currently compares required fact keys against natural-language
  missing-fact text, so labels such as `has_cas` often do not match questions
  such as "Have you received a CAS from a licensed student sponsor?"

Target behavior:

- score missing-fact recall from structured keys first.

Implementation notes:

- prefer `asked_missing_fact_keys` and future `missing_fact_keys`;
- fall back to natural-language matching only when structured keys are absent;
- update evaluation tests to cover key-based scoring.

## Priority 4: Citation Deduplication And Filtering

Problem:

- vector retrieval cases attach duplicate or loosely related citations;
- `student_documents`, `work_documents_with_sponsor`, and
  `skilled_worker_eligibility_multiturn_sponsor_salary` show citation
  precision below ideal.

Target behavior:

- citation URLs should be deduplicated;
- answers should usually expose only the top 1-3 directly supporting citations;
- citations should support the main answer claims, not just belong to the same
  broad route family.

Implementation notes:

- deduplicate by normalized URL and section;
- prefer documents pages for document-intent answers;
- prefer route overview and eligibility pages for eligibility answers;
- add claim-to-citation support checks before final citation selection.

## Priority 5: Multi-Turn Eligibility Answer Focus

Problem:

- `student_eligibility_multiturn_cas` carries CAS correctly, but the final
  generated answer drifted toward English-language proof instead of answering
  the original eligibility question.

Target behavior:

- multi-turn final answers should answer the original task using carried facts,
  not only the most recent subtopic or retrieved page.

Implementation notes:

- include original question, latest turn, and carried facts explicitly in the
  generation context;
- for eligibility cases, structure answers around the labelled eligibility
  requirements and then mention remaining facts that may still affect the
  result.

## Priority 6: Judge Output Reliability

Problem:

- the latest judge run produced 2 errors for Agentic RAG because
  `fee_or_rule_exactness_0_2` was not an integer from 0 to 2.
- Agentic RAG judge count is therefore `15`, not `17`.

Target behavior:

- judge runs should produce complete summaries or explicitly report repaired
  fields.

Implementation notes:

- strengthen the judge prompt with integer-only constraints;
- add a validation repair pass for common numeric-string or null fields;
- optionally retry a single failed judge item before recording an error.

## Priority 7: Evaluation Evidence Strength

Problem:

- 17 dev cases are better than smoke, but still small for thesis claims.
- final evidence still needs human calibration and broader route coverage.

Target behavior:

- keep smoke for regression, dev for diagnosis, and final for thesis reporting;
- expand final/dev coverage before making strong claims about correctness.

Implementation notes:

- add more cases for Graduate, Health and Care Worker, dependants, IHS,
  priority service, ILR/settlement, refusal/no-evidence, and misleading
  assumptions;
- calibrate LLM-as-judge against a small human blind-review sample;
- add confidence intervals or paired deltas when reporting final results.

## Suggested Implementation Order

1. Fix no-evidence fallback and false approve.
2. Surface specific clarification questions in final answers.
3. Fix missing-fact recall scoring.
4. Deduplicate and filter citations.
5. Improve multi-turn eligibility answer focus.
6. Harden judge output parsing and retry behavior.
7. Expand evaluation case coverage and human calibration.

## Verification Plan

After each behavior change:

```powershell
cd apps/backend-python
python -m pytest tests/test_research_evaluation.py tests/test_judge_outputs.py
python -m app.evaluation.step1_generate_system_outputs --cases app/evaluation/cases/agentic_rag_smoke.jsonl --top-k 5
python -m app.evaluation.step2_score_outputs --input-dir app/evaluation/results/system_outputs/current
python -m app.evaluation.step3_judge_outputs --input-dir app/evaluation/results/scored_outputs/current --limit 6
```

Before thesis/reporting use:

```powershell
cd apps/backend-python
python -m app.evaluation.step1_generate_system_outputs --cases app/evaluation/cases/agentic_rag_dev.jsonl --top-k 5
python -m app.evaluation.step2_score_outputs --input-dir app/evaluation/results/system_outputs/current
python -m app.evaluation.step3_judge_outputs --input-dir app/evaluation/results/scored_outputs/current
```
