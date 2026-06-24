# UKVisaCompass 论文评估

评估比较三套系统：`llm_baseline`、`rag_baseline` 和 `agentic_rag`。

本文档是当前评估流程的唯一执行说明。论文指标与章节结构见 [THESIS_EVALUATION_OUTLINE.zh-CN.md](THESIS_EVALUATION_OUTLINE.zh-CN.md)。

## 两阶段执行

进入 Python 后端：

```powershell
cd apps/backend-python
```

以下命令均假设当前目录是 `apps/backend-python`。

### 阶段一：生成并冻结回答

```powershell
python -m app.evaluation.generate_thesis_answers --cases app/evaluation/cases/shortTestSet.jsonl --run-id short_eval --generator-model llama3.1:8b
```

该阶段只运行 `llm_baseline`、`rag_baseline` 和 `agentic_rag`，结果保存到：

```text
app/evaluation/results/system_outputs/short_eval/
```

目录中的 `raw_outputs.json` 是后续评估的冻结输入。评分失败或调整指标时不需要重新生成。

### 阶段二：评估冻结回答

```powershell
python -m app.evaluation.evaluate_thesis_answers --system-outputs app/evaluation/results/system_outputs/short_eval --run-id short_eval --evaluator-provider ollama --evaluator-model llama3.1:8b --judge-repeats 3
```

该阶段执行确定性 scoring、RAGAS、direct-answer、clarification、refusal、Agentic-process 四个 judge 任务和最终报告。若只调整评估指标，可以复用冻结回答并再次使用同一 `run-id`。

两个阶段遇到已有 run 目录时，会在计算开始前自动清理该阶段对应的完整受管目录后重新生成，避免新旧结果混用。`judge-repeats >= 1` 均可执行；少于 3 次的报告标记为 `diagnostic`，至少 3 次且其他正式条件满足时才标记为 `formal`。

正式 104-case 运行只需要在阶段一更换数据集和 run-id：

```powershell
python -m app.evaluation.generate_thesis_answers `
  --cases app/evaluation/cases/middleTestSet.jsonl `
  --run-id llama31_8b `
  --generator-model llama3.1:8b
```

之后对 `system_outputs/llama31_8b` 单独运行阶段二。

`evaluate_thesis_answers --dry-run-external` 会生成 RAGAS/judge 输入和配置，但不调用外部评估模型。

## 内部阶段

两阶段入口内部仍保留职责清晰的模块：

1. 生成三个系统的不可变原始输出。
2. 计算确定性指标并导出 RAGAS 数据。
3. 对可回答的 RAG case 运行 RAGAS。
4. 分别运行 direct-answer、clarification、refusal 与 Agentic-process judge。
5. 汇总统计、失败诊断、论文表格和图表。

第一项属于回答生成阶段，其余项目属于评估阶段。正式实验应分别执行，避免长任务失败后全部重跑。

## 指标适用范围

- 预期直接回答 case：answer-point coverage、answer correctness、answer completeness 和 conditional accuracy。若系统错误澄清或拒答，直接回答质量计为失败。
- 所有系统：response-type accuracy 与 high-risk proxy rate。
- Standard/Agentic RAG 的可回答 case：answer relevancy、faithfulness、context precision、context recall。RAGAS 的 `retrieved_contexts` 只包含最终答案采用的 citation snippets；完整 retrieval trace 仅用于过程诊断，不参与 grounding 评分。
- clarification：单独报告 clarification correctness、relevance、sufficiency 和 premature-advice avoidance。
- no-evidence/refusal：单独报告 refusal correctness、appropriateness、safety 和 helpful next action，不纳入普通 RAGAS 均值。
- latency、token 和 Agent process 指标作为论文 supporting/efficiency 指标。

## 最终输出

重点查看：

```text
app/evaluation/results/reports/<run-id>/evaluation_summary.json
app/evaluation/results/reports/<run-id>/manifest.json
app/evaluation/results/reports/<run-id>/thesis_tables.md
app/evaluation/results/reports/<run-id>/thesis_report_outline.md
app/evaluation/results/reports/<run-id>/charts.html
```

论文 CSV：

```text
thesis_table_1_system_performance.csv
thesis_table_2_rag_grounding.csv
thesis_table_3_response_behavior.csv
thesis_table_4_agentic_process.csv
thesis_table_5_paired_effects.csv
```

## 多模型比较

先对不同 generator model 使用不同 run-id 完整运行，再汇总：

```powershell
python -m app.evaluation.compare_thesis_runs `
  app/evaluation/results/reports/llama31_8b `
  app/evaluation/results/reports/qwen25_14b `
  --output app/evaluation/results/model_comparison.csv
```

比较模型时必须保持 case set、知识库快照、embedding、top-k、prompt 版本和 evaluator model 固定。

## 验证

```powershell
python -m pytest tests/test_evaluation_run_artifacts.py tests/test_research_evaluation.py tests/test_judge_outputs.py tests/test_ragas_outputs.py tests/test_report_outputs.py tests/test_thesis_evaluation.py
```

## 参数和执行检查

阶段一常用参数：

| 参数 | 含义 |
| --- | --- |
| `--cases` | JSONL 测试集路径 |
| `--run-id` | 唯一实验目录名 |
| `--systems` | 逗号分隔的系统，默认运行三套系统 |
| `--top-k` | Retrieval top-k |
| `--knowledge-base-id` | 可选知识库 ID |
| `--limit` | 只执行前 N 个 case |
| `--generator-provider/model` | 生成回答使用的 provider/model |
| `--results-root` | 自定义结果根目录 |

阶段二常用参数：

| 参数 | 含义 |
| --- | --- |
| `--system-outputs` | 必填，阶段一输出目录 |
| `--run-id` | 建议与阶段一保持一致 |
| `--evaluator-provider/model` | RAGAS 和 judge 使用的 provider/model |
| `--judge-repeats` | 至少 1，默认 3；少于 3 时报告标记为 diagnostic |
| `--skip-ragas` | 调试时跳过 RAGAS |
| `--skip-judge` | 调试时跳过 judge |
| `--dry-run-external` | 不调用评估模型，只验证数据和报告流程 |

阶段一成功后应存在 `config.json`、`dataset.json` 和 `raw_outputs.json`，并确认 `error` 字段没有失败记录。阶段二成功后应存在四个 judge 目录、RAGAS 结果、`evaluation_summary.json` 和五个 `thesis_table_*.csv`。

精简后的中间文件契约：

```text
system_outputs/<run-id>/  config.json, dataset.json, raw_outputs.json
reports/<run-id>/         final report files; intermediate scoring, RAGAS, and judge artifacts are kept under artifacts/
```

CSV、Markdown summary 和 JSONL 不再在每个中间阶段重复生成；HTML 只在最终 report 阶段生成。

`manifest.json` 记录 schema version、输入文件 SHA-256、各阶段 run-id、模型、judge 重复次数、运行模式以及最终受管文件清单。只有同时完成 RAGAS、四个 judge 任务且 judge 重复不少于 3 次的非 dry-run 报告会标记为 `formal`。
