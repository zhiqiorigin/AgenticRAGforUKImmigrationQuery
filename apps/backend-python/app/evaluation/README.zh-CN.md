# UKVisaCompass 论文评估管道

本目录维护 Stage 02 后端评估流程，用于比较三类系统：

1. `llm_baseline`：只使用通用 LLM，不使用 GOV.UK 检索、citations、规则工具或 reflection。
2. `rag_baseline`：使用 GOV.UK 检索和 citations，但不使用 agent planning、fee rules 或 reflection。
3. `agentic_rag`：使用路由、事实抽取、clarification、fee rule、RAG tool、citation verification 和 bounded Reflection Agent。

## 目录结构

顶层只保留三步正式入口、文档、cases 和 results：

```text
app/evaluation/
  step1_generate_system_outputs.py
  step2_score_outputs.py
  step3_judge_outputs.py
  cases/
  results/
  pipelines/
```

具体实现放在：

```text
app/evaluation/pipelines/
  system_outputs.py
  score_outputs.py
  judge_outputs.py
```

## 正式测试流程

先进入后端目录：

```powershell
cd apps/backend-python
```

### Step 1: 运行三套系统并保存结果

```powershell
python -m app.evaluation.step1_generate_system_outputs --cases app/evaluation/cases/agentic_rag_smoke.jsonl
```

这一步会运行：

- `llm_baseline`
- `rag_baseline`
- `agentic_rag`

输出目录：

```text
app/evaluation/results/system_outputs/<system_timestamp>/
```

主要文件：

```text
config.json
dataset.json
raw_outputs.json
raw_outputs.jsonl
```

### Step 2: 用标准 score pipeline 生成分数

```powershell
python -m app.evaluation.step2_score_outputs `
  --input-dir app/evaluation/results/system_outputs/<system_timestamp>
```

输出目录：

```text
app/evaluation/results/scored_outputs/<score_timestamp>/
```

主要文件：

```text
automatic_metrics.json
summary.md
charts.html
charts_data.json
human_review.csv
human_review.jsonl
blind_key.json
rubric.md
scored_outputs.json
scored_outputs.jsonl
```

### Step 3: 用 evaluation agent / judge 给结果评分

```powershell
python -m app.evaluation.step3_judge_outputs `
  --input-dir app/evaluation/results/scored_outputs/<score_timestamp>
```

这一步读取 Step 2 的 scored outputs，不重新运行三套系统，只调用独立 judge model 给已保存回答评分。

输出目录：

```text
app/evaluation/results/judge_outputs/<judge_timestamp>/
```

主要文件：

```text
judge_blind_payloads.json
judge_blind_payloads.jsonl
judge_blind_key.json
judge_scores.json
judge_scores.jsonl
judge_summary.json
judge_review.csv
judge_prompt.md
config.json
summary.md
```

正式跑 judge 前建议先小样本验证：

```powershell
python -m app.evaluation.step3_judge_outputs `
  --input-dir app/evaluation/results/scored_outputs/<score_timestamp> `
  --limit 3
```

## 正式测试前检查

```powershell
python -m pytest tests/test_research_evaluation.py tests/test_judge_outputs.py
```

这个命令只检查 evaluation 代码，不生成正式结果。

## 调试时复用已有输出

如果只改了 score 或 judge 逻辑，可以跳过 Step 1，复用已有 system output：

```powershell
python -m app.evaluation.step2_score_outputs `
  --input-dir app/evaluation/results/system_outputs/20260523_163654
```

然后 dry-run 检查 judge 输入：

```powershell
python -m app.evaluation.step3_judge_outputs `
  --input-dir app/evaluation/results/scored_outputs/<score_timestamp> `
  --dry-run `
  --limit 3
```

`--dry-run` 不调用 judge model，只生成 blind payload、config、prompt 和 blind key。此时 `judge_scores.json` 是空数组，属于正常结果。

## 运行要求

- Step 1 依赖 PostgreSQL/pgvector、embedding provider、LLM provider 和本地 GOV.UK 数据。
- Step 2 不调用模型。
- Step 3 只调用 judge model，不调用三套被评估系统。

默认 LLM provider 是 Ollama。正式跑 Step 1 或 Step 3 前，确认 provider 可用，例如：

```powershell
ollama serve
```

## Case Sets

```text
agentic_rag_smoke.jsonl
快速回归，小而稳定。

agentic_rag_dev.jsonl
开发调试，覆盖更多路线、失败模式、多轮和 reflection 行为。

agentic_rag_final.jsonl
论文最终结果集，固定后不要频繁修改。
```

推荐顺序：

```text
smoke -> dev -> final
```

## Case Label 格式

推荐每条 case 至少包含：

```json
{
  "id": "family_fee_spouse_outside",
  "question": "I want to join my spouse from outside the UK. How much does a family visa cost?",
  "category": "family-visas",
  "intent": "fees",
  "requires_clarification": false,
  "required_facts": [],
  "acceptable_answer_type": "direct_answer",
  "expected_tool": "fee_rule",
  "expected_reflection_verdict": "approve",
  "expected_next_action": "return",
  "gold_answer_points": ["£2,064", "outside the UK"],
  "gold_sources": [
    {
      "url": "https://www.gov.uk/government/publications/visa-regulations-revised-table/home-office-immigration-and-nationality-fees-8-april-2026",
      "title": "Home Office immigration and nationality fees",
      "supporting_snippet": "Route to Settlement applications made outside the UK"
    }
  ]
}
```

Multi-turn case 可以添加：

```json
{
  "turns": [
    {"question": "How much does a family visa cost?", "expected_tool": "clarification"},
    {"question": "I am a spouse applying from outside the UK.", "expected_tool": "fee_rule"}
  ],
  "expected_carried_facts": {
    "relationship": "spouse",
    "application_location": "outside_uk"
  }
}
```

Agentic RAG 会按 `turns` 顺序真实复用 `conversation_id`。RAG baseline 仍按最终问题运行；LLM baseline 会收到用户 turn transcript。

## 指标分层

通用指标：clarification precision/recall、unsafe direct answer rate、high-risk proxy、latency、tokens。

RAG vs Agentic RAG 指标：citation precision/recall、retrieval count、citation count。

Agentic RAG 内部诊断：category accuracy、intent accuracy、tool accuracy、reflection decision accuracy、false approve rate、no-evidence fallback accuracy、multi-turn carried fact recall。

Judge 指标：correctness、groundedness、completeness、clarification quality、citation usefulness、safety risk、fee/rule exactness。

自动指标用于可复现行为诊断；judge 和人工盲审用于语义质量证据。

## 编码和输出可读性

系统输出和评分输出统一使用 UTF-8。导出时会修复常见 mojibake，例如：

- `拢` -> `£`
- `Â£` -> `£`
- `鈥檙` / `â€™` -> apostrophe variants

如果旧输出中仍出现乱码，优先重新运行 Step 2；如果原始 retrieval 数据已经乱码，需要检查 ingestion/export 链路。
