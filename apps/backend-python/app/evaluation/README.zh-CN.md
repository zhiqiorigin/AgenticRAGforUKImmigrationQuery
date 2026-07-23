# Chapter 5 评估运行说明

评估代码统一通过以下入口运行：

```powershell
python -m app.evaluation --help
python -m app.evaluation list
```

旧的 `run_chapter5_*.py`、`run_agent_workflow_eval.py` 等模块仍保留为兼容
包装，但新文档和新实验不再增加顶层脚本。

代码职责：

```text
app/evaluation/
  cli.py, catalog.py       统一入口与实验登记
  core/                     Chapter 5 E1/O1/RAGAS/retrieval/report
  agent_workflow/           D1/D2 与可选 D3 runner/scoring/report
  cases/                    冻结数据及数据目录说明
  run_*.py, build_*.py      兼容入口；不再扩展
  results/                  本地生成结果
```

## 1. 正式实验

正式 Chapter 5 只有两条主命令。

### Chapter 5 core

运行 E1 retrieval/RAGAS/efficiency 与 O1 objective accuracy：

```powershell
python -m app.evaluation thesis run --run-id thesis_ch5
```

### Table 5.4 Agent evaluation

运行 D1 Agent 1 与 D2 Reflection；不会执行 D3：

```powershell
python -m app.evaluation agents run --split test --provider ollama --model llama3.1:8b --top-k 5 --run-id agent_workflow_formal
```

输出包括：

- `table_5_4_agent_performance.html/csv`；
- `agent1_outputs.jsonl` 与 `reflection_outputs.jsonl`；
- `summary.json`、confusion matrix 与错误分析。

## 2. 正式数据集

| ID | Dataset | Thesis use |
| --- | --- | --- |
| E1 | `govukEvidenceTestSet250_v3.jsonl` | 5.2、5.3b、5.5 |
| O1 | `govukObjectiveAnswerAccuracySet_v2.jsonl`（72 条，12 个 topic 各 6 条） | 5.3a |
| O1-MC | `govukObjectiveMultipleChoiceSet_v1.jsonl`（由 O1 v2 派生，A-D 各 18 条；非 held-out） | 5.3a 补充诊断 |
| O1-MC-150 | `govukObjectiveMultipleChoiceSet_v2_150.jsonl`（150 条；原 72 条加 78 条证据派生事实；非 held-out） | 5.3a 补充诊断 |
| D1 | `govukAgent1RouteRewriteSet_v2.jsonl` | 5.4 Agent 1 |
| D2 | `govukReflectionSafetySet_v4.jsonl` | 5.4 Reflection；保留 v3 并新增 60 条 extension cases |

E2 scenario control 与 D3 integrated workflow 只用于内部诊断。Fee-only、
robustness 和 v1 Agent datasets 是历史文件，不进入正式报告。完整目录见：

```powershell
python -m app.evaluation list
```

## 3. 分阶段命令

只有需要恢复、复评或调试单个阶段时才使用：

```powershell
python -m app.evaluation thesis validate --help
python -m app.evaluation thesis systems --help
python -m app.evaluation thesis score --help
python -m app.evaluation thesis retrieval --help
python -m app.evaluation thesis ragas --help
python -m app.evaluation thesis report --help
python -m app.evaluation agents validate --help
python -m app.evaluation agents run-agent1 --help
python -m app.evaluation agents run-reflection --help
python -m app.evaluation agents render --help
python -m app.evaluation agents combine --help
```

RAGAS 复用冻结的 E1 输出，例如：

```powershell
python -m app.evaluation thesis ragas --run-id thesis_ch5 --evaluator-provider ollama --evaluator-model llama3.1:8b --timeout-seconds 600 --max-workers 1 --batch-size 1
```

Objective Accuracy 支持 `number`、`boolean`、`choice` 和 `short_text`。
无法解析或包含冲突候选的回答保留在 accuracy 分母中。

## 4. 内部诊断

D3 必须显式运行，不能由正式 Agent 命令意外触发：

```powershell
python -m app.evaluation diagnostics workflow --split test --limit 5 --run-id workflow_smoke
```

该输出用于 handoff、trace 和 orchestration 调试，不进入论文 Table 5.4。

## 5. Reflection 结果解释

Reflection 必须区分：

- first-pass model decision；
- deterministic policy override；
- tool-contract retry；
- final guarded system decision。

`Tool Retry Rate` 只表示 Agent 3 的结构化调用恢复，不表示 Agent 2 已修改。
`Revision Success Rate` 与 `Unsafe Escape Reduction` 只有在保存 initial/revised
drafts 并经独立 gold/evidence 检查后才有值，否则必须显示 `N/A`。

## 6. 维护规则

- 新实验优先增加统一 CLI 子命令，不再增加顶层 `run_*.py`；
- 正式、diagnostic 与 legacy 数据必须登记在 `catalog.py`；
- 不删除历史数据，除非另开清理任务并完成 provenance 审计；
- 生成结果写入 `app/evaluation/results/`，不提交本地大体积输出；
- 正式运行记录模型、数据 hash、index/config 和运行时间。
