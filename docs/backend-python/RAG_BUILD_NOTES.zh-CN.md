# Backend Python RAG Build Notes

本文件记录当前 `apps/backend-python` 的 GOV.UK RAG 数据构建与检索策略。

## 数据提取与转换

GOV.UK 原始 HTML 由爬虫保存到：

```text
apps/backend-python/data/extraction/raw/govuk_pages.jsonl
apps/backend-python/data/extraction/raw/govuk_pages_categories.jsonl
```

转换脚本：

```powershell
cd apps/backend-python
python -m app.scripts.convert_govuk_html_to_text --input data\extraction\raw\govuk_pages.jsonl --output data\extraction\text\govuk_pages_text.jsonl
```

转换后的 `text` 字段是 Markdown 文本，不再是扁平纯文本：

- `h1-h6` -> Markdown heading；
- `ul/li` -> Markdown bullet list；
- `ol/li` -> numbered list；
- `table` -> Markdown table，保留表头和列关系；
- GOV.UK notice -> `Note: ...`；
- 同时输出 `sections`，包含 `level/title/path/text/text_length`。

## Topic 与 Category

GOV.UK `Visas and immigration` 页面中的 12 个 `Topics` 作为最外层目录。

转换阶段会从 `govuk_pages_categories.jsonl` 展开：

```json
{
  "topic_slug": "work-visas",
  "topic_name": "Work in the UK",
  "category_path": ["Work in the UK", "Skilled Worker visa"]
}
```

`topic_name` 用于展示和语义上下文，`topic_slug` 用于稳定过滤和评估标签。

## Chunking

导入脚本：

```powershell
python -m app.scripts.import_govuk --file data\extraction\text\govuk_pages_text.jsonl --replace-existing-url
```

向量化时优先使用 Markdown section-aware chunking：

- 先按 Markdown heading 拆 section；
- 小 section 直接作为 chunk；
- 超长 section 再用递归 splitter 二次切分；
- 二次切分后的 chunk 会补回 heading path；
- chunk metadata 保存 `topic_slug/topic_name/category_path/section_path/section_title`。

## Hybrid Retrieval

`RAGService` 和 Agentic RAG 都通过 `RetrievalService.search()` 检索，因此共享同一套检索能力。

当前检索是 hybrid：

- pgvector 向量召回候选；
- 查询时对候选池计算 BM25；
- 使用 vector rank、BM25 rank、BM25 score 和 metadata boost 融合排序；
- metadata boost 使用 title、topic、category path、section title、section path。
Agentic RAG router 也会显式输出 `selected_topic_slug` / `selected_topic_name` / `selected_topics`，
底层检索仍以 `topic_slug` namespace 过滤，因此 RAG 和 Agentic RAG 共用同一套 hybrid retrieval。

这样能改善签证名称、费用、文档、章节标题等关键词强相关问题的命中质量。

## Evaluation

扩展评估集：

```text
apps/backend-python/app/evaluation/cases/agentic_rag_final_expanded.jsonl
```

该集合目前包含 104 条 case，显式标注 `topic_slug/topic_name`，覆盖 12 个 GOV.UK 顶层 topic，且每个 topic 至少 5 条。
新增 topic/section gate 用例覆盖：
- Standard Visitor study 问题不应落到 Study topic；
- Student visa CAS/documents 问题不应落到 Standard Visitor；
- Skilled Worker documents 不应混进 Seasonal Worker；
- Seasonal Worker horticulture 不应混进 Skilled Worker。

快速回归集：

```text
apps/backend-python/app/evaluation/cases/agentic_rag_final_short_15.jsonl
```

该集合包含 15 条 case，覆盖 12 个顶层 topic，并保留 fee rule、clarification、
no-evidence refusal、topic gate 和 section gate。完整 expanded 评估耗时过长时，
优先用它做快速质量门槛。
