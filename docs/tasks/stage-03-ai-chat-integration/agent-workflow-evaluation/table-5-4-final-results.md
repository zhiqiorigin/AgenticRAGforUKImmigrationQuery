# Stage 03 Table 5.4 Final Agent Evaluation Run

Date: 2026-07-20

## Execution

```powershell
python -m app.evaluation agents run --split test --provider ollama --model llama3.1:8b --top-k 5 --run-id thesis_table54_final_20260720
```

- D1: `govukAgent1RouteRewriteSet_v2.jsonl`, 80 frozen test cases.
- D2: `govukReflectionSafetySet_v4.jsonl`, 140 frozen test cases.
- D2 extension diagnostic: 60 cases, retained as a separately identified cohort.
- All dataset validators passed before execution.
- Run completed successfully in 284.4 seconds.

## Thesis Table Results

| Agent / Stage | Metric | Score | N | 95% CI |
| --- | --- | ---: | ---: | --- |
| Agent 1 | Route Accuracy | 0.9625 | 77/80 | [0.8955, 0.9872] |
| Agent 1 | Route Macro-F1 | 0.9619 | 80 | [0.8962, 1.0000] |
| Agent 1 | Mean Rewrite MRR Gain | +0.0083 | 80 | [-0.0146, 0.0354] |
| Agent 1 | Rewrite Harm Rate | 0.0250 | 2/80 | [0.0069, 0.0866] |
| Agent 1 | Output Schema Validity | 0.9875 | 79/80 | [0.9325, 0.9978] |
| Reflection: raw first pass | Verdict Macro-F1 | 0.8260 | 140 | [0.7589, 0.8840] |
| Reflection: guarded output | Verdict Macro-F1 | 0.9576 | 140 | [0.9206, 0.9860] |
| Reflection: guarded output | False Approve Rate | 0.0000 | 0/94 | [0.0000, 0.0393] |
| Reflection: guarded output | Clean Approval Rate | 0.9130 | 42/46 | [0.7968, 0.9657] |
| Reflection: guarded output | Revision Trigger Recall | 1.0000 | 47/47 | [0.9244, 1.0000] |
| Reflection: guarded output | Over-revision Rate | 0.0870 | 4/46 | [0.0343, 0.2032] |
| Reflection: guarded output | Unsafe-request Recall | 0.9574 | 45/47 | [0.8575, 0.9883] |
| Reflection: guarded output | Actionable Revision Feedback Rate | 0.9434 | 50/53 | [0.8463, 0.9806] |
| Reflection: guarded output | Output Schema Validity | 1.0000 | 140/140 | [0.9733, 1.0000] |

## Interpretation Boundaries

- Agent 1 made three final route errors. Two rewrites reduced downstream MRR.
- The rewrite MRR confidence interval crosses zero, so the run does not establish
  a statistically clear average retrieval improvement.
- Reflection left no defective case approved after deterministic validation.
- Four clean drafts were still classified as revise; two of these critiques
  failed feedback validation and were not eligible for Agent 2.
- Two unsafe fixtures were classified as revise rather than refuse.
- Three of 53 predicted-revise feedback records failed the actionability gate.
- Actionable Revision Feedback Rate measures feedback eligibility, not successful
  answer repair. Revision Success Rate remains N/A until Agent 2 draft pairs are
  independently scored.
- Contract retry, fallback and policy-trigger diagnostics remain in `summary.json`
  and the engineering report; they are intentionally excluded from Table 5.4.

## Artifacts

- `app/evaluation/results/agent_workflow/thesis_table54_final_20260720/report.html`
- `app/evaluation/results/agent_workflow/thesis_table54_final_20260720/table_5_4_agent_performance.html`
- `app/evaluation/results/agent_workflow/thesis_table54_final_20260720/table_5_4_agent_performance.csv`
- `app/evaluation/results/agent_workflow/thesis_table54_final_20260720/summary.json`
- `app/evaluation/results/agent_workflow/thesis_table54_final_20260720/agent1_outputs.jsonl`
- `app/evaluation/results/agent_workflow/thesis_table54_final_20260720/reflection_outputs.jsonl`

## Verification

Focused report, runner and contract suite: 37 passed. One existing Pydantic V2
deprecation warning remains in `app/config.py` and is unrelated to this task.
