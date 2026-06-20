# LangChain Agent Architecture Plan

Date: 2026-06-20

## Approach

Migrate from the infrastructure inward: first preserve rich LangChain messages,
then expose typed tools, then replace the supervisor with a compiled graph, and
finally migrate tests and evaluation diagnostics.

## Workstream 1: Model Contract

Files likely touched:

- `apps/backend-python/app/core/llm/interfaces.py`
- `apps/backend-python/app/core/llm/service.py`
- `apps/backend-python/app/core/llm/providers/*.py`

Add an async message invocation API that can bind tools and return `AIMessage`.
Keep `generate()` as a compatibility wrapper for non-agent RAG callers.

## Workstream 2: LangChain Tools

Files likely touched:

- `apps/backend-python/app/core/agent_v2/tools/*.py`
- new request-scoped tool factory module

Define typed model-visible inputs and runtime-injected dependencies. Normalize
tool outputs and map executed calls into `ToolCallTrace`.

## Workstream 3: LangGraph Workflow

Files likely touched:

- `apps/backend-python/app/core/agent_v2/supervisor.py`
- `apps/backend-python/app/core/agent_v2/agents/*.py`
- new graph state/workflow modules

Build explicit query/tool, evidence/answer, critic, retry, revise, clarify, and
refuse nodes. Use conditional edges and counters to enforce bounded behavior.

## Workstream 4: Compatibility and Verification

Preserve `AgentV2Service`, `RAGQueryResponse`, `AgentState`, citations, and
conversation memory. Migrate focused tests before running the full suite.

## Verification Plan

```powershell
cd apps/backend-python
python -m pytest tests/test_agent_v2_supervisor.py tests/test_agent_tool_policy.py
python -m pytest
python -m app.evaluation.run_agentic_rag_eval
```

The evaluation command may require PostgreSQL, vector data, and configured model
credentials; any unavailable dependency must be reported explicitly.

