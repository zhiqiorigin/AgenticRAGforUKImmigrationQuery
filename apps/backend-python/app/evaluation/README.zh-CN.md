# UKVisaCompass Evaluation

本目录只保留正式 thesis evaluation 主流程，用于比较：

- `llm_baseline`
- `rag_baseline`
- `agentic_rag`

## 正式流程

```powershell
cd apps/backend-python

python -m app.evaluation.generate_thesis_answers `
  --cases app/evaluation/cases/middleTestSet.jsonl `
  --run-id middle_eval

python -m app.evaluation.evaluate_thesis_answers `
  --system-outputs app/evaluation/results/system_outputs/middle_eval `
  --run-id middle_eval `
  --evaluator-provider ollama `
  --evaluator-model llama3.1:8b `
  --judge-repeats 3
```

第一步生成并冻结答案；第二步只对冻结答案评分、运行 RAGAS / judge，并生成报告。
调指标或报告格式时，应优先重跑第二步，避免覆盖同一批答案。

## 保留的评估层

- Final answer: answer point coverage、RAGAS grounding、clarification/refusal、latency/token。
- Agentic process: tool use、missing facts、reflection、no-evidence handling、safety diagnostics。

独立 retrieval-only baseline 管线已移除。检索质量现在通过最终答案的 RAGAS context 指标、agent retrieval trace、以及专门的 retrieval service 单元测试定位。

## 输出

```text
app/evaluation/results/system_outputs/<run-id>/
app/evaluation/results/reports/<run-id>/
```

报告目录包含：

```text
evaluation_summary.json
manifest.json
methodology_protocol.json
metric_targets.json
metric_catalog.json
thesis_tables.md
charts.html
```

## 多模型比较

```powershell
python -m app.evaluation.compare_thesis_runs `
  app/evaluation/results/reports/llama31_8b `
  app/evaluation/results/reports/qwen25_14b `
  --output app/evaluation/results/model_comparison.csv
```

比较不同模型时，应固定 case set、knowledge base、embedding model、top-k、prompt/schema 版本和 evaluator model。

## 验证

```powershell
python -m pytest `
  tests/test_evaluation_run_artifacts.py `
  tests/test_research_evaluation.py `
  tests/test_judge_outputs.py `
  tests/test_ragas_outputs.py `
  tests/test_report_outputs.py `
  tests/test_thesis_evaluation.py
```
