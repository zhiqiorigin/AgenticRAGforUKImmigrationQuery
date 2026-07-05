# Agentic Route-Aware Retrieval Requirements

## Goal

Improve Agentic RAG route-aware behavior so evidence selection and support
checks distinguish GOV.UK routes within the same top-level topic.

## Scope

- Route-level evidence support matching.
- Final evidence budget selection.
- Canonical route definitions for high-frequency evaluation failures.
- Focused regression tests for same-topic adjacent route rejection.

## Acceptance Criteria

- Route-specific GOV.UK pages are preferred inside the evidence budget when a
  `route_id` is known.
- Evidence from adjacent routes in the same topic is not counted as answer-point
  support.
- Existing topic-scoped retrieval boundaries remain intact.
- Python backend tests pass.
