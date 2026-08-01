# Backend Core Package Map

`app/core` contains AI runtime services used by the Python backend. External
callers should import the public service entrypoints, not the internal agent or
RAG components.

## Public Entry Points

- `app.core.agent_core.service.get_agent_core_service`
  - Primary Agentic RAG facade for API, scripts, and evaluation.
- `app.core.agent_v2.service.get_agent_v2_service`
  - Migration alias that returns the Agent Core facade. The legacy class is
    retained only for characterization tests during migration.
- `app.core.rag.service.get_rag_service`
  - Standard RAG service for retrieval-grounded answer generation.
- `app.core.model_providers.get_model_provider_registry`
  - Capability registry for chat, embedding, and neural rerank providers.
- `app.core.llm.service.get_llm_service` and
  `app.core.embedding.service.get_embedding_service`
  - Compatibility facades backed by adapters owned by `model_providers/`.
- `app.core.retrieval.service.RetrievalService`
  - Vector retrieval over persisted GOV.UK chunks.

## Package Responsibilities

- `agent_core/`
  - Router, Handler registry, bounded ReAct, Context Builder, Skill extension
    protocol, Tool Catalog, Harness, evidence gates, checkpoints, and response
    assembly. New runtime code must target this package.

- `agent_v2/`
  - Legacy LangGraph implementation and compatibility instrumentation. It is
    not the architecture target and must not be imported by `agent_core/`
    except for the temporary public-event compatibility module.

- `model_providers/`
  - Chat, embedding, and rerank capability protocols, registry, normalized
    failures, and concrete OpenAI/Ollama/DeepSeek adapters.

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
  - Shared retrieval infrastructure. `methods/` owns independent dense and
    sparse recall, RRF fusion, neural Top-N rerank, and evidence selection.
    `hybrid_pipeline.py` is the three-layer pipeline used by
    `knowledge_base_search`.

- `embedding/` and `llm/`
  - Compatibility service paths; concrete provider ownership has moved to
    `model_providers/`.

- `vectorization/`
  - Text cleaning, chunking, token counting, and document vectorization.

## Agent Core Dependency Direction

```text
API -> AgentCoreService -> Router -> Handler
Handler -> ContextBuilder + Harness + Evidence/Final Gate
Harness -> Tool Catalog -> knowledge_base_search
knowledge_base_search -> HybridRetrievalPipeline -> retrieval/methods
retrieval/methods -> model provider capability protocols + persistence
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
