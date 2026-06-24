# Type-aware Evaluation Plan

## Approach

Refactor only the evaluation pipeline. Reuse frozen answers, split metric applicability by expected answer type, run three blind answer-quality judge tasks, and keep Agentic-process judging independent.

## Workstreams

1. Automatic scoring: add response-type correctness, direct-answer coverage, clarification correctness, and refusal correctness.
2. Blind judging: add direct-answer, clarification, and refusal task schemas and prompts; filter records by expected type.
3. Reporting: merge multiple judge directories, publish applicable counts, and limit answer-quality paired effects to direct-answer cases.
4. Thesis outputs: update metric catalog and tables without changing runtime system contracts.
5. Verification: focused tests, full evaluation test subset, and dry-run payload inspection.

## Non-goals

- Dataset renaming.
- System-answer regeneration.
- Retrieval, Agent graph, API, BFF, or frontend behavior changes.
