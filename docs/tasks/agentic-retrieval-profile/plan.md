# Agentic Retrieval Profile Plan

## Steps

1. Add `RetrievalProfile` and profile names to Agent V2 contracts.
2. Add deterministic `RetrievalProfilePolicy`.
3. Attach selected profiles to initial and retry `RetrievalPlan` instances.
4. Pass profiles through Agent V2 runtime and search tools without exposing
   them to the model-facing tool schema.
5. Make retrieval candidate limits and reranker weights profile-aware.
6. Add focused tests and run backend verification.

## Deferred

- Rename `QueryUnderstandingNode` to `RetrievalPlanningNode`.
- Add an optional external cross-encoder reranker behind a feature flag.
- Compare fixed hybrid, profile hybrid, and profile hybrid plus cross-encoder
  in the retrieval evaluation pipeline.
