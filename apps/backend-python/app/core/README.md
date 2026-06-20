# Backend Core Package Map

`app/core` contains AI runtime services used by the Python backend. External
callers should import the public service entrypoints, not the internal agent or
RAG components.

## Public Entry Points

- `app.core.agent_v2.service.get_agent_v2_service`
  - Agentic RAG service for API, scripts, and evaluation.
- `app.core.rag.service.get_rag_service`
  - Standard RAG service for retrieval-grounded answer generation.
- `app.core.llm.service.get_llm_service`
  - Base LLM service shared by RAG, agent flows, API endpoints, and tests.
- `app.core.embedding.service.get_embedding_service`
  - Base embedding service shared by retrieval and vectorization.
- `app.core.retrieval.service.RetrievalService`
  - Vector retrieval over persisted GOV.UK chunks.

## Package Responsibilities

- `agent_v2/`
  - LangGraph Agentic RAG orchestration.
  - Owns typed graph state, tools, policies, prompts, tracing, clarification,
    rule/retrieval flow, critic checks, and no-evidence fallback.

- `memory/`
  - Reusable conversation memory persistence for multi-turn flows.

- `rules/`
  - Reusable deterministic policy/rule lookups, currently fee rules.

- `verification/`
  - Reusable answer and citation verification helpers.

- `rag/`
  - Standard RAG answer generation.
  - Builds GOV.UK context, calls retrieval, builds citations, calls the LLM.

- `retrieval/`
  - Vector search over `DocumentChunk` rows.
  - Applies category/namespace filters, lightweight title reranking, and
    retrieval-derived grounding hints.
  - Keep reranking in `reranker.py` and prompt grounding hints in
    `grounding.py`.

- `embedding/`
  - Embedding provider abstraction for query and document embeddings.

- `llm/`
  - LLM provider abstraction for answer generation.

- `vectorization/`
  - Text cleaning, chunking, token counting, and document vectorization.

## Current Agentic RAG Dependency Direction

```text
agent_v2
  -> memory
  -> rules
  -> verification
  -> rag
      -> retrieval
          -> embedding
      -> llm
      -> citation_builder

rag
  -> retrieval
      -> embedding
  -> llm
  -> citation_builder
```

Vector data is prepared outside this dependency chain:

```text
ingestion/govuk
  -> core/vectorization
  -> models/source_document.py + models/document_chunk.py
  -> core/retrieval
```

Keep this direction intact. The agent layer may choose retrieval as a tool, but
it should not own embedding, chunking, provider configuration, or GOV.UK import
logic.

The legacy `app/routers` package and old `app/services/llm.py`,
`app/services/rag.py`, and `app/services/vectorization.py` paths have been
removed so there is one active AI service path through `app/core`.
