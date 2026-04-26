# Agentic RAG 直接评估模块

这个目录提供一个不经过 FastAPI 接口的评估入口。它直接在 Python 中调用：

```text
RAGService
AgentService
SessionLocal
```

用途：

- 对比 Standard RAG 和 Agentic RAG。
- 验证 Agentic RAG 是否会在信息不足时提出澄清问题。
- 检查是否选择了正确签证类别。
- 检查 intent、selected tool 和 extracted facts 是否符合预期。
- 检查是否命中了预期的结构化 rule。
- 检查是否返回 GOV.UK citations。
- 生成 JSON、CSV 和 SVG 图表结果，方便写论文或做阶段评估。

## 运行方式

在后端目录执行：

```bash
cd apps/backend-python
python -m app.evaluation.run_agentic_rag_eval
```

默认会读取：

```text
app/evaluation/cases/agentic_rag_smoke.jsonl
```

默认输出到：

```text
app/evaluation/results/<timestamp>/
```

输出文件：

```text
results.json    每个 case 的完整回答、citations、agent_state 和检查结果
results.csv     适合表格查看的扁平结果
summary.json    按 mode 汇总的通过率、平均延迟、平均 citations 等
summary.svg     可直接打开查看的评估图表
```

## 常用命令

只跑 Agentic RAG：

```bash
python -m app.evaluation.run_agentic_rag_eval --modes agentic
```

只跑前 2 个 case：

```bash
python -m app.evaluation.run_agentic_rag_eval --limit 2
```

让 Standard RAG 也使用 expected category 过滤，作为“带人工路由的 RAG”对照：

```bash
python -m app.evaluation.run_agentic_rag_eval --rag-category-mode expected
```

使用自定义题集：

```bash
python -m app.evaluation.run_agentic_rag_eval --cases app/evaluation/cases/my_eval.jsonl
```

## 题集格式

每一行是一个 JSON case：

```json
{
  "id": "family_fee_ambiguous",
  "question": "How much does a family visa cost?",
  "tags": ["family", "fees", "ambiguous"],
  "expected_category": "family-visas",
  "expected_intent": "fees",
  "expected_selected_tool": "clarification",
  "expected_needs_clarification": true,
  "expected_missing_fact_contains": ["relationship", "inside or outside"],
  "notes": "Agentic RAG should ask for missing relationship/location instead of guessing a fee."
}
```

支持的检查字段：

```text
expected_category
expected_intent
expected_selected_tool
expected_matched_rule_id
expected_extracted_facts
expected_needs_clarification
expected_missing_fact_contains
min_citations
expected_answer_contains
expected_citation_url_contains
expected_citation_title_contains
```

## 如何判断 Agentic RAG 是否更好

建议先看这些指标：

- ambiguous case 中，Agentic RAG 是否触发 clarification。
- specific case 中，Agentic RAG 是否不再多问，直接回答。
- selected category 是否正确。
- intent 是否正确。
- selected tool 是否符合预期，例如缺少信息时选择 `clarification`，信息足够时选择 `vector_retrieval`。
- 对于结构化问题，是否命中了预期的 `matched_rule_id`。
- extracted facts 是否正确，例如 spouse/outside UK/CAS/visit duration。
- citations 是否来自正确 GOV.UK 页面。
- fee 类问题是否返回正确费用。
- 与 Standard RAG 相比，错误回答和错误 citation 是否减少。

注意：这里的自动检查是启发式评估，不等于最终人工评分。论文实验里建议保留 `results.json`，再补一列人工 correctness / groundedness / citation accuracy 分数。
