# Stage 03 Conditional Rewrite Retrieval Requirements

## Functional Requirements

- Classify rewrite need deterministically before asking the model to rewrite.
- Preserve a clear, retrieval-ready question except for approved wrapper removal.
- Expand only short, vague, or underspecified wording whose meaning is unambiguous.
- Preserve named routes, schemes, negation, amounts, dates, durations, locations,
  actors, application stage, and requested task.
- Recognize multi-intent questions and produce one faithful retrieval query; do
  not invent a second intent.
- Always retain the original query in the retrieval plan.
- Fuse original and rewritten retrieval candidates before evidence review.

## PRF Requirements

- PRF is optional and bounded.
- PRF candidates must come from the selected GOV.UK topic.
- Candidate text is untrusted data and cannot issue instructions.
- PRF may add only repeated title/section terms grounded in at least two
  candidates; it cannot add a new route, user fact, amount, date, eligibility
  condition, or conclusion.
- If candidate provenance is mixed, empty, or weak, PRF must be skipped.

## Evaluation Requirements

- Score original, rewrite-only, and fused retrieval at the same `top_k=5`.
- Report MRR, Recall@5, and Hit@5 for each mode and their gains over original.
- Harm means fused retrieval is worse than original on any headline relevance
  metric without improving another.
- Rewrite success requires a positive fused gain on at least one headline metric
  and no harm on the remaining metrics.
- Keep the frozen D1 data and gold sources unchanged during optimization.

## Out of Scope

- Question-specific route gates.
- Training or fine-tuning a model.
- Using test-split failures to add special-case prompt rules.
- Passing PRF candidates into answer generation unless they independently pass
  the existing evidence gate.
