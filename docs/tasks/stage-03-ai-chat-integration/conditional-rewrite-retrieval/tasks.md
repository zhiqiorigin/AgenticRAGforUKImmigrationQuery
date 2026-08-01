# Stage 03 Conditional Rewrite Retrieval Tasks

Overall task: make Agent 1 rewriting conditional, fused, measurable, and
non-harmful.

## Current Baseline

- [x] Inspect the Stage 03 corrective-routing results and historical D1 runs.
- [x] Inspect Agent 1, production retrieval, D1 comparator, scoring, and reports.
- [x] Freeze the baseline and create the Stage 03 conditional-rewrite task documents.

## Conditional Rewrite

- [x] Add typed applicability modes and deterministic classification.
- [x] Skip expansion for retrieval-ready questions.
- [x] Trace applicability mode and reason without expanding Agent 1 public output.
- [x] Add preservation and multi-intent tests.

## Retrieval and PRF

- [x] Add rank-based original + rewrite fusion.
- [x] Preserve per-query candidate provenance.
- [x] Add bounded same-topic PRF term extraction.
- [x] Integrate PRF without leaking diagnostic candidates into answer evidence.

## Evaluation

- [x] Add original/rewrite/fused Recall@5 and Hit@5.
- [x] Add fused gains, harm rate, and rewrite success rate.
- [x] Update JSONL, summary, CSV, HTML, and thesis table.

## Verification Gates

- [x] Focused Agent 1 and evaluation tests pass (`121 passed`).
- [ ] D1 dev evaluation improves fused retrieval without increased harm.
- [ ] Frozen D1 test evaluation is run once after dev acceptance.
- [x] Residual PRF and retrieval risks are recorded.

## Dev Evaluation Record

- `rewrite_stage10_dev_20260720`: original + rewrite fusion produced zero gain
  and zero fused harm.
- `rewrite_stage10_dev_prf_20260720`: unrestricted PRF fusion degraded MRR by
  `-0.0896` and harmed `15%` of cases; this behavior was rejected.
- `rewrite_stage10_dev_guarded_prf_20260720`: PRF restricted to expand or
  multi-intent cases restored fused harm to `0`, but fused MRR, Recall@5, and
  Hit@5 gains remained `0`.
- D1 dev contains 35 preserve, 3 expand, and 2 clean-wrapper cases. It is a
  strong no-harm set but does not contain enough ambiguous queries to establish
  expansion benefit.
- Frozen D1 test was intentionally not run after the dev acceptance gate failed.
- Five-case live workflow smoke completed with all three Agent stages and no
  execution errors: `rewrite_stage10_workflow_smoke_20260720`.

## Required Follow-up

- [ ] Construct a separately reviewed Rewrite challenge dev set containing
  short, vague, and multi-intent questions with frozen GOV.UK gold sources.
- [ ] Require positive fused gain on that dev set before running frozen D1 test.
