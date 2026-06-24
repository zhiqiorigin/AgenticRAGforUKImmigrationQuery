# Agent and RAG Evaluation

Treat model-mediated behavior as a versioned system, not a one-off response.

## Evaluation Design

- Build datasets with normal, ambiguous, adversarial, stale, conflicting, and
  tool-failure cases.
- Store expected outcomes and invariants; avoid exact prose matching where
  semantics matter.
- Measure correctness, grounding, citations, clarification, route/tool selection,
  argument validity, completion, safety, latency, tokens, and cost.
- Trace model calls, retrieval, state transitions, tool arguments, validation
  failures, retries, citations, and terminal reasons.
- Attribute failures to dataset, prompt, model, retrieval, routing, tool,
  orchestration, policy data, contract, or infrastructure.
- Compare with a recorded baseline and define blocking regression thresholds.

## Release Gates

- Test schemas, validators, state transitions, and deterministic rules.
- Contract-test API, tool, persistence, and provider boundaries.
- Add cases for changed prompts, routes, retrieval, tool policy, clarification,
  or answer behavior.
- Inspect traces for errors hidden by aggregate scores.
- Block critical safety, authorization, unsupported-policy, citation, or contract
  regressions even when average scores improve.

## Common Commands

```powershell
cd apps/backend-python
python -m pytest
python -m app.evaluation.run_agent_system_eval
```

If evaluation cannot run, report why, narrower evidence collected, and the
unverified behavioral risk.
