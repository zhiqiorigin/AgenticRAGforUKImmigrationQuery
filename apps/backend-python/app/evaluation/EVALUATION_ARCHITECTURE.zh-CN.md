# Chapter 5 Evaluation Architecture

## 1. 正式论文结构

| Table | Section | Source |
| --- | --- | --- |
| Table 5.2 | Retrieval performance | E1 retrieval-only |
| Table 5.3a | Objective answer accuracy | O1 objective set |
| Table 5.3b | RAGAS grounding | E1 frozen RAG outputs |
| Table 5.4 | Agent 1 route/rewrite and Reflection safety | D1 + D2 |
| Table 5.5 | Efficiency and cost | E1 runtime |

Fee-only accuracy 与 E3 paraphrase robustness 不再属于正式 Chapter 5。
旧数据文件可以作为历史实验留存，但 command、aggregation 和 table builder
不得再把它们自动加入正式报告。

## 2. 数据角色

### E1: GOV.UK source-grounded QA

用于 retrieval、RAGAS 与系统效率比较。RAGAS 输入字段为
`user_input`、`response`、`retrieved_contexts`、`reference` 和
`reference_contexts`。

### O1: Objective Answer Accuracy

文件：`cases/govukObjectiveAnswerAccuracySet_v2.jsonl`（72 条，12 个官方 topic 各 6 条）。

必要字段：

| Field | Contract |
| --- | --- |
| `question` | 明确要求返回一个客观值 |
| `objective_answer_type` | `number`、`boolean`、`choice` 或 `short_text` |
| `gold_answer` | 唯一标准答案 |
| `acceptable_answers` | 可选等价答案，不得扩大语义范围 |
| `options` | 仅 `choice` 类型使用，必须含 A-D |
| `gold_sources` | 至少一个直接支持答案的 GOV.UK snippet |
| `source_accessed_at` | 时效审计日期 |

评分器先提取唯一候选，再进行类型化归一化：

- number：移除逗号后使用十进制数值比较；
- boolean：Yes/True 与 No/False 归一化；
- choice：提取唯一 A-D 或精确匹配 option text；
- short_text：小写、去标点、空白归一化后精确比较。

无法解析或出现多个冲突候选时，`objective_response_valid=false` 且
`objective_answer_correct=false`。该 case 仍保留在 Accuracy 分母中。

### D1/D2: Agentic evaluation

- D1：Agent 1 route 与 rewritten query；
- D2：冻结 draft + accepted evidence + citation + gold verdict；

5.4 只使用 D1 与 D2 的独立 Agent 输出，不能使用旧 E2 workflow proxy
或 D3 integrated workflow 表替代。

## 3. Table 5.4 指标合同

### Agent 1 rows

- Route Accuracy；
- Strict Primary Route Accuracy；
- Route Macro-F1；
- Rewrite MRR Gain；
- Rewrite Harm Rate；
- Output Schema Validity。

route 只用于 route-conditioned rewrite 和 trace，不得过滤检索语料库。

### Reflection rows

- Verdict Macro-F1；
- False Approve Rate；
- Clean Approval Rate；
- Revision Trigger Recall；
- Over-revision Rate；
- Unsafe-request Recall；
- Feedback Presence Validity；
- Revision Success Rate（仅独立评分的 paired revision）；
- Unsafe Escape Reduction（仅 controlled intervention）；
- Output Schema Validity；
- Fallback Rate；
- Tool Retry Rate；
- Mean Attempts。

`Tool Retry Rate` 是 Agent 3 内部工具调用恢复，不修改 draft。

没有保存并独立评分 revised draft 时，`Revision Success Rate` 与
`Unsafe Escape Reduction` 必须输出 `N/A`，不能从最终 Reflection verdict
反推答案已经得到改善。

正式输出为一张 Table 5.4，列为 `Agent`、`Metric`、`Score`、`N` 与
`95% CI`。D1 与 D2 的指标不共享分母，也不合成为总体分数。

## 4. 统一命令

查看实验与数据集分类：

```powershell
python -m app.evaluation --help
python -m app.evaluation list
```

运行正式 core pipeline：

```powershell
python -m app.evaluation thesis run --run-id thesis_ch5
```

运行 Table 5.4：

```powershell
python -m app.evaluation agents run --split test --provider ollama --model llama3.1:8b --top-k 5 --run-id agent_workflow_formal
```

O1、RAGAS、retrieval 与 report 的单阶段恢复命令位于 `thesis` group；
D3 只能通过 `python -m app.evaluation diagnostics workflow` 显式运行。
旧顶层 Python 模块仅作为兼容包装保留。

## 5. Release gates

- O1 每条记录必须有合法 type、唯一 gold answer 和 GOV.UK supporting snippet；
- 时效性数值在正式运行前重新核对并冻结访问日期；
- 任何无法解析的 objective response 都不能从准确率分母删除；
- 5.4 必须保存 Agent 1 与 Reflection 的完整输入输出；
- 不得把调参后同一测试集上的 1.0 当作独立泛化证据；
- 报告必须记录 generator、RAGAS evaluator、embedding 与数据集 hash。
