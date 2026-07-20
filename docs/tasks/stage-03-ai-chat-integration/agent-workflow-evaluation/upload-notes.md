# Stage 03 Agent Workflow Evaluation Upload Notes

## Branch

`stage/03-ai-chat-integration` (shared checkpoint containing the Stage 03 integration and the latest Agent workflow evaluation work)

## Recommended Commit Message

`feat(agent): checkpoint workflow evaluation and case integration`

## Suggested PR Title

`Stage 03: integrate and evaluate Agent workflow handoffs`

## Suggested PR Summary

- Add strict minimal Agent 1 and Safety Reflection contracts to production.
- Add frozen D1/D2/D3 datasets and isolated/integrated evaluation runners.
- Generate Tables 5.4a-c, confidence intervals and error analysis.
- Record honest Llama 3.1:8B frozen-test baselines in Chapter 5.

## Verification

- Frontend production build passed; Vite reported only the existing large-chunk warning.
- BFF production build passed; 14 suites and 37 tests passed.
- Python backend suite: 387 passed and 1 deselected. The deselected legacy
  dataset-validation test expects a no-retrieval JSONL fixture that is absent
  from the repository.

## Files Excluded From Checkpoint

- `test.js`
- `tmp_llm_survey_extract.txt`
- ignored local evaluation result directories

## Known Follow-Up

- Obtain independent secondary annotations and calculate agreement.
- Improve rewrite utility and Reflection false-approve performance using dev
  data only, then run a single frozen-test confirmation.
