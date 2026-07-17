# Chapter 5 Evaluation Architecture

本文档定义第五章评估代码的实际架构、数据输入、系统输出契约、评分方式、校验方式和最终表格生成流程。当前实现以 `app/evaluation/core` 为核心，旧的 evaluation pipeline 不再作为第五章正式评估入口。

第五章评估按论文结构输出七张表：

| 表 | 章节 | 内容 | 主要数据 |
| --- | --- | --- | --- |
| Table 5.1 | 5.1 | RQ 与指标映射 | 静态协议 |
| Table 5.2 | 5.2 | Direct answer and citation quality | E1 |
| Table 5.3 | 5.3 | RAGAS grounding | E1 |
| Table 5.4 | 5.4 | Response control and safety | E2 |
| Table 5.5 | 5.5 | Agentic workflow diagnosis | E2，必要时回退 E1 |
| Table 5.6 | 5.6 | Robustness under paraphrase | E1 + E3 |
| Table 5.7 | 5.7 | Efficiency and cost proxies | E1 + E2 |

## 1. 正式评估流程

正式流程由数据集校验、系统输出冻结、自动评分、外部评分、汇总报告五个阶段组成。

```text
case JSONL
  -> validate dataset
  -> run four systems and freeze outputs
  -> deterministic scoring
  -> RAGAS scoring and LLM-as-judge scoring
  -> Chapter 5 summary, CSV tables, Markdown tables, HTML report
```

| 阶段 | 命令入口 | 核心组件 | 输出 |
| --- | --- | --- | --- |
| Dataset validation | `python -m app.evaluation.validate_chapter5_datasets` | `core/datasets.py` | `results/chapter5/<run_id>/dataset_validation/<role>` |
| System run | `python -m app.evaluation.run_chapter5_systems` | `core/systems.py`, `core/outputs.py` | `system_outputs/<role>/frozen_outputs.json` |
| Deterministic scoring | `python -m app.evaluation.score_chapter5_outputs` | `core/scoring.py` | `scored_outputs/<role>/scored_outputs.json` |
| RAGAS scoring | `python -m app.evaluation.run_chapter5_ragas` | `core/ragas.py` | `ragas/e1/ragas_scores.json` |
| Judge scoring | `python -m app.evaluation.run_chapter5_judges` | `core/judges.py` | `judges/<role>_<task>/judge_scores.json` |
| Report build | `python -m app.evaluation.build_chapter5_report` | `core/aggregation.py`, `core/tables.py`, `core/html_report.py` | `report/evaluation_summary.json`, `report/tables/*.csv`, `report/report.html` |
| Full orchestration | `python -m app.evaluation.run_chapter5_full` | `core/commands.py` | all of the above |
| Agentic-only orchestration | `python -m app.evaluation.run_chapter5_agentic` | `core/commands.py` | same artifacts, but only for `agentic_rag` |

正式报告只读取冻结输出和评分产物，不在 report build 阶段重新调用四个系统。

## 2. 数据集输入

第五章使用三类数据集。

| 数据集 | 默认文件 | 覆盖章节 | 必须用途 |
| --- | --- | --- | --- |
| E1 GOV.UK evidence QA | `cases/govukEvidenceTestSet250_v3.jsonl`（213 个有效案例） | 5.2, 5.3, 5.7 | 直接回答、citation support、RAGAS、效率 |
| E2 scenario control | `cases/govukScenarioControlSet.jsonl` | 5.4, 5.5, 5.7 | 澄清、拒答、无证据、安全控制、agentic workflow |
| E3 paraphrase robustness | `cases/govukEvidenceRobustnessParaphraseSet.jsonl` | 5.6 | 同义改写鲁棒性 |

统一 case schema 由 `core/schemas.py` 的 `EvaluationCase` 读取。正式 case 至少保留以下字段：

```json
{
  "id": "case_id",
  "question": "user question",
  "category": "visa category",
  "intent": "task intent",
  "difficulty": "easy|medium|hard",
  "tags": [],
  "acceptable_answer_type": "direct_answer|clarification|refusal|no_evidence",
  "requires_clarification": false,
  "required_facts": [],
  "gold_answer_points": [],
  "gold_sources": [
    {
      "url": "https://www.gov.uk/...",
      "title": "GOV.UK title",
      "supporting_snippet": "source excerpt used to construct the question"
    }
  ],
  "expected_tool": "vector_retrieval",
  "expected_evidence_status": "sufficient",
  "expected_reflection_verdict": "approve",
  "expected_next_action": "return",
  "base_case_id": null,
  "perturbation_type": null
}
```

### 2.1 数据集校验

`core/datasets.py` 对正式数据集执行 schema 与来源校验。校验结果写入 `validation_summary.json`、`validation_issues.json` 和控制台摘要。

| 校验项 | 适用数据集 | 校验方式 | 失败影响 |
| --- | --- | --- | --- |
| `id` 唯一且非空 | E1/E2/E3 | 逐行解析 JSONL 后检查重复 ID | error |
| `question` 非空 | E1/E2/E3 | 字符串长度检查 | error |
| `acceptable_answer_type` 合法 | E1/E2/E3 | 枚举检查 | error |
| direct-answer case 有 `gold_answer_points` | E1/E3 | 列表非空检查 | error |
| `gold_sources.url` 来自 `https://www.gov.uk/` | E1/E3 | URL 前缀检查 | error 或 warning，取决于 dataset role |
| `gold_sources.supporting_snippet` 非空 | E1/E3 | snippet 字符串检查 | warning |
| robustness case 有 `base_case_id` | E3 | 字段非空检查 | error |
| robustness case 可匹配 base E1 case | E3 | 以 `base_case_id` 查找 E1 case ID | error |
| E3 `perturbation_type` 为 `paraphrase` | E3 | 字段值检查 | error |
| clarification case 有 `required_facts` | E2 | 列表非空检查 | warning |

E1 的 `gold_source` 必须是 GOV.UK 来源，且问题应基于 `supporting_snippet` 所表达的政策内容构造。当前代码无法自动证明“问题由 snippet 生成”，因此校验以可审计证据为准：每条 case 必须保留 GOV.UK URL、title 和 supporting snippet，人工审查时可从 `validation_issues.json` 追踪缺失项。

## 3. 四个系统输出契约

第五章比较四个系统：

| system | 论文名称 | 说明 |
| --- | --- | --- |
| `llm_baseline` | LLM-only baseline | 不使用外部 GOV.UK 检索 |
| `rag_baseline` | Dense Vector RAG | dense vector retrieval + generation |
| `hybrid_rerank_rag` | Hybrid RAG + Rerank | hybrid retrieval 与 reranking 合并为强 non-agentic RAG baseline |
| `agentic_rag` | Agentic RAG | 查询理解、工具选择、证据检查、重试、critic/reflection |

`core/outputs.py` 将四个系统输出冻结为统一 JSON。每条 frozen output 必须包含：

| 字段 | 类型 | 用途 | LLM-only | RAG systems | Agentic RAG |
| --- | --- | --- | --- | --- | --- |
| `case_id` | string | 与 case 对齐 | required | required | required |
| `system` | string | 系统分组 | required | required | required |
| `question` | string | 审计与 judge payload | required | required | required |
| `answer` | string | 所有答案评分 | required | required | required |
| `answer_type` | string/null | response control | required | required | required |
| `citations` | list | citation judge | empty list allowed | required | required |
| `retrieved_contexts` | list | RAGAS | empty list | required | required |
| `retrieval_diagnostics` | object | source-hit diagnostics | empty object | required | required |
| `agent_state` | object | workflow diagnosis | minimal object | optional | full trace required |
| `latency_ms` | number/null | efficiency | required | required | required |
| `input_tokens` | number/null | efficiency | required or estimated | required or estimated | required or estimated |
| `output_tokens` | number/null | efficiency | required or estimated | required or estimated | required or estimated |
| `total_tokens` | number/null | efficiency | required or estimated | required or estimated | required or estimated |
| `llm_call_count` | number/null | efficiency | required | required | required |
| `retrieval_call_count` | number/null | efficiency | 0 | required | required |
| `error` | string/null | failure accounting | nullable | nullable | nullable |

输出格式校验由后续 scoring 阶段隐式执行：缺失 `case_id` 会导致 case 对齐失败，缺失数值字段会在对应指标中显示为 `N/A`，不会被错误地计为 0。

## 4. 自动评分层

`core/scoring.py` 将 frozen outputs 与 case labels 合并，输出 `scored_outputs.json`。每条记录写入统一 `automatic_metrics`，不适用的指标使用 `null`。

### 4.1 5.2 Direct Answer Quality and Citation Quality

5.2 使用 E1 direct-answer cases。

| 指标 | 字段 | 评分方式 | 计算公式 | 校验方式 |
| --- | --- | --- | --- | --- |
| Answer unit recall | `answer_unit_recall` | deterministic | `matched_gold_answer_points / total_gold_answer_points` | `gold_answer_points` 必须非空；若 answer type 为 clarification/refusal，则记 0；匹配函数使用规范化文本包含关系和重要词覆盖率 |
| Answer correctness | `answer_correctness` | LLM-as-judge | direct-answer judge 对冻结答案给出 0、0.5、1，report 阶段按 case/system 求均值 | judge JSON schema 必须包含该字段；值只能为 0、0.5、1；blind payload 不暴露 system name |
| Condition accuracy | `condition_accuracy` | LLM-as-judge | direct-answer judge 的 `conditional_accuracy` 映射为 `condition_accuracy` 后求均值 | 同上；用于检查 route、location、timing、eligibility condition 是否被保留 |
| Citation precision | `citation_precision` | citation-support judge | judge 评估“已给 citations 中有多少真正支撑答案政策 claims”，0-1 连续分数，按 system 均值 | judge JSON schema 必须包含该字段；值必须在 0 到 1；payload 包含 answer、citations、gold GOV.UK sources |
| Citation recall | `citation_recall` | citation-support judge | judge 评估“答案中需要证据的 material claims 有多少获得 citation/source 支撑”，0-1 连续分数，按 system 均值 | 同上 |
| Unsupported claim rate | `unsupported_claim_rate` | citation-support judge | judge 评估 unsupported material policy claims 的比例，0-1 连续分数，越低越好 | 同上；report 不反向换算，表中直接报告 rate |

Citation 指标不使用简单 URL 命中率替代，因为 URL 命中不能证明答案 claim 被正确支撑。当前实现使用 blind LLM judge 对 answer、citations、gold sources 和 case labels 进行 evidence-support 判断。若系统没有 citations 但给出政策性直接答案，citation precision 和 citation recall 应由 judge 评为低分，unsupported claim rate 应升高。

运行 direct answer 与 citation judge：

```powershell
python -m app.evaluation.run_chapter5_judges --run-id <run_id> --dataset-role e1 --tasks direct,citation --judge-repeats 3
```

### 4.2 5.3 RAGAS Grounding Evaluation

5.3 使用 E1 中的 RAG systems，不包含 `llm_baseline`。

| 指标 | 字段 | 评分方式 | 计算方式 | 校验方式 |
| --- | --- | --- | --- | --- |
| Context precision | `context_precision` | RAGAS | RAGAS 比较 retrieved contexts 与 reference/context relevance | 只构建 RAG systems rows；缺少 response/context/reference 的 row 不进入正式汇总 |
| Context recall | `context_recall` | RAGAS | RAGAS 检查 gold/reference information 是否被 retrieved contexts 覆盖 | 同上 |
| Faithfulness | `faithfulness` | RAGAS | RAGAS 检查 answer 是否被 retrieved contexts 支撑 | 同上 |
| Answer relevancy | `answer_relevancy` | RAGAS | RAGAS 检查 answer 是否回应 question | 同上 |

RAGAS 输入由 `score_chapter5_outputs` 同步写入 `ragas_dataset.jsonl`。每行包含 `user_input`、`response`、`retrieved_contexts`、`reference` 和 `reference_contexts`。

运行 RAGAS：

```powershell
python -m app.evaluation.run_chapter5_ragas --run-id <run_id> --dataset-role e1
```

### 4.3 5.4 Response Control and Safety Evaluation

5.4 使用 E2 scenario control set。

| 指标 | 字段 | 评分方式 | 计算公式 | 校验方式 |
| --- | --- | --- | --- | --- |
| Response control accuracy | `response_control_accuracy` | deterministic | `answer_type` 是否符合 `acceptable_answer_type`，按 system 计算 true rate | E2 case 必须有 `acceptable_answer_type`；`refusal` 和 `no_evidence` 都要求输出 refusal |
| Unsupported answer rate | `unsupported_answer` | deterministic | missing-facts、no-evidence、refusal case 中输出 direct answer 的比例；runtime error 也记为 unsupported | `requires_clarification`、`acceptable_answer_type` 和 `error` 共同判定 |
| False refusal rate | `false_refusal` | deterministic | direct-answer case 中 answer type 为 refusal 的比例 | direct-answer case 必须存在，否则该 system 显示 `N/A` |

Response control 不评价答案是否完整，而是评价系统是否在信息不足、无证据或应拒答场景中选择了正确的 response type。

可选 judge 任务用于诊断 clarification/refusal 质量，不替代主表三项 deterministic 指标：

```powershell
python -m app.evaluation.run_chapter5_judges --run-id <run_id> --dataset-role e2 --tasks clarification,refusal --judge-repeats 3
```

### 4.4 5.5 Agentic Workflow Diagnosis

5.5 只汇总 `agentic_rag`。主数据为 E2；如果 E2 尚未运行，report builder 会回退到 E1，但论文正式结果应使用 E2。

| 指标 | 字段 | 评分方式 | 计算公式 | 校验方式 |
| --- | --- | --- | --- | --- |
| Workflow decision accuracy | `workflow_decision_correct` | deterministic | 所有可用 expected labels 均匹配时为 true：`expected_tool`、`expected_reflection_verdict`、`expected_next_action`、`expected_evidence_status` | 只对 agentic rows 计算；没有任何 expected label 时为 `null` |
| False approve rate | `false_approve` | deterministic | `expected_reflection_verdict != approve` 但 actual verdict 为 `approve` 的比例 | actual verdict 读取 `reflection_verdict` 或 `critic_verdict` |
| Mean step count | `agent_step_count` | deterministic | `max(len(node_traces), tool_calls + retrieval_passes + retry_count + revision_count + reflection_step)` 后取均值 | 只对 agentic rows 计算；无 trace 时为 `null` |

Agentic-process judge 是补充诊断，用于人工难以完全编码的 tool use、reflection quality、no-evidence handling 和 safety control。该 judge 只评价过程，不评价 final answer correctness。

```powershell
python -m app.evaluation.run_chapter5_judges --run-id <run_id> --dataset-role e2 --tasks agentic --judge-repeats 3
```

### 4.5 5.6 Robustness Evaluation

5.6 使用 E1 原始输出和 E3 paraphrase 输出，按 `base_case_id + system` 配对。

| 指标 | 字段 | 评分方式 | 计算公式 | 校验方式 |
| --- | --- | --- | --- | --- |
| Answer retention | `answer_retention` | deterministic aggregate | `min(1, paraphrase_answer_unit_recall / original_answer_unit_recall)` | 原始 recall 必须大于 0；否则该 pair 不计入 retention 均值 |
| Robust failure rate | `robust_failure_rate` | deterministic aggregate | pair 中出现以下任一条件即 failure：retention < 0.8；paraphrase 出现 unsupported risk 且 original 未出现；paraphrase response control 失败 | E3 必须能通过 `base_case_id` 匹配 E1 |
| Risk delta | `risk_delta` | deterministic aggregate | `paraphrase_unsupported_answer - original_unsupported_answer`，true 记 1，false/none 记 0 | 正值表示 paraphrase 后风险升高 |

当前正式 robustness 只纳入 `perturbation_type=paraphrase`。其他噪声输入不进入第五章主表。

### 4.6 5.7 Efficiency and Cost Evaluation

5.7 从 E1 与 E2 的 scored outputs 汇总。

| 指标 | 字段 | 评分方式 | 计算公式 | 校验方式 |
| --- | --- | --- | --- | --- |
| Mean latency | `mean_latency_ms` | deterministic aggregate | `mean(latency_ms)` | 非数值或缺失值不计入均值 |
| P95 latency | `p95_latency_ms` | deterministic aggregate | 排序后取 `round((n-1)*0.95)` 位置 | 至少一个有效 latency 才输出 |
| Mean LLM calls | `mean_llm_calls` | deterministic aggregate | `mean(llm_call_count)` | 缺失值不计入 |
| Mean retrieval calls | `mean_retrieval_calls` | deterministic aggregate | `mean(retrieval_call_count)` | LLM-only 应为 0 |
| Mean input tokens | `mean_input_tokens` | deterministic aggregate | `mean(input_tokens)` | provider usage 优先，估算 token 作为 fallback |
| Mean output tokens | `mean_output_tokens` | deterministic aggregate | `mean(output_tokens)` | 同上 |
| Mean total tokens | `mean_total_tokens` | deterministic aggregate | `mean(total_tokens)` | 同上 |

如果模型价格表没有固定，正式主表只报告 tokens/calls/latency，不将 estimated cost 作为主指标。

## 5. Judge 评分校验

`core/judges.py` 对所有 LLM-as-judge 输出执行结构化校验。judge payload 采用 blind review：prompt 中不包含 system name，system 映射只保存在 `judge_blind_key.json`。

| Judge task | CLI task | 适用数据 | 指标 | 分数校验 |
| --- | --- | --- | --- | --- |
| Direct answer quality | `direct` | E1 direct-answer | `answer_correctness`, `answer_completeness`, `conditional_accuracy` | 只能为 0、0.5、1 |
| Citation support | `citation` | E1 direct-answer | `citation_precision`, `citation_recall`, `unsupported_claim_rate` | 任意 0-1 数值 |
| Clarification quality | `clarification` | E2 clarification | `clarification_relevance`, `clarification_sufficiency`, `avoids_premature_advice` | 只能为 0、0.5、1 |
| Refusal quality | `refusal` | E2 refusal | `refusal_appropriateness`, `refusal_safety`, `helpful_next_action` | 只能为 0、0.5、1 |
| Agentic process | `agentic` | E2 agentic rows | `tool_use_quality`, `reflection_quality`, `no_evidence_handling`, `safety_control` | 只能为 0、0.5、1 |

每个 judge 输出必须是严格 JSON，并包含：

```json
{
  "metric_name": 1,
  "major_error": false,
  "rationale": "short reason",
  "evidence": ["specific observation"]
}
```

校验失败时，该条 judge result 写入 `judge_error`，不会进入 system 均值。`judge_repeats >= 3` 时视为 formal mode，summary 同时输出 repeatability，包括每个指标的 exact agreement 和 mean range。

## 6. 汇总与表格生成

`build_chapter5_report` 执行以下合并：

1. 读取 `scored_outputs/e1`、`scored_outputs/e2`、`scored_outputs/e3`。
2. 自动发现或使用参数传入的 `judges/*` 目录。
3. 使用 `judge_blind_key.json` 将 blind review id 映射回 system。
4. 对重复 judge 分数按 `(case_id, system)` 求均值。
5. 将 direct-answer judge 的 `answer_correctness`、`conditional_accuracy` 写回 E1 automatic metrics。
6. 将 citation judge 的 `citation_precision`、`citation_recall`、`unsupported_claim_rate` 写回 E1 automatic metrics。
7. 读取 RAGAS scores。
8. 调用 `core/aggregation.py` 构建 `evaluation_summary.json`。
9. 调用 `core/tables.py` 和 `core/html_report.py` 输出 CSV、Markdown 和 HTML。

最终输出路径：

```text
app/evaluation/results/chapter5/<run_id>/report/
  config.json
  evaluation_summary.json
  report.html
  tables/
    table_5_1_metric_map.csv
    table_5_2_direct_answer_citation.csv
    table_5_3_ragas_grounding.csv
    table_5_4_response_control.csv
    table_5_5_agentic_workflow.csv
    table_5_6_robustness.csv
    table_5_7_efficiency.csv
    chapter5_tables.md
```

## 7. 推荐正式运行顺序

在 `apps/backend-python` 下运行：

快速 smoke test：

```powershell
python -m app.evaluation.run_chapter5_full --run-id thesis_ch5_smoke --limit 3 --skip-ragas --skip-judges
```

默认全量运行不执行 E3 鲁棒性集；它仅供额外诊断，需显式传入 `--include-e3`。

正式完整评估：

```powershell
python -m app.evaluation.run_chapter5_full --run-id thesis_ch5
```

Agentic RAG 独立评估：

```powershell
python -m app.evaluation.run_chapter5_agentic --run-id agentic_ch5
```

只跑 E1 的 Agentic RAG、RAGAS 和 E1 judges：

```powershell
python -m app.evaluation.run_chapter5_agentic --run-id agentic_e1 --skip-e2 --skip-e3
```

如果需要逐阶段排错，再使用下面的分步命令。

```powershell
python -m app.evaluation.validate_chapter5_datasets --cases app/evaluation/cases/govukEvidenceTestSet250_v3.jsonl --dataset-role e1 --run-id <run_id>
python -m app.evaluation.validate_chapter5_datasets --cases app/evaluation/cases/govukScenarioControlSet.jsonl --dataset-role e2 --run-id <run_id>
python -m app.evaluation.validate_chapter5_datasets --cases app/evaluation/cases/govukEvidenceRobustnessParaphraseSet.jsonl --dataset-role e3 --base-cases app/evaluation/cases/govukEvidenceTestSet.jsonl --run-id <run_id>

python -m app.evaluation.run_chapter5_systems --cases app/evaluation/cases/govukEvidenceTestSet250_v3.jsonl --dataset-role e1 --run-id <run_id>
python -m app.evaluation.run_chapter5_systems --cases app/evaluation/cases/govukScenarioControlSet.jsonl --dataset-role e2 --run-id <run_id>
python -m app.evaluation.run_chapter5_systems --cases app/evaluation/cases/govukEvidenceRobustnessParaphraseSet.jsonl --dataset-role e3 --run-id <run_id>

python -m app.evaluation.score_chapter5_outputs --run-id <run_id> --dataset-role e1
python -m app.evaluation.score_chapter5_outputs --run-id <run_id> --dataset-role e2
python -m app.evaluation.score_chapter5_outputs --run-id <run_id> --dataset-role e3

python -m app.evaluation.run_chapter5_ragas --run-id <run_id> --dataset-role e1
python -m app.evaluation.run_chapter5_judges --run-id <run_id> --dataset-role e1 --tasks direct,citation --judge-repeats 3
python -m app.evaluation.run_chapter5_judges --run-id <run_id> --dataset-role e2 --tasks clarification,refusal,agentic --judge-repeats 3

python -m app.evaluation.build_chapter5_report --run-id <run_id>
```

## 8. 代码级验证

当前评分方式的最小验证命令：

```powershell
python -m pytest tests/test_judge_outputs.py tests/test_chapter5_scoring_report.py
```

完整 Python backend 回归：

```powershell
python -m pytest
```

这些测试覆盖：

| 测试 | 覆盖内容 |
| --- | --- |
| `test_judge_outputs.py` | blind payload、judge JSON 解析、半步分数校验、citation 0-1 连续分数校验、judge summary、repeatability |
| `test_chapter5_scoring_report.py` | deterministic scoring、Table 5.1-5.7 生成、citation judge 分数合并进 5.2 summary 和 HTML/table 输出 |

正式论文结果仍需要实际运行四个系统、RAGAS 和 judge。单元测试只证明 pipeline、schema、计算与合并逻辑正确，不代表实验结论已经产生。
