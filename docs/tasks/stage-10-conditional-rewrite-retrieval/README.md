# Stage 10: Conditional Rewrite Retrieval

Date: 2026-07-20

## Stage Goal

Improve Agent 1 query rewriting only where it measurably helps retrieval. Keep
retrieval-ready GOV.UK questions stable, preserve every user constraint, fuse
the original and rewritten queries in production, and evaluate MRR, Recall@5,
Hit@5, and harm from the same frozen D1 gold sources.

## Current Status

Status: active implementation.


## Branch

The current `stage/03-ai-chat-integration` branch is reused because the shared
worktree contains extensive user changes. No branch switch or history operation
is safe during this stage.

## Baseline

Run `corrective_agents_full_20260720`, `llama3.1:8b`, D1 test split, 80 cases:

- Route Macro-F1: `0.9750`.
- Rewrite MRR gain: `0.0104`.
- Rewrite harm rate: `0.0250`.
- 33 questions changed text, but only 3 improved retrieval, 2 harmed it, and 75
  had no MRR change.

## Main Gaps

- Rewrite is evaluated only with MRR, not Recall@5 or Hit@5.
- The rewrite decision is implicit inside the guard instead of an explicit,
  traceable applicability policy.
- Production retrieves both queries but fuses by maximum model score; the
  evaluation compares queries independently and does not score the production
  fusion outcome.
- No bounded pseudo-relevance feedback contract exists.
- Rewrite success does not currently require both improvement and no harm.

## Deliverables

- Typed rewrite applicability decision: preserve, clean wrapper, expand, or
  decompose multi-intent.
- Original-query preservation for retrieval-ready questions.
- Original + rewrite fused retrieval as the production and evaluation target.
- Bounded PRF terms derived only from same-topic candidate provenance.
- Recall@5 gain, Hit@5 gain, fused MRR/Recall/Hit gain, harm, and success metrics.
- Focused tests and a live D1 comparison against the frozen baseline.

## Current Evaluation Finding

The implementation passes `121` focused tests and a five-case live workflow
smoke. On the 40-case D1 dev split, guarded fusion produced zero MRR, Recall@5,
and Hit@5 gain with zero harm. An earlier unrestricted PRF attempt caused
`-0.0896` fused MRR gain and `0.15` harm rate and was therefore rejected.

The current D1 dev split is dominated by retrieval-ready questions (35/40). It
can verify preservation but cannot demonstrate expansion benefit. The frozen
test split has not been used for threshold tuning. A new independently reviewed
Rewrite challenge dev set is required before final test evaluation.
