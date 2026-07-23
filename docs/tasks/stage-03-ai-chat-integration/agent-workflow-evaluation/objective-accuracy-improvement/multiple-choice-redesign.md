# O1-MC v1 Multiple-choice Redesign

## Purpose

O1-MC v1 measures whether each system can select the correct GOV.UK-backed
fact when answer formatting is constrained to one of four labels. It removes
the large penalty caused by otherwise correct prose containing extra numbers,
dates, units, or citations.

## Dataset Contract

- 72 cases inherited from O1 v2.
- 12 GOV.UK topics with 6 cases per topic.
- Four non-empty, unique options labelled A, B, C, and D.
- Correct labels balanced exactly: 18 A, 18 B, 18 C, and 18 D.
- Every six-case topic contains all four correct labels, distributed 2, 2, 1,
  and 1, preventing a topic-to-label shortcut.
- Numeric distractors are fixed and reviewed by answer value.
- Boolean cases include Yes, No, one conditional distractor, and one
  not-stated distractor.
- Gold GOV.UK sources and snapshot dates are preserved.
- Runtime systems receive the question and options, but not the gold label.
- The deterministic scorer accepts exactly one option label.

## Interpretation

This dataset is derived from O1 v2. It is useful for a controlled comparison of
answer selection, but it is not a new held-out test and must not be described as
independent generalisation evidence. Results should be reported alongside, not
as a silent replacement for, the scalar O1 v2 results.

The recommended dissertation presentation is:

1. O1 v2 exact scalar result: tests end-to-end retrieval, fact selection, and
   output-contract compliance.
2. O1-MC v1 result: tests retrieval and fact discrimination with a common
   four-option response surface.
3. Fresh O1-MC held-out set: required for the final generalisation claim.

## Run Commands

```powershell
cd apps/backend-python
python -m app.evaluation.cases.build_objective_multiple_choice_v1
python -m app.evaluation thesis validate `
  --cases app/evaluation/cases/govukObjectiveMultipleChoiceSet_v1.jsonl `
  --dataset-role objective `
  --run-id objective_mc_v1_audit
python -m app.evaluation thesis systems `
  --cases app/evaluation/cases/govukObjectiveMultipleChoiceSet_v1.jsonl `
  --dataset-role objective `
  --run-id objective_mc_v1_4systems `
  --systems llm_baseline,rag_baseline,hybrid_rerank_rag,agentic_rag
python -m app.evaluation thesis score `
  --run-id objective_mc_v1_4systems `
  --dataset-role objective
```

## Full Run on 21 July 2026

Run ID: `objective_mc_v1_4systems_20260721`.

All 288 system-case executions completed without runtime errors, and the frozen
output contract validator reported 288 records with zero structural issues.
The deterministic choice-label scorer produced:

| System | Correct | Objective accuracy | Valid label responses |
| --- | ---: | ---: | ---: |
| LLM baseline | 3/72 | 0.0417 | 18/72 (0.2500) |
| Standard RAG | 49/72 | 0.6806 | 55/72 (0.7639) |
| Hybrid RAG + rerank | 10/72 | 0.1389 | 20/72 (0.2778) |
| Agentic RAG | 15/72 | 0.2083 | 22/72 (0.3056) |

These figures do not support a dissertation claim that Agentic RAG improves
multiple-choice objective accuracy. They also expose a protocol defect:
Standard RAG usually obeyed the one-label output contract, whereas Hybrid and
Agentic frequently returned explanatory prose even though the evaluation
adapter supplied the same contract. For example, Agentic returned the correct
facts `6`, `135`, and `3` for the first three cases but did not return their
labels `D`, `B`, and `C`, so all three were invalid under the frozen scorer.

A post-run deterministic diagnostic accepted either an unambiguous option label
or a value parseable under the original O1 v2 scalar contract. This was not the
pre-registered primary scorer and must not replace the official result:

| System | Content-equivalent correct | Diagnostic valid responses |
| --- | ---: | ---: |
| LLM baseline | 3/72 (0.0417) | 5/72 (0.0694) |
| Standard RAG | 49/72 (0.6806) | 51/72 (0.7083) |
| Hybrid RAG + rerank | 30/72 (0.4167) | 42/72 (0.5833) |
| Agentic RAG | 41/72 (0.5694) | 51/72 (0.7083) |

Even under this more permissive diagnostic, Agentic remained eight cases below
Standard RAG. Agentic exceeded Hybrid by eleven cases, but its weakest topic
groups were `arriving-in-the-uk` (0/6), `what-you-need-to-do` (1/6), and
`eu-eea-swiss` (2/6). Its strongest groups were `immigration-appeals` (6/6),
`asylum` (5/6), `commonwealth-british-nationals-overseas` (5/6), and
`settle-in-the-uk` (5/6).

Retrieval did not by itself explain generation quality. Gold-source case hit
rates were 0.5000 for Standard RAG, 0.8194 for Hybrid, and 0.6806 for Agentic.
Despite the highest source hit rate, Hybrid did not convert evidence into the
best selection score. Agentic was also the slowest system: mean latency was
3,870.7 ms per case, versus 1,659.9 ms for Hybrid, 830.4 ms for Standard RAG,
and 524.7 ms for the LLM baseline.

This O1-MC v1 run is therefore a failed diagnostic rather than a publishable
main result. Before rerunning, the evaluation-only output contract must survive
the Hybrid answer post-processing and the Agentic final-response path, and the
options must be separated from the retrieval query so distractors do not alter
retrieval behavior. A fresh held-out set and human distractor review remain
required before formal reporting.

## O1-MC-150 v2 Expansion

The expanded file `govukObjectiveMultipleChoiceSet_v2_150.jsonl` contains 150
distinct question records. It preserves the original 72 O1-MC v1 questions and
adds 78 single-fact questions projected from reviewed GOV.UK evidence snippets.
It does not duplicate or paraphrase the original 72 questions to reach the
target count.

- Six topics contain 13 cases and six contain 12.
- Correct labels are A=38, B=38, C=37, and D=37.
- The set contains 78 numeric-answer facts and 72 Boolean-answer facts.
- Boolean correct labels are exactly 18 per label.
- Numeric correct labels are A=20, B=20, C=19, and D=19.
- All 150 records contain a GOV.UK URL and non-empty supporting snippet.
- The additional facts come from development-visible repository evidence, so
  this expansion is not independent held-out evidence.

Build and validate it with:

```powershell
cd apps/backend-python
python -m app.evaluation.cases.build_objective_multiple_choice_v2_150
python -m app.evaluation thesis validate `
  --cases app/evaluation/cases/govukObjectiveMultipleChoiceSet_v2_150.jsonl `
  --dataset-role objective `
  --run-id objective_mc_v2_150_audit
```
