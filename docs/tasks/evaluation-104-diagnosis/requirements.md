# Type-aware Evaluation Requirements

## Goal

Make the thesis evaluation distinguish direct answers, clarifications, and refusals without regenerating frozen system answers.

## Functional Requirements

- Direct-answer coverage, correctness, and completeness apply only to cases whose expected answer type is `direct_answer`.
- An expected direct answer that returns clarification or refusal remains a failed direct answer and must not disappear from the denominator.
- Expected clarification cases receive clarification-specific deterministic and judge metrics.
- Expected refusal cases receive refusal-specific deterministic and judge metrics.
- The direct-answer judge payload must not include automatic metrics.
- Agentic-process judging remains separate and keeps its trace diagnostics.
- Reports expose applicable case counts and type-scoped paired comparisons.

## Compatibility Requirements

- Preserve existing JSONL dataset names and frozen `raw_outputs.json` artifacts.
- Preserve the Python API, BFF, frontend, RAG, and Agent v2 runtime contracts.
- Allow old universal-answer judge artifacts to remain readable where practical, but mark new reports with an updated evaluation schema.

## Verification Requirements

- Focused scoring, judge, report, and thesis-output tests pass.
- Dry-run judge payloads contain the correct type-specific fields and no system identity.
- A report built from synthetic artifacts exposes correct type counts and metric applicability.
