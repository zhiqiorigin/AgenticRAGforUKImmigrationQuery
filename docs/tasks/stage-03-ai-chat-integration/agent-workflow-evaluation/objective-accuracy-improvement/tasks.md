# Objective Factual Accuracy Improvement Tasks

Overall task: make Agentic RAG at least match Standard RAG on objective factual
accuracy while retaining evidence-grounded safety.

## Baseline

- [x] Inspect O1 v2 construction and prior four-system output.
- [x] Classify Agentic failures by validity, response type, and gold-source coverage.
- [x] Confirm the branch can be reused without touching unrelated untracked files.
- [x] Create kickoff requirements, analysis, plan, and verification gates.

## Typed Output Contract

- [x] Implement an evidence-bounded final objective-output contract.
- [x] Cover number, boolean, choice, short-text, ambiguity, and no-contract cases.
- [x] Preserve citations internally while returning the requested minimal text.

## Retrieval and Evidence

- [x] Diagnose failures where the gold source was retrieved but not used correctly.
- [x] Fix generic route/section and decisive-evidence selection gaps.
- [x] Add regression tests for the generic failure patterns.

## Corpus

- [ ] List and ingest missing official GOV.UK pages through the standard pipeline.
- [ ] Verify all O1 source URLs are represented in the evaluation corpus.

## Evaluation Gates

- [x] Focused Python tests pass (153 passed).
- [x] Full Python tests pass or only the documented pre-existing missing dataset fails (412 passed; one missing-fixture failure).
- [x] O1 v2 Agentic accuracy is at least 54/72 (55/72).
- [ ] O1 v2 Agentic valid output is at least 61/72 (current: 59/72).
- [ ] A fresh held-out objective set confirms the improvement.
- [x] Chapter 5 is updated from the final frozen run.

## Multiple-choice Redesign

- [x] Define O1-MC v1 as a supporting diagnostic rather than a new held-out set.
- [x] Convert all 72 O1 facts to four-option questions.
- [x] Balance correct labels to 18 each for A, B, C, and D.
- [x] Preserve topic balance, GOV.UK sources, and snapshot metadata.
- [x] Add deterministic builder and dataset validation tests.
- [x] Run the four-system O1-MC comparison on the generated 72-case set.
- [x] Expand O1-MC to 150 distinct cases using 78 reviewed evidence-derived facts.
- [x] Balance 12 topics to 12-13 cases and labels within answer-value type.
- [ ] Fix Hybrid and Agentic evaluation-output contract propagation before rerun.
- [x] Separate retrieval text from displayed options before rerun.

## 150-case Agentic Source Recall

- [x] Attribute Agentic-only misses against the controlled Hybrid run.
- [x] Remove displayed distractors from retrieval-only text.
- [x] Restore bounded global fallback after topic-scoped retrieval.
- [x] Extend scope recognition for UKVI, UPE, HPI, section 3C, and legacy routes.
- [x] Preserve all retrieval candidates and report accepted gold sources separately.
- [x] Pass focused and full Python verification (439 passed).
- [x] Re-run all 150 cases and exceed the 104/150 accepted-source baseline
  (121/150 accepted; 124/150 raw candidate hits).
- [ ] Human-review all distractors before treating O1-MC as a formal result.

## Agentic Efficiency

- [x] Audit per-node calls, latency, token direction, and revision frequency.
- [x] Skip model route selection for exact canonical and validated reroute decisions.
- [x] Skip repeated model reflection for approved, unambiguous constrained outputs.
- [x] Preserve full reflection for open-ended, unsafe, ambiguous, or failed drafts.
- [x] Expose per-stage model-call counts and planning-token usage in traces.
- [x] Pass the complete Python test suite (448 passed).
- [x] Run all 150 cases independently and record accuracy/latency/token deltas
  (126/150; mean 1,905.76 ms, 3,020.17 tokens, 1.53 model calls).

## Evidence-bounded Choice Selection

- [x] Map unique numeric evidence values to A-D labels.
- [x] Map high-confidence evidence-supported Yes/No values to A-D labels.
- [x] Preserve inside/outside heading context during evidence ranking.
- [x] Fail open when evidence or option mapping is ambiguous.
- [x] Pass the complete Python test suite (457 passed).
- [x] Independently rerun all 150 cases (134/150, 89.33%).
- [x] Exceed the controlled Hybrid Rerank RAG accuracy (130/150, 86.67%).
