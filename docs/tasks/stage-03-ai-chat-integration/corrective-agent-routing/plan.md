# Stage 03 Corrective Agent Routing Plan

## Approach

Add corrective routing as explicit graph state rather than embedding retry
instructions in prose. The primary path remains short; diagnostic work is
activated only by evidence-review failure.

## Workstream 1: Typed Retrieval Reflection

Files likely touched:

- `app/core/agent_v2/contracts/workflow.py`
- `app/core/agent_v2/contracts/decisions.py`
- `app/core/agent_v2/agents/retrieval_reflection.py`
- `app/core/agent_v2/agents/__init__.py`

Expected outcome: strict, evidence-bounded failure-attribution schema and validator.

## Workstream 2: Scoped and Diagnostic Retrieval

Files likely touched:

- `app/core/agent_v2/graph/nodes/simple_retrieval_planning.py`
- `app/core/agent_v2/graph/nodes/evidence_review.py`
- `app/core/agent_v2/graph/nodes/tool_execution.py`
- new diagnostic preparation/reflection nodes.

Expected outcome: scoped initial pass, separately identified global diagnostic
pass, and no diagnostic evidence leakage into Agent 2.

## Workstream 3: Corrective Graph Edges

Files likely touched:

- `app/core/agent_v2/graph/state.py`
- `app/core/agent_v2/graph/routes.py`
- `app/core/agent_v2/graph/builder.py`
- `app/core/agent_v2/service.py`
- `app/core/agent_v2/graph/nodes/final_response.py`

Expected outcome: one validated reroute, one retrieval retry, explicit
termination, and traceable state invalidation.

## Verification Plan

```powershell
cd apps/backend-python
python -m pytest tests/test_agent_v2_architecture.py tests/test_agent_v2_supervisor.py tests/test_agent_workflow_contracts.py
```
