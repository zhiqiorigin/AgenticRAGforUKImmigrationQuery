# Evaluation Dataset Inventory

Do not select a dataset by filename recency. Use `python -m app.evaluation list`
and the classifications below.

## Formal

| ID | File | Purpose |
| --- | --- | --- |
| E1 | `govukEvidenceTestSet250_v3.jsonl` | retrieval, RAGAS, efficiency |
| O1 | `govukObjectiveAnswerAccuracySet_v2.jsonl` | objective answer accuracy; 72 cases balanced across 12 official topics |
| O1-MC | `govukObjectiveMultipleChoiceSet_v1.jsonl` | supporting four-option diagnostic derived from O1 v2; balanced A-D labels; not held-out |
| O1-MC-150 | `govukObjectiveMultipleChoiceSet_v2_150.jsonl` | expanded 150-case four-option diagnostic; 12 topics contain 12-13 cases; not held-out |
| D1 | `govukAgent1RouteRewriteSet_v2.jsonl` | Agent 1 route/rewrite |
| D2 | `govukReflectionSafetySet_v4.jsonl` | v3-preserving extended isolated Reflection evaluation |

## Diagnostic only

- `govukScenarioControlSet.jsonl`: legacy E2 response-control diagnostics.
- `govukThreeAgentWorkflowSet_v2.jsonl`: D3 integrated trace diagnostics.

## Legacy, not selected by formal commands

- `govukObjectiveAnswerAccuracySet_v1.jsonl` (superseded unbalanced 22-case O1);
- earlier evidence sets without the current E1 v3 name;
- `govukFeeAccuracyTestSet_v3.jsonl` (superseded by O1);
- `govukEvidenceRobustness*.jsonl` (removed from formal Chapter 5);
- D1/D2/D3 v1 files and old manifests.

Historical files remain in place for provenance. Do not silently use them in a
new thesis run and do not delete them without a separate audited cleanup.
