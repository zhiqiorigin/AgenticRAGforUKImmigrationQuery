# Stage 03 Corrective Agent Routing Analysis

## Scope Inspected

- `app/core/agent_v2/graph/builder.py`
- `app/core/agent_v2/graph/routes.py`
- `app/core/agent_v2/graph/state.py`
- `app/core/agent_v2/graph/nodes/simple_retrieval_planning.py`
- `app/core/agent_v2/graph/nodes/evidence_review.py`
- `app/core/agent_v2/graph/nodes/critic.py`
- `app/core/agent_v2/contracts/workflow.py`
- `app/core/agent_v2/policies/tool_policy.py`
- `app/core/agent_v2/tools/search_tools.py`
- Agent v2 architecture and supervisor tests.

## Existing Project Shape

The graph currently performs scope decision, Agent 1 planning, policy-approved
tool execution, evidence review, Agent 2 generation, and final answer
Reflection. Evidence review can return to query planning for one targeted
retrieval retry. Final Reflection can return to Agent 2 for one local answer
revision.

The default `SimpleRetrievalPlanningNode` records Agent 1's topic on the query
plan but sets `RetrievalPlan.primary_namespace=None` and enables global fallback.
Consequently the route is evaluated but is not operational in the primary
retrieval boundary.

The existing final Reflection input is intentionally narrow: question, draft,
accepted evidence, and citations. It cannot reliably infer whether a failure
originated in routing or retrieval because it has no comparison evidence. That
contract must remain narrow for answer auditing.

## Design Decision

Use the same Reflection model in a separate retrieval-audit mode and tool
contract. Invoke it only after the scoped evidence gate fails and after a
separate global diagnostic pass. This follows the corrective-RAG pattern while
keeping answer Reflection independently testable.

## Risks

- A wrong route may still return superficially relevant scoped evidence and not
  trigger diagnostics. This stage mitigates evidence-gate failures; a later
  integrated evaluation must quantify residual silent route errors.
- Global diagnostic candidates may be noisy. Validation therefore requires
  topic provenance before rerouting.
- Additional retrieval and Reflection calls increase latency only on failure
  paths; this overhead must be measured later.
- The current worktree has overlapping uncommitted changes, so edits must remain
  narrowly scoped and must not rewrite unrelated files.

## Verification Baseline

```powershell
cd apps/backend-python
python -m pytest tests/test_agent_v2_architecture.py tests/test_agent_v2_supervisor.py tests/test_agent_workflow_contracts.py
```
