# Backend Python Task List

Project: UK Immigration Agentic RAG Backend  
Backend role: research-oriented FastAPI backend for GOV.UK immigration RAG, Agentic RAG, citations, and evaluation.

## Current Direction

This backend should not become a generic enterprise knowledge-base platform. It should be a domain-specific, research-friendly backend for a UK immigration policy corpus.

Key decisions:
                                      
- Use Python FastAPI as the main MSc backend.
- Keep the modular design style from the previous NestJS backend.
- Keep AI model provider/factory design for LLM and embedding model management.
- Use a domain-specific knowledge base design for GOV.UK immigration data.
- Do not implement a full job queue in the first version.
- Use a lightweight `ImportRun` model to track GOV.UK corpus imports.
- Build standard RAG before Agentic RAG.

## Milestone Overview

| Milestone | Goal | Output | Status |
| --- | --- | --- | --- |
| B0 | Backend architecture alignment | Final backend design docs | Done |
| B1 | Project structure refactor | Modular FastAPI folder structure | Done |
| B2 | Domain data models | KnowledgeBase, SourceDocument, DocumentChunk, ImportRun | In progress |
| B3 | AI model management | LLM and embedding provider/factory layer | Done |
| B4 | GOV.UK importer | Import cleaned GOV.UK data into corpus | In progress |
| B5 | Vectorization pipeline | Clean, chunk, embed, and store chunks | In progress |
| B6 | Standard RAG baseline | RAG endpoint with citations | In progress |
| B7 | Conversation support | Conversation and message persistence | In progress |
| B8 | Agentic RAG | Planner, clarification, verifier | In progress |
| B8.5 | Agent-routed hybrid retrieval | Namespace routing, structured rule lookup, citation verifier | Not started |
| B9 | Evaluation support | Baseline comparison and result storage | Not started |

## B0: Backend Architecture Alignment

Goal: finalize the backend design before implementation.

- [x] Decide Python FastAPI as the main backend.
- [x] Decide to preserve NestJS-style modular service design.
- [x] Decide not to use a full Job model for the first version.
- [x] Decide to use lightweight `ImportRun`.
- [x] Decide the knowledge base should be domain-specific for UK immigration.
- [x] Review current `apps/backend-python/app` implementation.
- [x] Decide which current files can be reused.
- [x] Decide which current files should be replaced during refactor.

Acceptance criteria:

- Backend design is clear enough to start implementation.
- The architecture supports RAG, Agentic RAG, citation display, and evaluation.

## B1: Project Structure Refactor

Goal: refactor the current simple backend into a modular backend.

Target structure:

```text
app/
  main.py
  config.py
  database.py

  common/
  api/
  domain/
  models/
  schemas/
  services/
  core/
  ingestion/
  scripts/
```

Tasks:

- [x] Create `app/common`.
- [x] Create `app/api`.
- [x] Create `app/domain/immigration`.
- [x] Create `app/models`.
- [x] Create `app/schemas`.
- [x] Create `app/services`.
- [x] Create `app/core/llm`.
- [x] Create `app/core/embedding`.
- [x] Create `app/core/vectorization`.
- [x] Create `app/core/retrieval`.
- [x] Create `app/core/rag`.
- [x] Create `app/core/agent`.
- [x] Create `app/ingestion/govuk`.
- [x] Move existing router logic into `app/api`.
- [x] Move existing service logic into `app/core` or `app/services`.
- [x] Keep imports clean and avoid circular dependencies.

Acceptance criteria:

- App still starts with `uvicorn app.main:app --reload --port 8000`.
- API route registration is centralized in `main.py`.
- No business logic is placed directly inside API route functions.

## B2: Domain Data Models

Goal: create data models that fit a versioned GOV.UK immigration corpus.

### KnowledgeBase

- [x] Add `KnowledgeBase` SQLAlchemy model.
- [x] Add Pydantic schemas.
- [x] Add service methods for create, get active, and list.
- [ ] Add update method.
- [x] Include embedding and retrieval configuration fields.

Required fields:

```text
id
name
domain
source
source_base_url
version_label
embedding_provider
embedding_model
embedding_dimensions
chunking_strategy
chunk_size
chunk_overlap
retrieval_strategy
top_k
is_active
created_at
updated_at
```

### SourceDocument

- [x] Add `SourceDocument` SQLAlchemy model.
- [x] Add Pydantic schemas.
- [x] Link document to `KnowledgeBase`.
- [x] Store GOV.UK page identity and source metadata.

Required fields:

```text
id
knowledge_base_id
title
url
category
subcategory
page_type
content_hash
last_crawled_at
last_updated_at
metadata
created_at
updated_at
```

### DocumentChunk

- [x] Add `DocumentChunk` SQLAlchemy model.
- [x] Add pgvector embedding column.
- [x] Link chunk to `SourceDocument` and `KnowledgeBase`.
- [x] Store citation-friendly metadata.

Required fields:

```text
id
knowledge_base_id
document_id
chunk_index
section_title
content
content_hash
embedding
token_count
url
category
metadata
created_at
```

### ImportRun

- [x] Add `ImportRun` SQLAlchemy model.
- [x] Add service methods to create, complete, and fail import runs.
- [x] Use it to track GOV.UK corpus import status.

Required fields:

```text
id
knowledge_base_id
source_file
corpus_version
status
document_count
chunk_count
skipped_count
error_message
started_at
finished_at
```

Acceptance criteria:

- Alembic migration can create the new tables.
- Models support citation, evaluation, and corpus versioning.
- Full Job model is not required for the first version.

## B3: AI Model Management

Goal: keep the strong provider/factory design from the NestJS backend.

### LLM Layer

- [x] Define `LLMProvider` protocol/interface.
- [x] Implement `LLMFactory`.
- [x] Implement `LLMService`.
- [x] Add provider for Ollama.
- [x] Add provider for OpenAI.
- [x] Add provider for DeepSeek.
- [x] Support normal generation.
- [ ] Support streaming later if needed by frontend.

Suggested interface:

```python
class LLMProvider(Protocol):
    async def generate(self, prompt: str, system_prompt: str | None = None) -> str:
        ...
```

### Embedding Layer

- [x] Define `EmbeddingProvider` protocol/interface.
- [x] Implement `EmbeddingFactory`.
- [x] Implement `EmbeddingService`.
- [x] Add provider for Ollama embeddings.
- [x] Add provider for OpenAI embeddings.
- [x] Keep dimensions configurable.

Suggested interface:

```python
class EmbeddingProvider(Protocol):
    async def embed_query(self, text: str) -> list[float]:
        ...

    async def embed_documents(self, texts: list[str]) -> list[list[float]]:
        ...
```

Environment variables:

```env
LLM_PROVIDER=ollama
LLM_MODEL=qwen2.5:14b
LLM_BASE_URL=http://localhost:11434

EMBEDDING_PROVIDER=ollama
EMBEDDING_MODEL=nomic-embed-text
EMBEDDING_DIMENSIONS=768
```

Acceptance criteria:

- LLM provider can be switched from `.env`.
- Embedding provider can be switched from `.env`.
- RAG code does not depend directly on one model vendor.

## B4: GOV.UK Importer

Goal: import cleaned GOV.UK immigration data into the backend.

Tasks:

- [x] Confirm cleaned data file path.
- [x] Confirm cleaned data schema.
- [x] Implement `GovUkNormalizer`.
- [x] Implement `GovUkImporter`.
- [x] Create default `KnowledgeBase` for GOV.UK immigration.
- [x] Import source documents.
- [x] Skip duplicate documents using `content_hash`.
- [x] Create `ImportRun` record.
- [x] Report import counts and skipped counts.
- [x] Add script entry point for import.
- [x] Run importer against cleaned GOV.UK test corpus.
- [x] Validate imported document count through `/api/documents`.
- [ ] Run importer against the full cleaned GOV.UK corpus.
- [ ] Improve/validate category inference for imported documents.
- [x] Re-vectorize the full 123-document test corpus.

Suggested command:

```bash
python -m app.scripts.import_govuk --file data/extraction/text/govuk_pages_full_text.jsonl
```

Acceptance criteria:

- Cleaned GOV.UK data can be imported repeatedly.
- Duplicate imports do not create duplicate documents.
- Import result is visible through `ImportRun`.

## B5: Vectorization Pipeline

Goal: convert imported GOV.UK documents into searchable vector chunks.

Pipeline:

```text
SourceDocument
  -> TextCleaner
  -> Chunker
  -> TokenCounter
  -> EmbeddingService
  -> DocumentChunk store
```

Tasks:

- [x] Implement or reuse `TextCleaner`.
- [x] Implement chunking strategy.
- [x] Preserve `title`, `url`, `category`, and `section_title` in chunk metadata.
- [x] Generate embeddings through `EmbeddingService`.
- [x] Store chunks in `DocumentChunk`.
- [ ] Add vector index support with pgvector.
- [ ] Add tests for chunk metadata preservation.
- [x] Vectorize one imported GOV.UK family visa document as a smoke test.

Acceptance criteria:

- Imported documents are split into chunks.
- Each chunk has content, embedding, URL, category, and section title.
- Vector search can retrieve relevant chunks.

## B6: Standard RAG Baseline

Goal: build the baseline system required for MSc evaluation.

Call chain:

```text
Chat API
  -> RAGService
      -> RetrievalService
          -> EmbeddingService
          -> DocumentChunk vector search
      -> CitationBuilder
      -> LLMService
      -> response with citations
```

Tasks:

- [x] Implement `RetrievalService`.
- [x] Implement vector similarity search.
- [x] Add optional category filtering.
- [x] Implement `CitationBuilder`.
- [x] Implement `RAGService`.
- [x] Add source-grounded RAG prompt.
- [x] Add endpoint `POST /api/chat/rag`.
- [x] Return answer with citations.
- [x] Add insufficient evidence fallback.
- [x] Verify no-evidence RAG fallback response.
- [x] Run RAG against vectorized imported data and verify citation response.
- [x] Run RAG against a broader vectorized corpus and verify citation behavior across family, work, student, and visitor categories.
- [ ] Build a formal evaluation set for answer quality scoring.

Response shape:

```json
{
  "answer": "...",
  "citations": [
    {
      "source_id": "chunk-id",
      "title": "Skilled Worker visa",
      "url": "https://www.gov.uk/skilled-worker-visa",
      "category": "work-visas",
      "section_title": "Eligibility",
      "snippet": "...",
      "score": 0.82
    }
  ],
  "agent_state": {
    "mode": "rag",
    "needs_clarification": false,
    "selected_categories": []
  }
}
```

Acceptance criteria:

- Standard RAG can answer factual UK immigration questions.
- Every answer returns GOV.UK citations.
- The baseline can be used in later experiments.

## B7: Conversation Support

Goal: support multi-turn dialogue before building Agentic RAG.

Tasks:

- [x] Add `Conversation` model.
- [x] Add `Message` model.
- [ ] Store user messages.
- [ ] Store assistant messages.
- [ ] Store citations on assistant messages.
- [ ] Store lightweight agent state on assistant messages.
- [ ] Add conversation APIs.

Suggested APIs:

```text
POST /api/conversations
GET /api/conversations/{id}
POST /api/conversations/{id}/messages
```

Acceptance criteria:

- Multi-turn chat can be persisted.
- Agentic clarification can use previous user answers.

## B8: Agentic RAG

Goal: add agentic behavior after the standard RAG baseline is stable.

Agent flow:

```text
User query
  -> Planner
  -> ClarificationChecker
  -> RetrievalService
  -> RAGService
  -> CitationVerifier
  -> Final response
```

Tasks:

- [x] Add immigration domain category config.
- [x] Implement intent/category planner.
- [x] Implement missing information checker.
- [x] Implement clarification question generation.
- [x] Implement planned retrieval.
- [x] Add domain-specific clarification rules for family fee, skilled worker eligibility, student documents, and visitor purpose questions.
- [ ] Implement citation verifier.
- [x] Add endpoint `POST /api/chat/agentic`.
- [x] Return agent state for frontend display.

Clarification examples:

```text
Skilled Worker:
- Do you already have a job offer from a UK licensed sponsor?
- Do you know the occupation code and salary?
- Are you applying from inside or outside the UK?

Student visa:
- Have you received a CAS from a licensed student sponsor?
- What course level are you applying for?
- Are you applying from inside or outside the UK?
```

Acceptance criteria:

- Agent asks clarification questions for underspecified scenarios.
- Agent selects relevant immigration categories before retrieval.
- Agent avoids unsupported claims when citations are weak.

## B8.5: Agent-Routed Hybrid Retrieval

Goal: upgrade the current category-filtered dense retrieval into a more reliable domain-specific hybrid retrieval architecture.

Current retrieval status:

```text
Dense vector retrieval
+ category filtering
+ title-aware embedding text
+ lightweight title lexical boost
```

This is not strict hybrid retrieval yet. The planned design is:

```text
Agentic Router
  -> select category namespace
  -> detect intent
  -> choose retrieval tool

Retrieval tools:
  1. Vector retrieval for general explanation
  2. Title/category boosted retrieval for named routes
  3. Structured rule lookup for fee and requirement questions
  4. Citation verifier before final answer
```

Tasks:

- [ ] Add `vector_namespace` concept to documents/chunks or knowledge-base config.
- [ ] Map the immigration categories into stable retrieval namespaces.
- [ ] Make `AgentService` return selected namespace in `agent_state`.
- [ ] Add structured `FeeRule` config or model for common GOV.UK fee tables.
- [ ] Add `UserFactExtractor` for relationship, application location, route, and applicant type.
- [ ] Add `FeeRuleService.match()` for deterministic fee lookup.
- [ ] Route fee questions to structured rule lookup before normal RAG generation.
- [ ] Keep RAG as supporting explanation and citation context.
- [ ] Add citation verifier to check whether answer claims are supported by sources.
- [ ] Add retrieval comparison tests: dense only vs namespace routed vs structured rule lookup.

Acceptance criteria:

- Fee questions do not rely only on chunk similarity.
- Similar visa routes are less likely to be mixed up.
- The system can explain which retrieval tool was selected.
- The architecture can be evaluated as `Standard RAG` vs `Agentic RAG` vs `Agentic Hybrid RAG`.

## B9: Evaluation Support

Goal: support dissertation experiments comparing general LLM, standard RAG, and Agentic RAG.

Tasks:

- [ ] Define evaluation question schema.
- [ ] Add evaluation data file support.
- [ ] Implement script to run general LLM baseline.
- [ ] Implement script to run standard RAG baseline.
- [ ] Implement script to run Agentic RAG.
- [ ] Store outputs consistently.
- [ ] Add scoring fields for manual evaluation.
- [ ] Export results to CSV or JSON.

Suggested question types:

| Type | Purpose |
| --- | --- |
| factual | Direct policy lookup |
| scenario | User-specific immigration situation |
| ambiguous | Tests clarification behavior |

Acceptance criteria:

- Evaluation outputs can be used directly in dissertation tables.
- Experiments are reproducible.

## Immediate Implementation Order

Use this order when starting coding:

1. Refactor project structure.
2. Add data models and migrations.
3. Implement AI provider/factory layer.
4. Implement GOV.UK importer.
5. Implement vectorization pipeline.
6. Implement standard RAG with citations.
7. Add conversation persistence.
8. Add Agentic RAG.
9. Add agent-routed hybrid retrieval and structured rule lookup.
10. Add evaluation scripts.

## Implementation Log

| Date | Update | Verification |
| --- | --- | --- |
| 2026-04-22 | Added modular backend structure, domain models, AI provider/factory layer, GOV.UK importer skeleton, vectorization pipeline, retrieval/RAG services, and initial agentic endpoint. | `python -m compileall app`, `python -c "import app.main"`, `pytest -q`, and FastAPI `/health` TestClient check passed. |
| 2026-04-22 | Clarified backend retrieval architecture: current system is category-filtered dense retrieval with title boost, while the target is agent-routed hybrid retrieval with structured rule lookup. | Updated `03_BACKEND_ARCHITECTURE.md` and added B8.5 implementation tasks. |

## Current Verification Status

- [x] Python syntax compilation passes.
- [x] `app.main` imports successfully.
- [x] Pytest placeholder passes.
- [x] `/health` route returns HTTP 200 through FastAPI TestClient.
- [x] `/api/chat/agentic` clarification path returns HTTP 200 without requiring retrieval.
- [x] `/api/chat/simple` works when `LLM_MODEL` is temporarily set to an installed local Ollama model (`llama3.1:8b`).
- [ ] Local environment still appears to override `LLM_MODEL` as `qwen2.5:14b`; this model is not installed in local Ollama.
- [x] Default backend database changed to `uk_immigration_rag_db`.
- [x] New clean database `uk_immigration_rag_db` created.
- [x] Tables initialized successfully with `init_db()`.
- [x] DB-backed endpoints pass against the new clean database.
- [x] GOV.UK test corpus import without vectorization succeeded.
- [ ] Database migration has not been generated yet.
- [x] PostgreSQL/pgvector vectorized smoke test passed for one GOV.UK family visa document.
- [x] Full 123-document GOV.UK test corpus was vectorized into 520 chunks.
- [x] RAG smoke tests passed for family, student, visitor, and Seasonal Worker examples.
- [ ] Full production corpus vectorized import has not been tested yet.

## Interface Test Log

| Date | Test | Result | Notes |
| --- | --- | --- | --- |
| 2026-04-22 | `GET /health` | Pass | Returned HTTP 200 and model configuration. |
| 2026-04-22 | `GET /` | Pass | Returned backend service metadata. |
| 2026-04-22 | `POST /api/chat/agentic` with underspecified Skilled Worker question | Pass | Returned clarification state and follow-up question. |
| 2026-04-22 | `POST /api/chat/simple` with default config | Blocked | Local Ollama does not have `qwen2.5:14b`. |
| 2026-04-22 | `POST /api/chat/simple` with temporary `LLM_MODEL=llama3.1:8b` | Pass | Returned `Hello!`. |
| 2026-04-22 | DB-backed endpoints with default config | Blocked | Default config points to `rag_db`, which does not match Docker Compose. |
| 2026-04-22 | DB-backed endpoints with temporary `DATABASE_URL=.../memora_db` | Blocked | Existing database has old tables; `knowledge_bases.domain` is missing. |
| 2026-04-22 | Created clean database `uk_immigration_rag_db` | Pass | Avoids old `memora_db` schema conflicts. |
| 2026-04-22 | `init_db()` against `uk_immigration_rag_db` | Pass | Tables and pgvector extension initialized. |
| 2026-04-22 | `POST /api/knowledge-base/default` | Pass | Created/read default GOV.UK Immigration Knowledge Base. |
| 2026-04-22 | `GET /api/knowledge-base` | Pass | Returned default knowledge base. |
| 2026-04-22 | `GET /api/documents` before import | Pass | Returned empty list. |
| 2026-04-22 | `GET /api/import-runs` before import | Pass | Returned empty list. |
| 2026-04-22 | `POST /api/chat/rag` before vectorized data | Pass | Returned insufficient-evidence fallback. |
| 2026-04-22 | GOV.UK test JSONL import with `--no-vectorize` | Pass | Imported 123 source documents and created one completed `ImportRun`. |
| 2026-04-22 | `GET /api/documents?limit=3` after import | Pass | Returned imported GOV.UK documents; total = 123. |
| 2026-04-22 | `GET /api/import-runs?limit=3` after import | Pass | Returned completed import run; documents = 123, chunks = 0. |
| 2026-04-22 | Vectorize one imported family visa document | Pass | Generated 5 `DocumentChunk` rows with embeddings. |
| 2026-04-22 | Retrieval search for family visa cost | Pass | Returned 3 relevant chunks with scores around 0.72-0.79. |
| 2026-04-22 | `POST /api/chat/rag` for family visa cost | Pass | Returned answer with 3 GOV.UK citations. |
| 2026-04-22 | `POST /api/chat/agentic` for spouse family visa cost | Pass | After heuristic fix, skipped unnecessary clarification, selected `family-visas`, returned answer with citations. |
| 2026-04-22 | Vectorize first 20 additional documents | Pass | Total chunks increased to 74. |
| 2026-04-22 | Vectorize student, visitor, and Seasonal Worker target documents | Pass | Total chunks increased to 140. |
| 2026-04-22 | Re-vectorize all 123 test documents with title-aware embedding text | Pass | Created 520 chunks. |
| 2026-04-22 | RAG multi-category smoke test | Mixed then improved | Family, student, visitor worked; Seasonal Worker initially retrieved similar worker visas. |
| 2026-04-22 | Add title-aware embedding and title lexical boost | Pass | Seasonal Worker query now ranks Seasonal Worker citations at the top. |
| 2026-04-22 | Add intent-aware clarification rules | Pass | Ambiguous family fee asks for relationship/location; Skilled Worker eligibility asks for job offer and salary/occupation code. |
| 2026-04-22 | Add family partner fee grounding hint | Pass | Spouse/outside-UK family visa fee now returns GBP 1,938 from the correct GOV.UK fee row. |
| 2026-04-22 | Domain unit tests | Pass | 6 tests cover category detection, intent detection, and missing fact logic. |

## Known Retrieval Issues

- Agentic RAG now routes ambiguous family visa fee questions into clarification before generation.
- Family visa spouse/outside-UK fee questions use a grounding hint to match the correct GOV.UK fee row and avoid adult-dependent-relative fee leakage.
- Retrieval now uses title-aware embeddings and a lightweight title lexical boost, but this should later be compared against hybrid search or reranking for the dissertation.

## Things To Avoid For Now

- [ ] Do not build a full async Job queue yet.
- [ ] Do not build multi-user RBAC yet.
- [ ] Do not expand NestJS backend further.
- [ ] Do not build a generic file-upload knowledge platform first.
- [ ] Do not implement complex multi-agent collaboration before standard RAG evaluation.
