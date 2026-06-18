# Evaluation 后续执行指南

当前 evaluation 主流程是 Step 1、Step 2、Step 3、Step 4、Step 5：

```text
Step 1: step1_generate_system_outputs
  运行 llm_baseline / rag_baseline / agentic_rag，并保存 raw outputs。

Step 2: step2_score_outputs
  读取 raw outputs，计算确定性自动指标，生成 summary、human review 和 RAGAS 数据文件。

Step 3: step3_run_ragas_scores
  RAG 核心质量评估。读取 ragas_dataset.jsonl，用 RAGAS 评估 rag_baseline 和 agentic_rag。

Step 4: step4_judge_agentic_rag
  LLM-as-judge。默认执行 Agentic RAG 专项 blind decision-quality scoring；也可用 universal_answer 任务对三套系统做答案质量评分。

Step 5: step5_build_evaluation_report
  只读汇总。整理 Step 2、可选 Step 3 和 Step 4 的答案、分数与分层诊断。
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

### Step 3: 运行 RAGAS 评估

```powershell
python -m app.evaluation.step3_run_ragas_scores `
  --input-dir app/evaluation/results/scored_outputs/current
```

输出：

```text
app/evaluation/results/ragas_outputs/current/
```

Step 3 默认只评估 `rag_baseline` 和 `agentic_rag`，不评估基础 LLM。默认 RAGAS 指标：

```text
context_precision
context_recall
faithfulness
answer_relevancy
noise_sensitivity
```

现在各步骤支持 `--output-name`，也兼容 `--run-id`。不显式指定时，Step 1 会用
cases 文件名作为输出目录，Step 2/3/4/5 会沿用输入目录名，避免短集和长集互相覆盖。
例如短集可统一使用 `--output-name short_15`，长集可使用 `--output-name expanded_104`。

### Step 4: 运行 Agentic RAG 专项 LLM-as-judge

Step 4 必须在 Step 2 之后运行，因为它读取 `scored_outputs.json`。默认模式是
`--judge-mode llm`，会调用当前 `.env` 配置的 LLM provider / model，对
`agentic_rag` 的保存答案和 agent trace 做 blind judge。它不重复 Step 3 RAGAS
的 answer relevancy、faithfulness、context precision 或 context recall，而是评估
routing、tool use、clarification、evidence sufficiency、reflection、no-evidence
handling、next action 和 safety control：

```powershell
python -m app.evaluation.step4_judge_agentic_rag `
  --input-dir app/evaluation/results/scored_outputs/current
```

输出：

```text
app/evaluation/results/judge_outputs/current/
```

默认只评估 `agentic_rag`。如果确实要调试其他系统，可以显式传入，但论文主流程不建议把 Step 4 当作 LLM/RAG 通用答案质量评估：

```powershell
python -m app.evaluation.step4_judge_agentic_rag `
  --input-dir app/evaluation/results/scored_outputs/current `
  --systems rag_baseline agentic_rag
```

如果要补充论文中的三系统答案质量比较，使用独立的 universal answer judge。它评估
answer correctness、answer completeness、user intent satisfaction、policy safety 和
citation support，不评估 Agentic RAG 的 routing / tool / reflection：

```powershell
python -m app.evaluation.step4_judge_agentic_rag `
  --input-dir app/evaluation/results/scored_outputs/current `
  --judge-task universal_answer `
  --systems llm_baseline rag_baseline agentic_rag `
  --output-name universal_answer_current
```

如果要检查 LLM-as-judge 稳定性，可以重复 judge 同一批 blind payload。`judge_summary.json`
会输出 repeatability，包括每个指标的 exact agreement 和 mean range：

```powershell
python -m app.evaluation.step4_judge_agentic_rag `
  --input-dir app/evaluation/results/scored_outputs/current `
  --judge-task universal_answer `
  --judge-repeats 3 `
  --output-name universal_answer_repeat_current
```

如果需要同时保存 LLM judge 分数和 Agentic RAG trace diagnostics：

```powershell
python -m app.evaluation.step4_judge_agentic_rag `
  --input-dir app/evaluation/results/scored_outputs/current `
  --judge-mode both
```

只有在调试时才使用本地确定性诊断模式。这个模式不调用 LLM，不能当作
LLM-as-judge 结果：

```powershell
python -m app.evaluation.step4_judge_agentic_rag `
  --input-dir app/evaluation/results/scored_outputs/current `
  --judge-mode deterministic
```

只检查输入、不调用 LLM、不生成 judge scores：

```powershell
python -m app.evaluation.step4_judge_agentic_rag `
  --input-dir app/evaluation/results/scored_outputs/current `
  --dry-run `
  --limit 3
```

## 正式测试前检查

```powershell
python -m pytest tests/test_research_evaluation.py tests/test_judge_outputs.py
```

## 调试时复用旧输出

只改 score、RAGAS export 或 judge 逻辑时，可以跳过 Step 1：

```powershell
python -m app.evaluation.step2_score_outputs `
  --input-dir app/evaluation/results/system_outputs/current

python -m app.evaluation.step3_run_ragas_scores `
  --input-dir app/evaluation/results/scored_outputs/current `
  --dry-run `
  --limit 3
```

Step 3 的 `--dry-run` 不调用 RAGAS / LLM，只检查输入文件。

### Step 5: 整理答案与总览报告

```powershell
python -m app.evaluation.step5_build_evaluation_report `
  --scored-dir app/evaluation/results/scored_outputs/current `
  --judge-dir app/evaluation/results/judge_outputs/current `
  --ragas-dir app/evaluation/results/ragas_outputs/current
```

如果 Agentic process judge 和 universal answer judge 分别输出到不同目录，可以把多个
`judge_outputs/<run_id>` 目录一起传给 Step 5：

```powershell
python -m app.evaluation.step5_build_evaluation_report `
  --scored-dir app/evaluation/results/scored_outputs/current `
  --judge-dir app/evaluation/results/judge_outputs/current app/evaluation/results/judge_outputs/universal_answer_current `
  --ragas-dir app/evaluation/results/ragas_outputs/current
```

输出：

```text
app/evaluation/results/reports/current/
```

优先看：

```text
evaluation_report.md
answer_comparison.csv
charts.html
```

`answer_comparison.csv` 是按 case/system 整理的答案对比表。它会把 Step 2 trace 指标、Step 3 RAGAS 指标和 Step 4 judge 指标合并到同一行。
`evaluation_report.md` 现在包含 paired comparisons、bootstrap 95% CI、sign test p-value，以及按 category / intent / clarification / difficulty 的分层汇总。
`charts.html` 是静态图表总览，可直接打开查看通用系统比较、universal answer judge、citation comparison、RAGAS/RAG grounding、Agentic RAG 专项诊断。

## 什么时候重跑哪一步

只改 score 逻辑、人审 CSV、RAGAS export 或 summary：

```text
重跑 Step 2。
```

只改 RAGAS adapter / RAGAS 汇总：

```text
重跑 Step 3。
```

只改 judge prompt / judge rubric / judge 汇总：

```text
重跑 Step 4。
```

改了 case labels，但 question / turns 没变：

```text
通常重跑 Step 2 + Step 4。需要场景化复核时再跑 Step 3。
```

改了 question、turns、agent、RAG、LLM、retrieval、fee rules、ingestion 或 prompt：

```text
重跑 Step 1 + Step 2 + Step 4。需要场景化复核时再跑 Step 3。
```

## Case Sets

```text
agentic_rag_smoke.jsonl
快速回归，小而稳定。

agentic_rag_dev.jsonl
开发调试，覆盖更多路线、失败模式、多轮和 reflection 行为。

agentic_rag_final.jsonl
小型论文最终结果集，适合快速复现实验。

agentic_rag_final_expanded.jsonl
扩展论文评估集，包含 100 条样本，覆盖 GOV.UK visas and immigration 的 12 个顶层类别，以及 fee rule、retrieval、clarification、no-evidence refusal、safety、multi-turn memory 和不同难度标签。论文主实验建议使用这一版，固定后不要频繁修改。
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
human_review.csv
human_review.jsonl
ragas_dataset.jsonl
ragas_dataset.csv
blind_key.json
rubric.md
scored_outputs.json
scored_outputs.jsonl
```

Step 3 生成：

```text
config.json
ragas_input_dataset.json
ragas_scores.json
ragas_scores.jsonl
ragas_summary.json
ragas_review.csv
summary.md
```

Step 4 生成：

```text
judge_blind_payloads.json
judge_blind_key.json
judge_scores.json
judge_summary.json
judge_review.csv
judge_prompt.md
config.json
summary.md
```

优先看 summary，再按需读 JSON/CSV：

- Step 2 自动指标：`app/evaluation/results/scored_outputs/current/summary.md`
- Step 3 RAGAS 主评分：`app/evaluation/results/ragas_outputs/current/summary.md`
- Step 4 LLM-as-judge：`app/evaluation/results/judge_outputs/current/summary.md`

## RAGAS-style 评估接入

Step 2 现在包含两层输出：

- trace-based 分层指标：context precision、context recall、context hit rate、context MRR、answer point recall、错误归因；
- RAGAS-compatible export：`ragas_dataset.jsonl` 和 `ragas_dataset.csv`，字段包括 `user_input`、`response`、`retrieved_contexts`、`reference`、`reference_contexts` 和 metadata。

当前仓库已提供 Step 3 RAGAS adapter，并把 `ragas` / `datasets` 记录为 Python backend 依赖。Step 3 读取 `ragas_dataset.jsonl`，默认选择 context precision、context recall、faithfulness、answer relevancy、noise sensitivity。基础 LLM 与 RAG 的通用比较应以 Step 2 为主；RAG 核心 grounding 比较以 Step 3 RAGAS 为主；Agentic RAG 独有机制以 Step 4 LLM-as-judge 为补充，必要时用 `--judge-mode both` 或 `--judge-mode deterministic` 附加本地 trace diagnostics。
