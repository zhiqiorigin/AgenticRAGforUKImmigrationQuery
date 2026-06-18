# UKVisaCompass 评估流程

本目录用于比较三类系统：

- `llm_baseline`：只用通用 LLM。
- `rag_baseline`：使用 GOV.UK RAG 和 citations。
- `agentic_rag`：使用 routing、clarification、fee rule、RAG tool、citation verification 和 reflection。

先进入后端目录：

```powershell
cd apps/backend-python
```

## 快速评估 15 题

以下命令使用 `short_15` 作为输出名，不会覆盖其他结果。

```powershell
python -m app.evaluation.step1_generate_system_outputs --cases app/evaluation/cases/agentic_rag_final_short_15.jsonl --output-name short_15
```

```powershell
python -m app.evaluation.step2_score_outputs --input-dir app/evaluation/results/system_outputs/short_15 --output-name short_15
```

```powershell
python -m app.evaluation.step3_run_ragas_scores --input-dir app/evaluation/results/scored_outputs/short_15 --output-name short_15
```

```powershell
python -m app.evaluation.step4_judge_agentic_rag --input-dir app/evaluation/results/scored_outputs/short_15 --output-name short_15
```

```powershell
python -m app.evaluation.step5_build_evaluation_report --scored-dir app/evaluation/results/scored_outputs/short_15 --ragas-dir app/evaluation/results/ragas_outputs/short_15 --judge-dir app/evaluation/results/judge_outputs/short_15 --output-name short_15
```
 
## 完整评估 104 题

完整集耗时更长，只需要把 Step 1 的 case 和输出名改掉，后续 Step 2-5 同样使用 `expanded_104`。

```powershell
python -m app.evaluation.step1_generate_system_outputs --cases app/evaluation/cases/agentic_rag_final_expanded.jsonl --output-name expanded_104
```
```
python -m app.evaluation.step2_score_outputs --input-dir app/evaluation/results/system_outputs/expanded_104 --output-name expanded_104
```
```
python -m app.evaluation.step3_run_ragas_scores --input-dir app/evaluation/results/scored_outputs/expanded_104 --output-name expanded_104
```

```
python -m app.evaluation.step4_judge_agentic_rag --input-dir app/evaluation/results/scored_outputs/expanded_104 --output-name expanded_104
```

```
python -m app.evaluation.step5_build_evaluation_report --scored-dir app/evaluation/results/scored_outputs/expanded_104 --ragas-dir app/evaluation/results/ragas_outputs/expanded_104 --judge-dir app/evaluation/results/judge_outputs/expanded_104 --output-name expanded_104
```
## Step 含义

- Step 1：运行 `llm_baseline`、`rag_baseline`、`agentic_rag`，保存原始回答。
- Step 2：计算自动指标，并导出 RAGAS 输入。
- Step 3：用 RAGAS 评估 `rag_baseline` 和 `agentic_rag`。
- Step 4：生成 Agentic RAG 专项 diagnostics。
- Step 5：汇总 Step 2/3/4，生成最终报告。

## 输出位置

```text
app/evaluation/results/system_outputs/<output-name>/
app/evaluation/results/scored_outputs/<output-name>/
app/evaluation/results/ragas_outputs/<output-name>/
app/evaluation/results/judge_outputs/<output-name>/
app/evaluation/results/reports/<output-name>/
```

最终优先查看：

```text
app/evaluation/results/reports/<output-name>/evaluation_report.md
app/evaluation/results/reports/<output-name>/charts.html
```

## Case Sets

```text
agentic_rag_smoke.jsonl                 最小冒烟测试
agentic_rag_dev.jsonl                   开发调试集
agentic_rag_final.jsonl                 小型最终集
agentic_rag_final_short_15.jsonl        15 题快速终极集，覆盖 12 个 topic 和关键 gate
agentic_rag_final_expanded.jsonl        104 题完整终极集，每个 topic 至少 5 条
```

## 运行要求

- Step 1 需要数据库、向量库、embedding provider、LLM provider。
- Step 2 不调用模型。
- Step 3 需要 RAGAS 运行环境。
- Step 4 不重新运行三套系统，只读取 Step 2 输出。
- 默认 LLM provider 是 Ollama，运行前确认本地服务可用。

```powershell
ollama serve
```

## 验证评估代码

```powershell
python -m pytest tests/test_research_evaluation.py tests/test_judge_outputs.py tests/test_ragas_outputs.py tests/test_report_outputs.py
```
