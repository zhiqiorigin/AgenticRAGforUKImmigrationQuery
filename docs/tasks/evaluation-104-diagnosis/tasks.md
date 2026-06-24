# Type-aware Evaluation Tasks

Overall task: make answer-quality evaluation valid for direct answers, clarifications, and refusals.

## Current Baseline

- [x] Inspect frozen evaluation outputs and current report artifacts.
- [x] Trace automatic scoring, judge prompts, repeated-score aggregation, and report generation.
- [x] Record requirements and implementation plan.

## Implementation

- [x] Refactor automatic metric applicability.
- [x] Add three answer-type judge tasks.
- [x] Update report aggregation and formal-run requirements.
- [x] Update thesis tables and metric catalog.
- [x] Update evaluation documentation and tests.

## Verification Gates

- [x] Focused evaluation tests pass.
- [x] Type-aware judge dry run passes.
- [x] Frozen outputs can be rescored without answer regeneration.
- [x] Residual judge-model calibration risk is documented.
