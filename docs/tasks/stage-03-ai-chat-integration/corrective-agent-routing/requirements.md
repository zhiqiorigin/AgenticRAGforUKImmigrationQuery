# Stage 03 Corrective Agent Routing Requirements

## Goal

Implement evidence-based failure attribution without turning the final safety
Reflection contract into an overloaded workflow controller.

## Functional Requirements

- Agent 1 continues to expose only `route` and `rewritten_query`.
- The initial retrieval pass uses Agent 1's final reviewed topic as its physical
  namespace.
- The initial scoped search does not silently mix global candidates.
- When scoped evidence is sufficient, the workflow proceeds directly to Agent
  2 without a diagnostic pass.
- When scoped evidence is insufficient or a material answer point is uncovered,
  the workflow may run one global diagnostic retrieval using the original query.
- Retrieval Reflection must classify the failure as one of:
  `route_ok`, `route_error`, `retrieval_error`, `missing_user_facts`, or
  `no_supported_evidence`.
- `route_error` is valid only when the proposed topic is one of the 12 official
  GOV.UK topics and at least one diagnostic candidate carries that topic.
- A validated route error returns to Agent 1 once with the previous route,
  diagnostic topic, and concise feedback.
- A retrieval error keeps the route fixed and permits at most one targeted
  retrieval retry.
- A route change invalidates the old bundle, evidence pack, draft, citations,
  tool queue, and active-pass state before a new scoped pass.
- The existing answer Reflection remains responsible for draft support and
  unsafe assistance. It continues to receive accepted evidence only.
- The graph must terminate after one route retry, one retrieval retry, and one
  answer revision rather than oscillating.

## Contract Requirements

- Retrieval Reflection uses its own strict Pydantic/tool schema.
- Diagnostic candidates are explicitly untrusted and cannot become answer
  evidence until a new scoped retrieval and evidence review accepts them.
- All retry decisions, feedback targets, previous routes, and pass identifiers
  are recorded in traces.

## Evaluation Requirements

- Preserve the existing D1 and D2 isolated evaluations.
- Add focused deterministic tests for routing and state transitions now.
- Treat a new integrated dataset with injected route and retrieval failures as
  a required follow-up before making a thesis claim about recovery.
- Future integrated metrics must include failure-attribution Macro-F1, feedback
  target accuracy, route recovery rate, retrieval recovery rate, unnecessary
  reroute rate, final task accuracy, and additional calls.

## Non-Goals

- Unlimited multi-agent loops.
- Free-form model selection of arbitrary tools or topics.
- Passing rejected or global diagnostic candidates into answer generation.
- Replacing the current D1/D2 thesis results before a new frozen evaluation.
