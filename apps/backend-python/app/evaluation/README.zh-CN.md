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

## 拆分式评估入口

如果希望减少计算资源开销，建议使用拆分式流程：

```text
1. 先跑一次裸 LLM baseline，保存输出。
2. 再跑一次 Standard RAG baseline，保存输出。
3. 再跑一次 Agentic RAG，保存输出。
4. 之后只离线读取结果目录做对比，不再重新调用模型。
```

默认情况下，拆分式入口**只评估单轮 case**，会跳过带 `turns` 的多轮 case。  
如果后续要恢复多轮评估，可以加 `--include-multi-turn`。

### 1. 裸 LLM baseline

不使用 RAG retrieval、不使用 agent、不使用 fee rule、不返回 citations：

```bash
python -m app.evaluation.run_llm_baseline_eval
```

常用模型指定方式：

```powershell
$env:LLM_MODEL='qwen3.5:9b'
python -m app.evaluation.run_llm_baseline_eval
```

默认输出到：

```text
app/evaluation/results/llm_baseline/<timestamp>/
```

输出文件包括：

```text
results.json
results.csv
summary.json
summary.svg
answers.md
```

### 2. Standard RAG baseline

只运行基础 RAG，不运行 agent tools：

```bash
python -m app.evaluation.run_rag_baseline_eval
```

常用模型指定方式：

```powershell
$env:LLM_MODEL='qwen3.5:9b'
python -m app.evaluation.run_rag_baseline_eval
```

默认输出到：

```text
app/evaluation/results/rag_baseline/<timestamp>/
```

如果想让 RAG 使用 expected category 作为人工路由上限对照：

```powershell
python -m app.evaluation.run_rag_baseline_eval --rag-category-mode expected
```

### 3. Agentic RAG

只运行 Agentic RAG，不运行 Standard RAG baseline：

```bash
python -m app.evaluation.run_agent_system_eval
```

常用模型指定方式：

```powershell
$env:LLM_MODEL='qwen3.5:9b'
python -m app.evaluation.run_agent_system_eval
```

默认输出到：

```text
app/evaluation/results/agent_system/<timestamp>/
```

### 4. 离线对比

对比已经生成的结果目录，不重新调用 LLM：

```bash
python -m app.evaluation.compare_eval_outputs \
  --llm app/evaluation/results/llm_baseline/<timestamp> \
  --rag app/evaluation/results/rag_baseline/<timestamp> \
  --agent app/evaluation/results/agent_system/<timestamp>
```

PowerShell 示例：

```powershell
python -m app.evaluation.compare_eval_outputs `
  --llm app/evaluation/results/llm_baseline/<timestamp> `
  --rag app/evaluation/results/rag_baseline/<timestamp> `
  --agent app/evaluation/results/agent_system/<timestamp>
```

默认输出到：

```text
app/evaluation/results/comparison/<timestamp>/
```

输出文件：

```text
comparison.json        每个 case 的 LLM / RAG / Agent 对比
comparison.csv         表格版对比，包含三边 answer
answers_comparison.md  方便人工阅读的并排回答
summary.json           汇总对比指标
```

自动对比里包含两类指标：

```text
agent 内部行为指标：
category_accuracy、tool_selection_accuracy、rule_match_accuracy 等。

更客观的 answer-level 指标：
strict_automatic_quality_score
strict_automatic_quality_accuracy
automatic_answer_quality_score
content_correctness_accuracy / content_correctness_score
grounded_answer_quality_accuracy / grounded_answer_quality_score
fee_value_exactness_accuracy
citation_precision_proxy
citation_support_accuracy / citation_support_score
unsupported_risk_proxy
concision_score
directness_score
over_answer_accuracy
```

论文或报告中建议优先使用 `strict_automatic_quality_score` 和人工盲审分数进行 LLM / RAG / Agentic RAG 三方比较；agent 内部行为指标只用于解释 Agentic RAG 为什么改进。

## 更客观的人工盲审评分

自动指标适合快速回归，但不等于真实答案质量。更客观的实验建议生成盲审表：

```powershell
python -m app.evaluation.build_human_review_set `
  --llm app/evaluation/results/llm_baseline/<timestamp> `
  --rag app/evaluation/results/rag_baseline/<timestamp> `
  --agent app/evaluation/results/agent_system/<timestamp>
```

默认输出到：

```text
app/evaluation/results/human_review/<timestamp>/
```

主要文件：

```text
human_review.csv      隐藏系统名的评分表
human_review.jsonl    JSONL 版本
blind_key.json        review_id 到真实系统的映射，不要给评分者看
rubric.md             0-2 分评分标准
```

评分维度：

```text
correctness_0_2
completeness_0_2
groundedness_0_2
citation_support_0_2
clarification_0_2
unsupported_risk_0_2
```

填完 `human_review.csv` 后汇总：

```powershell
python -m app.evaluation.summarize_human_review `
  --review-csv app/evaluation/results/human_review/<timestamp>/human_review.csv `
  --blind-key app/evaluation/results/human_review/<timestamp>/blind_key.json
```

输出：

```text
app/evaluation/results/human_review_summary/<timestamp>/summary.csv
app/evaluation/results/human_review_summary/<timestamp>/summary.json
```

默认会读取：

```text
app/evaluation/cases/agentic_rag_smoke.jsonl
```

使用自定义题集：

```bash
python -m app.evaluation.run_agent_system_eval --cases app/evaluation/cases/my_eval.jsonl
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
