# Backend Python Technical Architecture

Project: UK Immigration Agentic RAG Backend  
Framework: FastAPI  
Database: PostgreSQL + pgvector  
Current database: `uk_immigration_rag_db`  
Purpose: build a research-oriented backend for UK immigration advice using official GOV.UK guidance, RAG, initial Agentic RAG, citations, and later structured policy-rule lookup.

## 1. Architecture Summary

This backend is not a generic knowledge-base SaaS. It is a domain-specific research backend for a versioned UK immigration policy corpus.

The current system has three main layers:

```text
1. Data / Corpus Layer
   GOV.UK JSONL -> SourceDocument -> DocumentChunk -> pgvector

2. RAG Layer
   User question -> vector retrieval -> source-grounded answer -> citations

3. Agentic Layer
   User question -> category/intent detection -> clarification if needed -> planned RAG
```

The next planned layer is:

```text
4. Structured Rule Layer
   Fee / requirement / eligibility rules -> exact matching tool -> cited answer
```

## 2. Important Clarification: Is This Hybrid Retrieval?

Not yet in the strict academic sense.

### Current Retrieval

The current implemented retrieval is:

```text
Dense vector retrieval
+ metadata/category filtering
+ title-aware embedding text
+ lightweight title lexical boost
```

Implemented in:

```text
app/core/retrieval/service.py
app/core/vectorization/service.py
```

This means:

- Document chunks are embedded into pgvector.
- Queries are embedded and searched by vector similarity.
- Retrieval can be filtered by immigration category, such as `family-visas` or `work-visas`.
- Chunk embedding text includes title, category, URL, and content.
- Retrieval applies a lightweight title boost so queries like `Seasonal Worker visa` prefer chunks from pages with matching titles.

### What It Is Not Yet

It is not full hybrid retrieval yet because it does not combine:

```text
BM25 / keyword search
+ vector search
+ reranking
+ structured rule lookup
```

The current system is better described as:

```text
Category-filtered dense retrieval with lexical title boosting
```

### Planned Hybrid Retrieval

The target retrieval architecture should become:

```text
Agentic Router
  -> Category namespace selection
  -> Intent detection
  -> Retrieval tool selection

If general/policy explanation:
  -> Dense vector retrieval

If exact visa route or named page:
  -> Title/category boosted retrieval

If fee/table/requirement question:
  -> Structured rule lookup
  -> Supporting RAG citation

If retrieval uncertainty is high:
  -> Ask clarification or rerank
```

This future design can be described as:

```text
Agent-routed hybrid retrieval
```

## 3. Current Implementation Status

Last updated: 2026-04-22

Implemented:

- Modular FastAPI structure.
- SQLAlchemy models for:
  - `KnowledgeBase`
  - `SourceDocument`
  - `DocumentChunk`
  - `ImportRun`
  - `Conversation`
  - `Message`
- LLM provider/factory:
  - Ollama
  - OpenAI
  - DeepSeek
- Embedding provider/factory:
  - Ollama
  - OpenAI
- GOV.UK JSONL importer.
- Vectorization pipeline.
- Dense vector retrieval with category filter.
- Title-aware embedding text.
- Lightweight title lexical boost.
- Standard RAG endpoint.
- Initial Agentic RAG endpoint.
- Intent-aware clarification rules.
- Family visa fee grounding hint.

Verified:

- 123 GOV.UK test documents imported.
- 520 chunks generated.
- RAG smoke tests for:
  - family visa fee
  - Seasonal Worker visa
  - Student visa documents
  - Standard Visitor holiday/family visit
- Agentic clarification for:
  - ambiguous family visa fee
  - Skilled Worker eligibility
  - Student visa documents with CAS

Still pending:

- Alembic migration generation.
- Full production GOV.UK corpus import.
- Category namespace model or config.
- Structured fee rule lookup.
- Citation verifier.
- Conversation APIs.
- Evaluation pipeline.

## 4. High-Level System Diagram

```text
React Frontend
  |
  v
FastAPI API Layer
  |
  +-- /api/chat/rag
  |     -> RAGService
  |
  +-- /api/chat/agentic
  |     -> AgentService
  |
  +-- /api/documents
  |     -> DocumentService
  |
  +-- /api/import-runs
        -> ImportRunService

Core AI Layer
  |
  +-- LLMService
  |     -> LLMFactory
  |        -> Ollama / OpenAI / DeepSeek
  |
  +-- EmbeddingService
  |     -> EmbeddingFactory
  |        -> Ollama / OpenAI
  |
  +-- RetrievalService
  |     -> pgvector search
  |     -> category filter
  |     -> title lexical boost
  |
  +-- RAGService
  |     -> retrieval
  |     -> citation builder
  |     -> grounded generation
  |
  +-- AgentService
        -> category detection
        -> intent detection
        -> missing fact detection
        -> clarification or planned RAG

Data Layer
  |
  +-- PostgreSQL
  +-- pgvector
```

## 5. Current Folder Structure

```text
apps/backend-python/app/
  main.py
  config.py
  database.py

  api/
    health.py
    knowledge_base.py
    documents.py
    import_runs.py
    chat.py

  common/
    exceptions.py
    pagination.py

  core/
    llm/
      service.py
      factory.py
      interfaces.py
      providers/

    embedding/
      service.py
      factory.py
      interfaces.py
      providers/

    vectorization/
      service.py
      chunker.py
      text_cleaner.py
      token_counter.py

    retrieval/
      service.py

    rag/
      service.py
      prompts.py
      citation_builder.py

    agent/
      service.py

  domain/
    immigration/
      categories.py

  ingestion/
    govuk/
      importer.py
      normalizer.py
      schemas.py

  models/
    knowledge_base.py
    source_document.py
    document_chunk.py
    import_run.py
    conversation.py
    message.py

  schemas/
    chat.py
    citation.py
    document.py
    import_run.py
    knowledge_base.py

  services/
    knowledge_base_service.py
    document_service.py
    import_service.py

  scripts/
    import_govuk.py
```

## 6. Data Model

### KnowledgeBase

Represents a versioned GOV.UK immigration corpus.

```text
KnowledgeBase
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
```

### SourceDocument

Represents one GOV.UK page or source document.

```text
SourceDocument
  id
  knowledge_base_id
  title
  url
  category
  subcategory
  page_type
  content
  content_hash
  metadata
```

### DocumentChunk

Currently represents a searchable text chunk. In the future, this should move toward section-aware evidence blocks.

```text
DocumentChunk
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
```

Current chunk behavior:

- Chunking is still text-splitter based.
- Embedding text includes:

```text
Title
Category
URL
Content
```

- Citation snippet exposes only clean content.

### ImportRun

Tracks one GOV.UK import.

```text
ImportRun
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

## 7. Current RAG Flow

```text
POST /api/chat/rag
  -> RAGService.query()
      -> RetrievalService.search()
          -> EmbeddingService.embed_query()
          -> pgvector cosine search
          -> category filter
          -> title boost reranking
      -> CitationBuilder.build()
      -> grounding hint if applicable
      -> LLMService.generate()
  -> RAGQueryResponse
```

Response shape:

```json
{
  "question": "...",
  "answer": "...",
  "citations": [
    {
      "source_id": "chunk-id",
      "title": "Family visas: apply, extend or switch Overview",
      "url": "https://www.gov.uk/uk-family-visa",
      "category": "family-visas",
      "section_title": "Fees",
      "snippet": "...",
      "score": 0.95
    }
  ],
  "retrieval_count": 5,
  "agent_state": {
    "mode": "rag",
    "needs_clarification": false,
    "selected_categories": []
  }
}
```

## 8. Current Agentic RAG Flow

The current Agentic RAG is an MVP, not a full autonomous multi-agent system.

```text
POST /api/chat/agentic
  -> AgentService.query()
      -> detect_category()
      -> detect_intent()
      -> missing_required_facts()
      -> if facts missing:
            return clarification question
         else:
            call RAGService.query(category=selected_category)
```

Current agentic capabilities:

- Category routing:
  - `family-visas`
  - `work-visas`
  - `student-visas`
  - `tourist-short-stay-visas`
- Intent detection:
  - `fees`
  - `documents`
  - `eligibility`
  - `general`
- Missing fact detection:
  - relationship
  - inside/outside UK
  - job offer/sponsor
  - salary/occupation code
  - CAS
  - visitor purpose/duration
- Clarification before retrieval.
- Planned retrieval by category.

Example:

```text
User:
How much does a family visa cost?

Agent:
Needs clarification:
- What is your relationship to the person you want to join in the UK?
- Are you applying from inside or outside the UK?
```

Example:

```text
User:
I want to join my spouse from outside the UK. How much does a family visa cost?

Agent:
Category = family-visas
Intent = fees
Missing facts = none
RAG retrieval = family-visas only
Answer = GBP 1,938 with GOV.UK citation
```

## 9. Why Chunking Alone Cannot Solve Fees

For immigration advice, the hard problem is not only retrieval. It is condition matching.

Fee sections often contain several rows:

```text
Apply outside the UK
Apply in the UK

Cost if joining your partner, parent or child
GBP 1,938
GBP 1,321

Cost for adults who need to be looked after by a relative
GBP 3,413
GBP 1,321
```

If the user asks:

```text
I want to join my spouse from outside the UK. How much does it cost?
```

The system must match:

```text
relationship = spouse -> partner/parent/child row
location = outside UK -> outside UK column
```

This cannot be solved reliably by making chunks smaller. Smaller chunks may separate the table row, column header, and condition.

The better design is:

```text
Semantic retrieval for explanatory text
+ structured rule lookup for exact fee/requirement values
```

## 10. Planned Structured Rule Layer

The next architecture step is to add domain-specific structured rules.

```text
FeeRule
  id
  category
  route
  relationship
  application_location
  amount
  source_title
  source_url
  source_section
```

Example:

```json
{
  "id": "family_partner_child_outside_uk",
  "category": "family-visas",
  "route": "family_visa",
  "relationship": ["spouse", "partner", "parent", "child"],
  "application_location": "outside_uk",
  "amount": "GBP 1,938",
  "source_title": "Family visas: apply, extend or switch",
  "source_url": "https://www.gov.uk/uk-family-visa",
  "source_section": "Fees"
}
```

Target fee flow:

```text
User question
  -> Agentic Router
      -> intent = fees
      -> category = family-visas
      -> extract facts:
           relationship = spouse
           application_location = outside_uk
      -> if facts missing:
           ask clarification
      -> FeeRuleService.match()
      -> Answer from matched rule
      -> Attach GOV.UK citation
      -> Optional RAG explanation
```

This makes the system more reliable than pure RAG for exact values.

## 11. Target Retrieval Architecture

The desired final retrieval architecture is:

```text
Agentic Router
  -> select category namespace
  -> select retrieval tool

Retrieval tools:
  1. Vector retrieval
     For general policy explanation.

  2. Title/category boosted retrieval
     For named visa routes and source pages.

  3. Structured rule lookup
     For fee, requirement, and condition-dependent questions.

  4. Citation verifier
     Checks whether answer claims are supported by returned sources.
```

This should be described as:

```text
Agent-routed hybrid retrieval
```

## 12. Category Namespace Design

The user suggested 12 independent vector stores. The recommended implementation is logical namespaces first, not 12 physical tables.

Current:

```text
document_chunks.category
```

Recommended next:

```text
document_chunks.vector_namespace
```

Example namespaces:

```text
govuk_work_visas
govuk_student_visas
govuk_family_visas
govuk_tourist_short_stay_visas
...
```

Why logical namespaces first:

- Easier to implement.
- Easier to evaluate.
- Avoids 12 table migrations.
- Still gives category-isolated retrieval.
- Can later migrate to separate Qdrant collections or physical tables if needed.

## 13. Evaluation Architecture

The MSc evaluation should compare:

```text
1. General LLM
2. Standard RAG
3. Agentic RAG
4. Agentic RAG + structured rule lookup
```

Suggested evaluation categories:

- Factual lookup.
- Fee questions.
- Eligibility questions.
- Document checklist questions.
- Ambiguous scenario questions.
- Similar visa confusion cases.

Metrics:

- Answer correctness.
- Citation accuracy.
- Evidence groundedness.
- Clarification effectiveness.
- Wrong-fee rate.
- Retrieval precision@k.
- Latency.

## 14. Current APIs

```text
GET  /health
GET  /

GET  /api/knowledge-base
POST /api/knowledge-base
POST /api/knowledge-base/default

GET  /api/documents
GET  /api/documents/{id}

GET  /api/import-runs

POST /api/chat/simple
POST /api/chat/rag
POST /api/chat/agentic
POST /api/chat/query     legacy alias for RAG
```

## 15. Short-Term Roadmap

Recommended next backend tasks:

```text
1. Add vector_namespace field or namespace config.
2. Make AgentService return selected namespace in agent_state.
3. Add FeeRule config/model for common GOV.UK fee tables.
4. Add UserFactExtractor for relationship/location/route.
5. Add FeeRuleService.match().
6. Route fee questions to FeeRuleService before RAG.
7. Keep RAG as explanation/citation support.
8. Add citation verifier.
9. Build evaluation dataset.
```

## 16. One-Sentence Architecture Description

Current:

```text
A FastAPI-based initial Agentic RAG backend using category-filtered dense retrieval, title-boosted pgvector search, intent-aware clarification, and GOV.UK citations.
```

Target:

```text
An agent-routed hybrid retrieval backend that combines category-specific vector retrieval, structured immigration rule lookup, source-grounded generation, and citation verification for UK immigration advice.
```

