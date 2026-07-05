# Agentic RAG Evidence Control Upgrade Requirements

## Goal

Improve the Agentic RAG system by addressing the architecture layer most likely
responsible for weak faithfulness and context quality in `middle50_eval_1`.

## Current Outcome Target

- Preserve the current answer-point coverage advantage over standard RAG.
- Improve RAGAS faithfulness, context precision, and context recall by reducing
  adjacent-route evidence accepted into Agent 2.
- Avoid further broad prompt rewrites until failure attribution shows generation
  is the main bottleneck.

## Scope

- `apps/backend-python/app/core/agent_v2`
- `apps/backend-python/app/core/retrieval`
- Focused unit tests for deterministic route, intent, and evidence support
  behavior.

## Non-Goals

- Do not change frontend or BFF contracts.
- Do not add a new model provider or dependency.
- Do not treat routing quality as a thesis headline metric.
- Do not optimize sparse-label P@5 as a primary metric until gold sources are
  expanded.
