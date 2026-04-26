# Backend Python 技术架构

项目：英国移民 Agentic RAG 后端  
框架：FastAPI  
数据库：PostgreSQL + pgvector  
当前数据库：`uk_immigration_rag_db`  
目的：使用官方 GOV.UK 指南、RAG、初始 Agentic RAG、引用，以及后续结构化政策规则查询，构建面向英国移民建议的研究型后端。

## 1. 架构摘要

该后端不是通用知识库 SaaS。它是面向版本化英国移民政策语料库的领域特定研究后端。

当前系统有三个主要层：

```text
1. Data / Corpus Layer
   GOV.UK JSONL -> SourceDocument -> DocumentChunk -> pgvector

2. RAG Layer
   User question -> vector retrieval -> source-grounded answer -> citations

3. Agentic Layer
   User question -> category/intent detection -> clarification if needed -> planned RAG
```

下一步计划层：

```text
4. Structured Rule Layer
   Fee / requirement / eligibility rules -> exact matching tool -> cited answer
```

## 2. 重要澄清：这是否是 Hybrid Retrieval？

严格的学术意义上，还不是。

### 当前 Retrieval

当前已实现的 retrieval 是：

```text
Dense vector retrieval
+ metadata/category filtering
+ title-aware embedding text
+ lightweight title lexical boost
```

实现位置：

```text
app/core/retrieval/service.py
app/core/vectorization/service.py
```

这意味着：

- Document chunks 会被嵌入到 pgvector。
- Queries 会被 embedding，并通过 vector similarity 搜索。
- Retrieval 可以按 immigration category 过滤，例如 `family-visas` 或 `work-visas`。
- Chunk embedding text 包含 title、category、URL 和 content。
- Retrieval 应用轻量级 title boost，使 `Seasonal Worker visa` 这样的 query 优先返回 title 匹配的页面 chunks。

### 目前还不是的内容

它还不是完整 hybrid retrieval，因为它尚未组合：

```text
BM25 / keyword search
+ vector search
+ reranking
+ structured rule lookup
```

当前系统更适合描述为：

```text
带 lexical title boosting 的 category-filtered dense retrieval
```

### 计划中的 Hybrid Retrieval

目标 retrieval 架构应发展为：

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

这个未来设计可以描述为：

```text
Agent-routed hybrid retrieval
```

## 3. 当前实现状态

最后更新：2026-04-22

已实现：

- 模块化 FastAPI 结构。
- SQLAlchemy models：
  - `KnowledgeBase`
  - `SourceDocument`
  - `DocumentChunk`
  - `ImportRun`
  - `Conversation`
  - `Message`
- LLM provider/factory：
  - Ollama
  - OpenAI
  - DeepSeek
- Embedding provider/factory：
  - Ollama
  - OpenAI
- GOV.UK JSONL importer。
- Vectorization pipeline。
- 带 category filter 的 dense vector retrieval。
- Title-aware embedding text。
- 轻量级 title lexical boost。
- Standard RAG endpoint。
- 初始 Agentic RAG endpoint。
- Intent-aware clarification rules。
- Family visa fee grounding hint。

已验证：

- 已导入 123 个 GOV.UK test documents。
- 已生成 520 个 chunks。
- RAG smoke tests 覆盖：
  - family visa fee
  - Seasonal Worker visa
  - Student visa documents
  - Standard Visitor holiday/family visit
- Agentic clarification 覆盖：
  - ambiguous family visa fee
  - Skilled Worker eligibility
  - Student visa documents with CAS

仍待完成：

- Alembic migration generation。
- 完整 production GOV.UK corpus import。
- Category namespace model 或 config。
- Structured fee rule lookup。
- Citation verifier。
- Conversation APIs。
- Evaluation pipeline。

## 4. 高层系统图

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

## 5. 当前文件夹结构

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

## 6. 数据模型

### KnowledgeBase

表示一个版本化 GOV.UK 移民语料库。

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

表示一个 GOV.UK 页面或 source document。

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

当前表示一个可搜索的文本 chunk。未来应向 section-aware evidence blocks 演进。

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

当前 chunk 行为：

- Chunking 仍基于 text splitter。
- Embedding text 包含：

```text
Title
Category
URL
Content
```

- Citation snippet 只暴露 clean content。

### ImportRun

追踪一次 GOV.UK import。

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

## 7. 当前 RAG Flow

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

响应结构：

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

## 8. 当前 Agentic RAG Flow

当前 Agentic RAG 是 MVP，不是完整 autonomous multi-agent system。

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

当前 agentic capabilities：

- Category routing：
  - `family-visas`
  - `work-visas`
  - `student-visas`
  - `tourist-short-stay-visas`
- Intent detection：
  - `fees`
  - `documents`
  - `eligibility`
  - `general`
- Missing fact detection：
  - relationship
  - inside/outside UK
  - job offer/sponsor
  - salary/occupation code
  - CAS
  - visitor purpose/duration
- Clarification before retrieval。
- Planned retrieval by category。

示例：

```text
User:
How much does a family visa cost?

Agent:
Needs clarification:
- What is your relationship to the person you want to join in the UK?
- Are you applying from inside or outside the UK?
```

示例：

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

## 9. 为什么仅靠 Chunking 无法解决费用问题

对于移民建议，困难点不只是 retrieval，而是 condition matching。

费用部分通常包含多行：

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

如果用户询问：

```text
I want to join my spouse from outside the UK. How much does it cost?
```

系统必须匹配：

```text
relationship = spouse -> partner/parent/child row
location = outside UK -> outside UK column
```

这无法通过让 chunks 更小来可靠解决。更小的 chunks 可能会把 table row、column header 和 condition 分开。

更好的设计是：

```text
Semantic retrieval for explanatory text
+ structured rule lookup for exact fee/requirement values
```

## 10. 计划中的结构化规则层

下一步架构是添加领域特定的结构化规则。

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

示例：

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

目标 fee flow：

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

这使系统在处理精确数值时比 pure RAG 更可靠。

## 11. 目标 Retrieval 架构

期望的最终 retrieval 架构是：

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

这应描述为：

```text
Agent-routed hybrid retrieval
```

## 12. Category Namespace 设计

用户建议使用 12 个独立 vector stores。推荐先实现 logical namespaces，而不是 12 张物理表。

当前：

```text
document_chunks.category
```

建议下一步：

```text
document_chunks.vector_namespace
```

示例 namespaces：

```text
govuk_work_visas
govuk_student_visas
govuk_family_visas
govuk_tourist_short_stay_visas
...
```

为什么先使用 logical namespaces：

- 更容易实现。
- 更容易评估。
- 避免 12 次 table migrations。
- 仍然提供 category-isolated retrieval。
- 后续如有需要，可以迁移到独立 Qdrant collections 或物理表。

## 13. 评估架构

MSc evaluation 应比较：

```text
1. General LLM
2. Standard RAG
3. Agentic RAG
4. Agentic RAG + structured rule lookup
```

建议 evaluation categories：

- Factual lookup。
- Fee questions。
- Eligibility questions。
- Document checklist questions。
- Ambiguous scenario questions。
- Similar visa confusion cases。

Metrics：

- Answer correctness。
- Citation accuracy。
- Evidence groundedness。
- Clarification effectiveness。
- Wrong-fee rate。
- Retrieval precision@k。
- Latency。

## 14. 当前 APIs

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

## 15. 短期路线图

推荐的下一批后端任务：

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

## 16. 一句话架构描述

当前：

```text
A FastAPI-based initial Agentic RAG backend using category-filtered dense retrieval, title-boosted pgvector search, intent-aware clarification, and GOV.UK citations.
```

目标：

```text
An agent-routed hybrid retrieval backend that combines category-specific vector retrieval, structured immigration rule lookup, source-grounded generation, and citation verification for UK immigration advice.
```
