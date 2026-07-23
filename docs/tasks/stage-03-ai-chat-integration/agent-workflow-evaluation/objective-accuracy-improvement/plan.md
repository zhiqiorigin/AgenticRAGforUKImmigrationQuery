# Objective Factual Accuracy Improvement Plan

## Workstream 1: Typed Final Output Contract

- Add a production output-contract policy that recognises the caller's explicit
  number/boolean/choice/short-text contract.
- Apply it after reflection and final self-check, using only the grounded final
  draft and accepted evidence.
- Reject ambiguous multi-candidate extraction rather than guessing.
- Add unit tests for correct extraction, ambiguity, unsupported values, and
  unchanged normal answers.

## Workstream 2: Evidence Selection and Route Precision

- Trace the 19 failures with gold-source coverage through candidate, selected
  evidence, answer-point coverage, and critic output.
- Improve exact route/section targeting and decisive evidence selection using
  generic route metadata and question focus.
- Add regression cases based on failure patterns without importing O1 IDs or
  gold answers into runtime code.

## Workstream 3: Corpus Coverage

- Produce an auditable list of the ten missing official source URLs.
- Ingest them using the normal GOV.UK extraction/import pipeline.
- Verify source-level retrieval before rerunning generation.

## Workstream 4: Evaluation

- Run focused deterministic tests after each coherent change.
- Rerun O1 v2 with a new run ID and compare case-level transitions.
- Freeze and run a fresh held-out objective set after implementation is fixed.
- Update Chapter 5 only from the final frozen run.

## Workstream 5: 150-case Source Recall Recovery

- Preserve the full multiple-choice question for answer generation, but remove
  the displayed option block from routing, rewrite, and retrieval text.
- Restore bounded global Hybrid fallback behind the scoped Agentic search and
  retain both result sets in retrieval traces.
- Extend deterministic scope recognition for UKVI and named UK immigration
  services/routes without weakening foreign-policy or unsafe-request blocking.
- Re-run the same 150-case development-visible set and compare source hits before
  considering any answer-generation changes.

## Workstream 6: Evidence-grounded Choice Finalization

- Parse the displayed A-D options without exposing or importing gold answers.
- Override a contradictory leading model label when the grounded body contains
  exactly one numeric option value or a clear Yes/No proposition.
- Preserve fail-open behaviour for ambiguous prose and preserve refusals,
  clarifications, and non-choice production answers.
- Re-run all 150 cases under a new independent run ID.

## Workstream 7: Accuracy-preserving Cost Reduction

- Resolve exact canonical route aliases and validated retrieval-reflection
  reroutes by policy; call model directory selection only when unresolved.
- Keep model rewriting only for short, vague, or multi-intent questions.
- Skip model reflection only when deterministic evidence checks approve the
  draft and the explicit output contract yields one unambiguous value/label.
- Retain model reflection for normal prose, ambiguity, failed checks, safety,
  and evidence insufficiency.
- Trace planning tool-call token usage and record per-stage actual model-call
  counts so the evaluation does not report a synthetic three-call workflow.
- Compare accuracy, source coverage, latency, tokens, and model calls on the
  complete 150-case run before accepting the change.
