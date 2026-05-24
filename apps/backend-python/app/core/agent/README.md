# Agentic RAG Package Map

The `agent` package owns orchestration and policy-answer control flow. It does
not own embeddings, vector search, chunking, or LLM provider integrations.

## Quick Reading Guide

If you are trying to understand the agent flow, read files in this order:

1. `service.py`
   - Public entrypoint used by FastAPI, scripts, and evaluation.
   - Loads conversation memory before the run and persists it after the run.

2. `orchestrator.py`
   - The main story of one agentic request.
   - Decides whether the request asks a clarification question, uses a
     deterministic rule, or falls back to vector RAG.
   - Calls reflection before returning the final response.

3. `components/router.py`
   - Converts user input plus memory into an `AgentRoute`.
   - The route contains category, intent, extracted facts, missing facts, and
     the initial selected tool.

4. `tools/tool_executor.py`
   - Executes the selected tool.
   - Clarification and fee-rule answers are built directly here.
   - Vector retrieval delegates to `core/rag/service.py`, then annotates the
     returned response as agentic.

5. `reflection/response_finalizer.py`
   - Applies the reflection verdict.
   - Approves, revises once, asks clarification, or falls back to a no-evidence
     answer.

High-level flow:

```text
service.py
  -> orchestrator.py
  -> components/       plan category, intent, facts, missing facts, tool choice
  -> tools/            select/execute agent tools
  -> reflection/       verify candidate answer, revise once, or refuse
  -> core/memory       persist/reload conversation state
```

External core packages used by agent tools:

```text
agent/tools/tool_executor.py
  -> core/rules/fee_rule_service.py
  -> core/verification/citation_verifier.py
  -> core/rag/service.py
      -> core/retrieval/service.py
      -> core/retrieval/grounding.py
          -> core/embedding/service.py
      -> core/rag/citation_builder.py
      -> core/llm/service.py

ingestion/govuk + core/vectorization
  -> populate SourceDocument and DocumentChunk
  -> retrieval reads those chunks
```

## Root Files

- `service.py`
  - Thin API-facing compatibility layer.
  - Loads conversation memory, calls `AgentOrchestrator`, persists response.
  - Keep FastAPI/scripts/evaluation imports pointed here.
  - Does not expose `rag_service` or `reflection_agent` directly. Test or
    runtime overrides should be injected through `AgentOrchestrator`.

- `orchestrator.py`
  - Coordinates the full Agentic RAG flow.
  - Does not implement individual tool behavior or reflection details.
  - Receives explicit component dependencies: state builder, policy evidence
    agent, tool executor, and response finalizer.

- `response_builder.py`
  - Centralizes `RAGQueryResponse` and `AgentState` construction for agent
    tool outputs.

## `components/`

Planning and deterministic understanding components.

- `state.py`
  - Builds `AgentWorkingState` from request fields and memory.

- `policy_evidence.py`
  - Boundary for the Policy Evidence Agent.

- `planner.py`
  - Wrapper around router/fact extraction.

- `router.py`
  - Detects category, namespace, intent, facts, missing facts, and initial tool.

- `fact_extractor.py`
  - Deterministic extraction of user facts.

- `tool_policy.py`
  - Isolates selected-tool policy from orchestration.

## `tools/`

Agent-specific tool selection and execution adapters.

- `tool_selector.py`
  - Tool names and basic selection constants.

- `tool_executor.py`
  - Executes the selected tool and returns a draft `RAGQueryResponse`.
  - Calls `core/rag/service.py` for `vector_retrieval`.
  - Calls `core/rules/fee_rule_service.py` for deterministic fee rules.
  - Calls `core/verification/citation_verifier.py` for low-level checks.
  - Delegates response-shape construction to `response_builder.py`.
  - Owns the optional `rag_service` dependency because RAG is one agent tool,
    not the identity of `AgentService`.

## `reflection/`

Candidate answer contracts, evidence packaging, reflection, and finalization.

- `contracts.py`
  - Internal dataclasses: `CandidateAnswer`, `EvidencePack`,
    `ReflectionVerdict`.

- `candidate.py`
  - Builds candidate answers for reflection.

- `evidence.py`
  - Builds evidence packs and marks evidence sufficiency.

- `reflection.py`
  - Bounded deterministic Reflection Agent.

- `response_finalizer.py`
  - Applies reflection metadata, no-evidence fallback, and revise-once logic.

## Design Rules

- Keep `agent` as the controller layer.
- Keep reusable memory in `core/memory`.
- Keep deterministic policy rules in `core/rules`.
- Keep reusable citation/answer verification in `core/verification`.
- Keep embeddings in `core/embedding`.
- Keep vector search in `core/retrieval`.
- Keep retrieval-derived prompt hints in `core/retrieval/grounding.py`, not in
  generic RAG orchestration.
- Keep chunking/vectorization in `core/vectorization`.
- Keep LLM provider logic in `core/llm`.
- Keep RAG prompt/context generation in `core/rag`.
- Do not move GOV.UK ingestion into `agent`; ingestion populates data that RAG
  tools consume.

Deferred Query Understanding / Query Rewrite is tracked in:

```text
docs/tasks/stage-02-backend-rebuild/gaps/README.md
```
