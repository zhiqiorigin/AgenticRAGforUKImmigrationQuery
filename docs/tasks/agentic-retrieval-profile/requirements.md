# Agentic Retrieval Profile Requirements

## Goal

Upgrade the first Agent V2 planning step from label-oriented query
understanding toward executable retrieval planning. The system should keep the
three-node architecture while allowing the planner to choose bounded hybrid
retrieval behavior for each query.

## Scope

- Keep the current Agent V2 graph structure intact.
- Preserve existing tool schemas exposed to the model.
- Add a deterministic `RetrievalProfile` contract to `RetrievalPlan`.
- Use profile-based weights and candidate limits inside retrieval.
- Do not add an external cross-encoder dependency in this stage.

## Behavioral Contract

- `route_id` and topic namespace remain retrieval safety boundaries.
- `intent` remains a lightweight planning signal, not the main output.
- The first planning node must produce an executable retrieval profile.
- Retrieval profile values are selected by code policy, not model-generated
  arbitrary numbers.
- Retrieval traces should expose the chosen profile for evaluation.

## Verification

- Focused Agent V2 planning tests.
- Retrieval service tests.
- Full backend Python test suite when practical.
