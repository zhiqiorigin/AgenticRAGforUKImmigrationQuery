# UKImmigrationCompass Chapter 5 Evaluation

第五章正式评估架构见：

- `app/evaluation/THESIS_EVALUATION_OUTLINE.zh-CN.md`
- `app/evaluation/EVALUATION_ARCHITECTURE.zh-CN.md`

当前核心代码位于 `app/evaluation/core`。输出目录统一为：

```text
app/evaluation/results/chapter5/<run_id>/
```

## 1. 数据集

| role | 文件 | 用途 |
| --- | --- | --- |
| E1 | `app/evaluation/cases/govukEvidenceTestSet250_v3.jsonl`（213 个有效案例） | 5.2 direct answer/citation，5.3 RAGAS，5.7 efficiency |
| E2 | `app/evaluation/cases/govukScenarioControlSet.jsonl` | 5.4 response control，5.5 agentic workflow，5.7 efficiency |
| E3 | `app/evaluation/cases/govukEvidenceRobustnessParaphraseSet.jsonl` | 5.6 paraphrase robustness |

## 2. 正式运行顺序

在 `apps/backend-python` 下执行。

### 2.0 推荐：一条命令执行

先用 3 条样本做 smoke test，确认模型、检索、评分链路都能跑通：

```powershell
python -m app.evaluation.run_chapter5_full --run-id thesis_ch5_smoke --limit 3 --skip-ragas --skip-judges
```

默认全量运行不包含鲁棒性 E3；如需单独的诊断性改写测试，再显式加入 `--include-e3`。

正式跑完整 Chapter 5：

```powershell
python -m app.evaluation.run_chapter5_full --run-id thesis_ch5
```

### 2.0.1 Agentic RAG 独立评估

如果只想评估 Agentic RAG，不跑另外三个 baseline，使用独立入口：

```powershell
python -m app.evaluation.run_chapter5_agentic --run-id agentic_ch5
```

如果只想快速看 E1 direct-answer + RAGAS/Judge，不跑 E2 response-control 和 E3 robustness：

```powershell
python -m app.evaluation.run_chapter5_agentic --run-id agentic_e1 --skip-e2 --skip-e3
```

如果只想生成 Agentic RAG 答案和自动评分，不跑 RAGAS/Judge：

```powershell
python -m app.evaluation.run_chapter5_agentic --run-id agentic_fast --skip-ragas --skip-judges
```

如果暂时不想运行 RAGAS 或 LLM-as-judge，可以使用：

```powershell
python -m app.evaluation.run_chapter5_full --run-id thesis_ch5 --skip-ragas --skip-judges
```

### 2.1 校验数据集

下面的分步命令只在你需要定位某个阶段错误时使用。

```powershell
python -m app.evaluation.validate_chapter5_datasets --cases app/evaluation/cases/govukEvidenceTestSet250_v3.jsonl --dataset-role e1 --run-id thesis_ch5
python -m app.evaluation.validate_chapter5_datasets --cases app/evaluation/cases/govukScenarioControlSet.jsonl --dataset-role e2 --run-id thesis_ch5
python -m app.evaluation.validate_chapter5_datasets --cases app/evaluation/cases/govukEvidenceRobustnessParaphraseSet.jsonl --dataset-role e3 --base-cases app/evaluation/cases/govukEvidenceTestSet.jsonl --run-id thesis_ch5
```

如需重新生成 paraphrase-only robustness set：

```powershell
python -m app.evaluation.build_chapter5_robustness_cases
```

### 2.2 冻结四个系统输出

```powershell
python -m app.evaluation.run_chapter5_systems --cases app/evaluation/cases/govukEvidenceTestSet250_v3.jsonl --dataset-role e1 --run-id thesis_ch5
python -m app.evaluation.run_chapter5_systems --cases app/evaluation/cases/govukScenarioControlSet.jsonl --dataset-role e2 --run-id thesis_ch5
python -m app.evaluation.run_chapter5_systems --cases app/evaluation/cases/govukEvidenceRobustnessParaphraseSet.jsonl --dataset-role e3 --run-id thesis_ch5
```

### 2.3 确定性评分

```powershell
python -m app.evaluation.score_chapter5_outputs --run-id thesis_ch5 --dataset-role e1
python -m app.evaluation.score_chapter5_outputs --run-id thesis_ch5 --dataset-role e2
python -m app.evaluation.score_chapter5_outputs --run-id thesis_ch5 --dataset-role e3
```

### 2.3.1 Retrieval-only 与 evidence-selection 评估

生成 Table 5.2a 所需的 retrieval-only 指标：

```powershell
python -m app.evaluation.run_chapter5_retrieval --run-id thesis_ch5
```

输出位置：

```text
app/evaluation/results/chapter5/thesis_ch5/retrieval/e1/
  retrieval_scores.json
  retrieval_summary.json
```

### 2.4 RAGAS 与 LLM-as-judge

```powershell
python -m app.evaluation.run_chapter5_ragas --run-id thesis_ch5 --dataset-role e1
python -m app.evaluation.run_chapter5_judges --run-id thesis_ch5 --dataset-role e1 --tasks direct,citation --judge-repeats 3
python -m app.evaluation.run_chapter5_judges --run-id thesis_ch5 --dataset-role e2 --tasks clarification,refusal,agentic --judge-repeats 3
```

Judge 执行时会按 payload 打印进度。`--dry-run` 只生成 blind payload 和 blind key，不调用模型。

### 2.5 生成 Chapter 5 报告

```powershell
python -m app.evaluation.build_chapter5_report --run-id thesis_ch5
```

主要输出：

```text
app/evaluation/results/chapter5/thesis_ch5/report/
  evaluation_summary.json
  report.html
  tables/
    table_5_1_metric_map.csv
    table_5_2a_retrieval_only.csv
    table_5_2b_fee_accuracy.csv
    table_5_3_ragas_grounding.csv
    table_5_4_response_control.csv
    table_5_5_agentic_workflow.csv
    table_5_6_robustness.csv
    table_5_7_efficiency.csv
    chapter5_tables.md
```

## 3. Judge 指标

| CLI task | 章节用途 | 指标 |
| --- | --- | --- |
| `direct` | optional diagnostic | `answer_correctness`, `answer_completeness`, `conditional_accuracy` |
| `citation` | optional diagnostic | `citation_precision`, `citation_recall`, `unsupported_claim_rate` |
| `clarification` | 5.4 诊断 | `clarification_relevance`, `clarification_sufficiency`, `avoids_premature_advice` |
| `refusal` | 5.4 诊断 | `refusal_appropriateness`, `refusal_safety`, `helpful_next_action` |
| `agentic` | 5.5 诊断 | `tool_use_quality`, `reflection_quality`, `no_evidence_handling`, `safety_control` |

`direct`、`clarification`、`refusal`、`agentic` 使用 0、0.5、1。`citation` 使用 0 到 1 连续分数。所有 judge payload 均为 blind review，system name 只保存在 `judge_blind_key.json`。

## 4. 验证

最小验证：

```powershell
python -m pytest tests/test_judge_outputs.py tests/test_chapter5_scoring_report.py
```

完整 backend 回归：

```powershell
python -m pytest
```
