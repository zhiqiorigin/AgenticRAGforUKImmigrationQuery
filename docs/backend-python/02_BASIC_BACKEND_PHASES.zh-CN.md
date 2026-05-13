# 基础后端阶段化实现计划

本文档描述项目应如何从最小可运行后端逐步实现到可评估的 Standard RAG。Agentic RAG 的完整设计见：

```text
05_AGENTIC_RAG_SYSTEM.zh-CN.md
```

## 目标

先实现一个稳定、可复现、可评估的基础 RAG 后端，再在其上扩展 Agentic RAG。

基础阶段的核心目标不是做复杂 agent，而是确保：

- 后端可以稳定启动。
- GOV.UK 数据可以导入。
- 文档可以被切分、向量化、检索。
- RAG 可以基于 GOV.UK 来源回答问题。
- 每个回答都能返回 citations。
- 可以通过 Python evaluation 脚本直接评估效果。

## 阶段 1：最小 FastAPI 后端

目标：建立最基础的后端骨架。

实现内容：

- FastAPI app 入口。
- 配置管理。
- 数据库连接。
- 健康检查接口。
- 基础目录结构。

主要目录：

```text
app/
  main.py
  config.py
  database.py
  api/
  models/
  schemas/
  services/
```

验收标准：

- `uvicorn app.main:app --reload --port 8000` 可以启动。
- `GET /health` 返回 HTTP 200。
- `python -c "import app.main"` 可以成功运行。

当前状态：已完成。

## 阶段 2：领域数据模型

目标：建立适合 GOV.UK 移民语料库的数据结构。

核心模型：

```text
KnowledgeBase
SourceDocument
DocumentChunk
ImportRun
```

作用：

- `KnowledgeBase`：表示一个版本化知识库。
- `SourceDocument`：表示一个 GOV.UK 页面。
- `DocumentChunk`：表示可检索的文本块和 embedding。
- `ImportRun`：记录一次导入过程。

验收标准：

- 数据库可以创建这些表。
- 文档、chunk 和 knowledge base 可以关联。
- 导入过程可以记录成功、失败、数量和跳过数量。

当前状态：基本完成，Alembic migration 仍需补齐。

## 阶段 3：GOV.UK 数据导入

目标：将 GOV.UK 数据从抓取结果逐步导入数据库。

流程：

```text
Extraction
  -> GOV.UK HTML JSONL
  -> cleaned text JSONL

Ingestion
  -> cleaned text JSONL
  -> SourceDocument
  -> ImportRun
```

Extraction 说明见：

```text
06_GOVUK_EXTRACTION.zh-CN.md
```

Importer 流程：

```text
GOV.UK JSONL
  -> GovUkNormalizer
  -> GovUkImporter
  -> KnowledgeBase
  -> SourceDocument
  -> ImportRun
```

实现内容：

- 读取 cleaned GOV.UK JSONL。
- 标准化标题、URL、正文和 metadata。
- 推断 immigration category。
- 创建默认 GOV.UK immigration knowledge base。
- 使用 `content_hash` 跳过重复文档。
- 写入 import run 结果。

建议命令：

```bash
cd apps/backend-python
python -m app.scripts.import_govuk --file data/extraction/text/govuk_pages_full_text.jsonl --no-vectorize
```

验收标准：

- 可以重复导入数据。
- 重复导入不会创建重复文档。
- `/api/documents` 可以看到导入结果。
- `/api/import-runs` 可以看到导入记录。

当前状态：测试语料导入已完成；完整生产语料仍需测试。

## 阶段 4：向量化与检索

目标：把导入文档转成可搜索的向量 chunks。

流程：

```text
SourceDocument
  -> TextCleaner
  -> Chunker
  -> TokenCounter
  -> EmbeddingService
  -> DocumentChunk
  -> pgvector search
```

实现内容：

- 文本清洗。
- 文本分块。
- token 估算。
- 生成 embeddings。
- 存储 `DocumentChunk`。
- 使用 pgvector 做相似度检索。
- 保留 title、URL、category、section title 等 citation metadata。

当前检索方式：

```text
Dense vector retrieval
+ category filtering
+ title-aware embedding text
+ title lexical boost
```

验收标准：

- 每个 chunk 有 content、embedding、URL、category。
- vector search 可以返回相关 chunks。
- named route 查询，例如 Seasonal Worker visa，可以优先返回正确页面。

当前状态：123 个测试文档已向量化为 520 个 chunks。

## 阶段 5：Standard RAG 基线

目标：实现论文实验中的基础 RAG baseline。

调用链：

```text
question
  -> RetrievalService
  -> CitationBuilder
  -> RAG prompt
  -> LLMService
  -> answer + citations
```

实现内容：

- `RAGService`。
- `RetrievalService`。
- `CitationBuilder`。
- source-grounded prompt。
- insufficient evidence fallback。
- `POST /api/chat/rag`。

验收标准：

- 可以回答事实型英国移民问题。
- 每个回答都带 GOV.UK citations。
- 没有足够证据时返回保守 fallback。
- 可以作为 Standard RAG baseline 参与评估。

当前状态：已完成基础版本。

## 阶段 6：直接 Python Evaluation

目标：不通过 HTTP API，直接调用 Python 模块评估 RAG 和 Agentic RAG。

入口：

```bash
cd apps/backend-python
python -m app.evaluation.run_agent_system_eval
```

直接调用：

```text
RAGService
AgentService
SessionLocal
```

输出：

```text
app/evaluation/results/<timestamp>/results.json
app/evaluation/results/<timestamp>/results.csv
app/evaluation/results/<timestamp>/summary.json
app/evaluation/results/<timestamp>/summary.svg
```

用途：

- 跑固定评估题集。
- 对比 Standard RAG 和 Agentic RAG。
- 输出 CSV 供人工评分。
- 输出 SVG 图表辅助观察效果。

当前状态：已完成基础 runner 和 smoke case。

## 阶段 7：Agentic RAG 扩展

目标：在 Standard RAG 稳定后添加 agentic 行为。

这里只保留阶段位置，完整设计见：

```text
05_AGENTIC_RAG_SYSTEM.zh-CN.md
```

基础扩展内容：

- category detection。
- intent detection。
- missing fact detection。
- clarification question。
- planned retrieval。
- agent state 返回。

验收标准：

- 信息不足时先澄清，不直接乱答。
- 信息足够时按类别检索并回答。
- 返回 `agent_state`，便于前端和 evaluation 分析。

当前状态：初步 MVP 已实现。

## 推荐开发顺序

```text
1. 最小 FastAPI 后端
2. 数据模型
3. GOV.UK 导入
4. 向量化与检索
5. Standard RAG
6. Python evaluation
7. Agentic RAG
8. 结构化规则查询
9. Citation verifier
10. 论文评估数据集
```

## 当前最重要的基础任务

- 生成 Alembic migration。
- 测试完整 production GOV.UK corpus 导入。
- 为 chunk metadata preservation 添加测试。
- 为 retrieval 加更正式的 precision@k 评估。
- 继续扩展 evaluation dataset。
- 将 Standard RAG 结果和 Agentic RAG 结果稳定导出，便于论文对比。
