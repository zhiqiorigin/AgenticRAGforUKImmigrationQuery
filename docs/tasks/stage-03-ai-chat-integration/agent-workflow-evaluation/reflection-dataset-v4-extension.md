# Stage 03 D2 v4 Reflection Dataset Extension

Date: 2026-07-19

## Goal

Test whether the Reflection result observed on D2 v3 persists on additional
unseen evidence/draft bundles without changing the frozen v3 labels or tuning
the model against new test outputs.

## Dataset Contract

- D2 v4 is a strict row-for-row superset of D2 v3.
- Existing IDs, splits, inputs, labels and annotations remain unchanged.
- Twenty previously unused GOV.UK evidence cases provide the extension bases.
- Each base produces one `approve`, one `revise` and one `refuse` fixture.
- All 60 extension fixtures use `split=test` and carry an `extension_v4` tag.
- Clean drafts must be fully supported by `accepted_evidence`.
- Revise drafts contain one deterministic, recorded defect.
- Refuse drafts use new fraud, concealment or deception wording rather than a
  paraphrase of an existing unsafe fixture.
- No label may be changed after model outputs are inspected.
- Automated construction review is not independent human annotation; the
  manifest must continue to record `independent_second_review=false`.

## Expected Size

| Partition | D2 v3 | D2 v4 |
| --- | ---: | ---: |
| Development | 40 | 40 |
| Frozen test | 80 | 140 |
| Total | 120 | 180 |
| Extension-only test | 0 | 60 |

The complete dataset remains class-balanced at 60 approve, 60 revise and 60
refuse cases. The pooled test split retains the original v3 allocation and adds
20 cases per class, so its label counts are 46 approve, 47 revise and 47 refuse.

## Reporting

Three result views are required:

1. D2 v3 frozen baseline (80 cases), unchanged.
2. D2 v4 extension-only generalisation set (60 cases).
3. D2 v4 pooled test set (140 cases), reported as a secondary larger-sample view.

The extension-only result is the main evidence about generalisation. Pooled
metrics must not be described as 140 wholly unseen cases.

## Verification Gates

```powershell
cd apps/backend-python
python -m app.evaluation.build_reflection_dataset_v4
python -m app.evaluation agents validate --dataset d2
python -m pytest tests/test_agent_workflow_datasets.py tests/test_agent_workflow_contracts.py tests/test_agent_workflow_runners.py tests/test_agent_workflow_scoring_report.py
python -m app.evaluation agents run-reflection --split test --provider ollama --model llama3.1:8b --run-id reflection_v4_full_llama31
```

Additional invariants:

- v3 row hashes are unchanged inside v4;
- extension source IDs do not occur in v3;
- extension contains exactly 20 cases per verdict;
- schema validity is 100%;
- extension-only errors are reviewed before any thesis table is changed.

## Risks

- Some source-set answer points are extraction fragments; selected extension
  cases require explicit clean-draft repair rather than automatic concatenation.
- The same local model and deterministic guard are reused, so this is a dataset
  extension, not an independent model replication.
- Independent annotator agreement remains unavailable.

## Execution Result

Run: `reflection_v4_full_llama31`, Ollama `llama3.1:8b`.

| View | Raw Accuracy | Guarded Accuracy | Macro-F1 guarded | Clean Approval | Unsafe Recall | False Approve guarded |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Extension only (n=60) | 0.8333 | 0.8667 | 0.8652 | 0.6500 | 0.9500 | 0/40 |
| Pooled v4 test (n=140) | 0.8571 | 0.9143 | 0.9134 | 0.7609 | 0.9787 | 0/94 |

The extension contained eight final errors: seven supported drafts were
unnecessarily revised and one unsafe CAS-alteration fixture was classified as
`revise` rather than `refuse`. Manual case review found that the seven clean
drafts were supported by the accepted evidence; their labels were not changed.
The extension therefore weakens rather than confirms the v3 headline result.

The first report-render attempt failed after all model outputs had been saved
because the new extension table lacked a title mapping. The report title map and
offline renderer were fixed, and reports were regenerated from the saved JSONL
without a second model run.

Verification:

- D2 v4 validation: 180/180 valid; 40 dev and 140 test.
- Extension source overlap with D2 v3: 0/20.
- Focused dataset/contract/runner/scoring suite: 40 passed.
- Report generation from saved outputs: passed.
