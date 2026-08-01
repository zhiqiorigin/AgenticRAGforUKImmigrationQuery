# Stage 03 Conditional Rewrite Retrieval Analysis

## Scope Inspected

- Agent 1 planning and rewrite policy.
- Retrieval plan and tool-queue construction.
- Multi-query candidate fusion.
- D1 live retrieval comparator, scoring, reports, and tests.
- Stage 03 corrective-routing live-model results.

## Existing Behavior

- Agent 1 always invokes the rewrite tool, after which a deterministic guard may
  replace the proposal with the original question.
- The production retrieval plan already contains the rewrite followed by the
  original query when they differ, and the tool queue executes both.
- Candidate fusion keeps the strongest score for each chunk. Scores from two
  separate searches are not rank-normalized, so this is not a robust fusion
  guarantee across queries.
- D1 evaluation runs two independent global searches and records only reciprocal
  rank. It does not measure coverage or the actual multi-query fused result.

## Design Consequences

- Conditional rewrite should be explicit and recorded, not inferred from text
  equality after generation.
- Evaluation must match production: original, rewrite, then a deterministic
  rank-based fusion of both candidate lists.
- Recall uses distinct normalized gold source URLs represented in the top five.
  Hit@5 is one when at least one gold source appears.
- PRF requires an orchestration boundary after an initial scoped retrieval. It
  should be implemented after the metric and fusion contracts are stable, rather
  than hiding extra retrieval inside the Agent 1 prompt.

## Risks

- The 80-case test split is too small to tune multiple thresholds safely; use
  dev for decisions and test once for confirmation.
- GOV.UK pages can contribute several chunks for one URL; recall must deduplicate
  at source level.
- PRF can amplify a wrong initial retrieval. Same-topic provenance alone is not
  sufficient, so repeated title/section terms and preservation checks are
  mandatory.
