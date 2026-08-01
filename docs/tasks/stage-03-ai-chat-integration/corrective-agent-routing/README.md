# Stage 03: Corrective Agent Routing

Date: 2026-07-20

## Stage Goal

Make Agent 1's GOV.UK topic route operational for primary retrieval while
preventing one incorrect route from cascading into an incorrect answer. A
failed topic-scoped evidence review must trigger one global diagnostic pass and
an evidence-bounded attribution decision that sends feedback either to Agent 1
for rerouting or to the retrieval layer for an in-topic retry.

## Current Status

Status: implementation and initial live-model evaluation complete; evidence-gate
follow-up required.

## Branch

The current `stage/03-ai-chat-integration` branch is reused because the shared
worktree contains extensive user changes. No branch switch, commit, reset, or
history operation is part of this stage.

## Current Progress

- Agent 1 already emits the minimal `route` and `rewritten_query` contract.
- Retrieval, evidence review, answer generation, and answer Reflection already
  run in a bounded LangGraph workflow.
- One in-topic retrieval retry and one answer-revision retry already exist.
- The final answer Reflection already uses accepted evidence only.

## Main Gaps

- The simplified production planner currently keeps the physical retrieval
  namespace global, so Agent 1's topic does not guide primary retrieval.
- Evidence-review failure cannot distinguish a wrong topic from an in-topic
  retrieval miss.
- The graph has no validated Agent 3 -> Agent 1 reroute edge.
- Existing D1 and D2 isolated datasets do not evaluate failure attribution or
  route recovery.

## Stage Deliverables

- Topic-scoped primary retrieval driven by Agent 1's reviewed route.
- A global diagnostic retrieval pass used only after scoped evidence failure.
- A separate Retrieval Reflection contract, prompt, validator, and trace.
- Bounded `route_retry_count`, `retrieval_retry_count`, and state invalidation.
- Focused graph, contract, and policy tests.
- A recorded follow-up for an integrated failure-attribution evaluation set.

## Implemented Workflow

1. Agent 1 emits only `route` and `rewritten_query`.
2. Agent 2 retrieves within the selected GOV.UK topic and runs the evidence gate.
3. If scoped evidence fails, one isolated global diagnostic pass runs using the
   original question; its candidates are not answer evidence.
4. Retrieval Reflection attributes the failure:
   - `route_error` sends an evidence-validated topic and feedback to Agent 1;
   - `route_ok` or `retrieval_error` sends feedback to Agent 2 for one targeted retry;
   - missing facts or unsupported recovery terminate conservatively.
5. Accepted evidence alone reaches answer generation and the existing Safety
   Reflection stage.

The trace records route history, route retry count, diagnostic retry count, the
retrieval-reflection decision, and every agent input/output envelope.

## Live-Model Evaluation — 2026-07-20

Model: `llama3.1:8b` through local Ollama, `top_k=5`.

- Formal Agent 1 and Safety Reflection run:
  `corrective_agents_full_20260720` (`80` D1 cases and `140` D2 cases).
- Integrated workflow run:
  `corrective_workflow_full_20260720` (`80` D3 cases).
- Agent 1 route accuracy and macro-F1 were both `0.975` on D1.
- Safety Reflection first-pass macro-F1 was `0.8110`; guarded macro-F1 was
  `0.9573`, with false-approve rate `0.0000` and over-revision rate `0.0652`.
- D3 initial route accuracy was `77/80 = 0.9625` by direct record analysis.
- Retrieval Reflection ran on `1/80` cases, targeted Agent 2 once, targeted
  Agent 1 zero times, and did not recover that case.
- Three D3 route errors were not corrected. Two produced returned answers and
  one terminated conservatively.

The main observed blocker is upstream evidence-gate recall: some candidates
within a broad selected topic were accepted despite not supporting the exact
question, so the corrective diagnostic branch did not run. The next change
should strengthen semantic answer-point support checks without adding
question-specific route rules.
