# CRAG-Style Evidence Adequacy Gate

## Reason

`middle50_eval_1` shows that repeated route and rerank patches do not materially
improve grounding metrics:

- Agentic answer-point coverage remains strong at `0.7614`.
- RAGAS faithfulness remains below target at `0.5779`.
- RAGAS context precision remains below target at `0.5155`.
- RAGAS context recall remains below target at `0.5642`.

The failure mode is not only initial routing. Several answers retrieve adjacent
GOV.UK pages and then generate from weak evidence. Examples include transit
pages used for border-control document questions, Skilled Worker overview pages
used for dependant partner questions, and right-to-work replacement guidance
used for lost-passport entry questions.

## Design Shift

The system should stop relying on one-shot retrieval followed by generation.
The improved flow follows a CRAG-style pattern:

1. Retrieve scoped GOV.UK candidates.
2. Build candidate evidence coverage for answer points.
3. Evaluate whether accepted evidence is actually adequate for the task.
4. If evidence is adjacent, incomplete, or conditionally reversed, downgrade the
   evidence pack and trigger targeted retrieval retry.
5. Generate only from evidence that passes the adequacy gate.

This is different from adding more route-specific boost rules. The gate changes
the orchestration contract: weak evidence is not allowed to become a final
answer just because it shares topic words with the question.

## Implemented

- Added `EvidenceAdequacyEvaluator`.
- Integrated it into `EvidenceReviewPolicy`.
- Added retry route overrides for border-control, lost-passport entry, and
  right-of-abode evidence gaps.
- Added initial retrieval targets for border-control, lost-passport entry, and
  right-of-abode questions.
- Added regression tests for transit evidence and weak Skilled Worker overview
  evidence.

## Verification

Focused tests:

```powershell
cd apps/backend-python
python -m pytest tests/test_agent_v2_planning_coverage.py tests/test_agent_v2_supervisor.py tests/test_bm25_retrieval.py -q
```

Result: `92 passed`.

Evaluation pipeline tests:

```powershell
python -m pytest tests/test_thesis_evaluation.py tests/test_report_outputs.py tests/test_retrieval_outputs.py tests/test_ragas_outputs.py tests/test_judge_outputs.py tests/test_evaluation_run_artifacts.py -q
```

Result: `48 passed`.

