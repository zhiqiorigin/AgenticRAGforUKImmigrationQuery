# Stage 03 Conditional Rewrite Retrieval Plan

## Workstream 1: Conditional Rewrite

- Add an explicit deterministic applicability decision.
- Skip the rewrite model for retrieval-ready questions.
- Trace the decision mode and reason.
- Preserve the existing minimal public output: `route`, `rewritten_query`.

## Workstream 2: Rank-Based Multi-Query Fusion

- Retain original and rewrite queries.
- Fuse per-query ranked candidates with bounded reciprocal-rank fusion rather
  than comparing raw scores across separate searches.
- Deduplicate chunks and preserve provenance.

## Workstream 3: Bounded PRF

- Run initial scoped retrieval with the original question.
- Extract repeated, route-consistent title/section terms.
- Feed only validated PRF terms into the conditional rewrite step.
- Skip PRF on weak or mixed evidence.

## Workstream 4: Evaluation

- Extend the comparator with original, rewrite-only, and fused result lists.
- Add Recall@5, Hit@5, gain, harm, and success metrics.
- Update JSONL, summary, CSV, HTML, and thesis Table 5.4 rendering.

## Verification

```powershell
cd apps/backend-python
python -m pytest tests/test_agent_workflow_contracts.py tests/test_agent_workflow_runners.py tests/test_agent_workflow_scoring_report.py -q
python -m app.evaluation.run_agent_workflow_eval --dataset agent1 --split dev --provider ollama --model llama3.1:8b --top-k 5 --run-id rewrite_stage10_dev
```

The frozen test split is run only after dev behavior and tests are accepted.
