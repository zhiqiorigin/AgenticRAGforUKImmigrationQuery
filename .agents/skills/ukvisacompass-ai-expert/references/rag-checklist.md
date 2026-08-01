# Backend RAG Checklist

Use this checklist for backend RAG or Agentic RAG work.

## Read First

- `apps/backend-python/README.md`
- `apps/backend-python/app`
- relevant docs under `apps/backend-python/doc/` when present
- relevant evaluation files under `apps/backend-python/app/evaluation/`

## Preserve

- Citation metadata and source traceability.
- Namespace-aware retrieval boundaries.
- Clarification before guessing.
- Structured fee/rule lookup behavior.
- Existing API contracts consumed by the BFF or frontend.

## Watch For

- Cross-visa-route retrieval contamination.
- Silent citation loss.
- Prompt changes that remove source grounding.
- Tool routing changes without evaluation coverage.
- New environment variables not reflected in `.env.example`.

