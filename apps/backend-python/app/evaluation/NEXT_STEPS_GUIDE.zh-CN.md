# Evaluation 后续执行指南

当前 evaluation 正式流程只有三步：

```text
Step 1: step1_generate_system_outputs
  运行 llm_baseline / rag_baseline / agentic_rag，并保存 raw outputs。

Step 2: step2_score_outputs
  读取 raw outputs，计算确定性自动指标，生成 charts 和 human review 文件。

Step 3: step3_judge_outputs
  读取 scored outputs，用独立 evaluation agent / judge 做 blind rubric scoring。
```

## 正式测试流程

```powershell
cd apps/backend-python
```

### Step 1: 运行三套系统

```powershell
python -m app.evaluation.step1_generate_system_outputs `
  --cases app/evaluation/cases/agentic_rag_smoke.jsonl `
  --top-k 5
```

输出：

```text
app/evaluation/results/system_outputs/current/
```

### Step 2: 生成自动分数

```powershell
python -m app.evaluation.step2_score_outputs `
  --input-dir app/evaluation/results/system_outputs/current
```

输出：

```text
app/evaluation/results/scored_outputs/current/
```

### Step 3: 运行 judge agent

```powershell
python -m app.evaluation.step3_judge_outputs `
  --input-dir app/evaluation/results/scored_outputs/current
```

输出：

```text
app/evaluation/results/judge_outputs/current/
```

建议正式全量 judge 前先小样本跑：

```powershell
python -m app.evaluation.step3_judge_outputs `
  --input-dir app/evaluation/results/scored_outputs/current `
  --limit 3
```

默认 `--run-id` 是 `current`，三步都会覆盖同一个固定输出目录。需要保留历史结果时，再显式加 `--run-id timestamp`。

## 正式测试前检查

```powershell
python -m pytest tests/test_research_evaluation.py tests/test_judge_outputs.py
```

## 调试时复用旧输出

只改 score 或 judge 逻辑时，可以跳过 Step 1：

```powershell
python -m app.evaluation.step2_score_outputs `
  --input-dir app/evaluation/results/system_outputs/current

python -m app.evaluation.step3_judge_outputs `
  --input-dir app/evaluation/results/scored_outputs/current `
  --dry-run `
  --limit 3
```

`--dry-run` 不调用 judge model，`judge_scores.json` 为空数组是正常结果。

## 什么时候重跑哪一步

只改 score 逻辑、图表、人审 CSV 或 summary：

```text
重跑 Step 2。
```

只改 judge prompt / judge rubric / judge 汇总：

```text
重跑 Step 3。
```

改了 case labels，但 question / turns 没变：

```text
通常重跑 Step 2 + Step 3。
```

改了 question、turns、agent、RAG、LLM、retrieval、fee rules、ingestion 或 prompt：

```text
重跑 Step 1 + Step 2 + Step 3。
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

## 多轮 case 规则

- Agentic RAG 会按 `turns` 顺序真实运行，并复用 `conversation_id`。
- 最终自动评分使用最后一轮 response 的 `agent_state`。
- RAG baseline 没有 conversation memory，所以仍以 case 的最终 question 运行。
- LLM baseline 会收到用户 turns transcript，用于提供一个公平但无 retrieval/tool 的对话上下文。

## 输出文件

Step 1 生成：

```text
config.json
dataset.json
raw_outputs.json
raw_outputs.jsonl
```

Step 2 生成：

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

Step 3 生成：

```text
judge_blind_payloads.json
judge_blind_key.json
judge_scores.json
judge_summary.json
judge_charts.html
judge_charts_data.json
judge_review.csv
judge_prompt.md
config.json
summary.md
```

优先看 HTML，不要先读 JSON：

- Step 2 自动指标：`app/evaluation/results/scored_outputs/current/charts.html`
- Step 3 judge 评分：`app/evaluation/results/judge_outputs/current/judge_charts.html`
