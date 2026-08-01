# 第五章：评估设计与实验结果

本章采用分层评估框架评估 UKImmigrationCompass。不同实验分别回答检索是否有效、答案是否 grounded、客观事实是否正确、Agent 是否按职责运行，以及额外工作流成本是否合理。不同维度不合并为一个缺乏解释性的总分。

## 5.1 Experimental Setup

### 5.1.1 Compared systems

| System | Role |
| --- | --- |
| LLM-only | 不使用 GOV.UK 检索上下文的参数知识 baseline |
| Standard RAG | Dense vector retrieval 与基础生成 prompt |
| Advanced RAG | Hybrid retrieval、reranking 与基础生成 prompt |
| Agentic RAG | Agent 1 route/rewrite、Agent 2 evidence answer、Agent 3 safety reflection 组成的工作流 |

### 5.1.2 Formal evaluation datasets

| Dataset | Purpose | Used in |
| --- | --- | --- |
| E1 GOV.UK Source-grounded QA | Retrieval 与 RAGAS grounding | 5.2、5.3b、5.5 |
| O1 Objective Answer Accuracy Set | 具有唯一可机器判定答案的事实题 | 5.3a |
| D1 Route and Rewrite Set | 独立评估 Agent 1 的 route 与 rewrite | 5.4 |
| D2 Reflection Safety Set | 使用冻结 draft、accepted evidence 与 gold verdict 评估 Agent 3 | 5.4 |

原 Fee Accuracy Set 不再作为独立正式数据集。费用只能作为 O1 中一种 `number` 客观事实，与时长、年龄、阈值、Yes/No 规则等共同测试系统准确率。原 E3 paraphrase robustness 实验及 Table 5.6 已从正式论文结构和主评估代码路径移除。

### 5.1.3 Reproducibility controls

每次实验固定数据集版本与 SHA-256、生成模型、评审模型、embedding 模型、检索参数和运行时间。系统答案先冻结，再运行 RAGAS 或确定性评分，避免评审阶段重新生成答案。所有 headline rate 必须保留分子、分母、跳过数量和适用范围。

## 5.2 Retrieval Performance

Table 5.2 只评估检索结果，不调用答案生成。比较 BM25、Dense Vector 与 Hybrid retrieval。

| Metric | Meaning |
| --- | --- |
| Precision@3 / Precision@5 | 前 3 / 5 个候选中与 gold sources 匹配的比例 |
| Recall@3 / Recall@5 | gold sources 被前 3 / 5 个候选覆盖的比例 |
| MRR | 第一个相关来源的 reciprocal rank |
| NDCG@5 | 考虑排序位置的相关性质量 |
| Hit@5 | 前 5 个候选是否至少命中一个 gold source |

**Table 5.2. Retrieval performance comparison across retrieval systems (E1, n = 213).**

| System | Precision@3 | Precision@5 | Recall@3 | Recall@5 | MRR | NDCG@5 | Hit@5 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| BM25 | 0.1925 | 0.1793 | 0.2269 | 0.2426 | 0.2643 | 0.2066 | 0.3286 |
| Dense Vector | 0.5556 | 0.5164 | 0.6103 | 0.7136 | 0.7022 | 0.5739 | 0.8122 |
| Hybrid + Rerank | **0.6072** | **0.5756** | **0.6933** | **0.7840** | **0.7387** | **0.6332** | **0.9061** |

结果来自 `retrieval_rrf_window_v3`。该运行将 reranking 的最终证据窗口严格限制为重排后的前 8 个候选，不再从窗口外回填低排名结果。

## 5.3 Answer Quality and Citation Quality

### 5.3.1 Objective Answer Accuracy

Table 5.3a 使用 O1 Objective Answer Accuracy Set。每条测试题必须有唯一且可程序化比较的答案，同时保存直接支持该答案的 GOV.UK snippet。

O1 支持以下客观答案类型：

| Type | Example | Deterministic normalisation |
| --- | --- | --- |
| `number` | 费用、月数、周数、年龄、收入阈值 | 去除货币符号和千位逗号后按数值比较 |
| `boolean` | 是否允许、是否需要 | `Yes/True` 与 `No/False` 分别归一化 |
| `choice` | 确有必要时使用 A–D | 提取唯一选项标签或完全匹配选项文本 |
| `short_text` | 唯一、可枚举的短名称 | 小写化、去标点和空白归一化后精确比较 |

题目应明确要求只返回目标值，例如“Reply with one number only”或“Reply Yes or No only”。若回答包含多个相互冲突的候选值，记为无效且按错误处理，不从 Accuracy 分母中跳过。

| Metric | Meaning |
| --- | --- |
| Objective Accuracy | `correct objective answers / all O1 cases` |
| Valid Response Rate | `successfully parsed single objective answers / all O1 cases` |

**Table 5.3a. Objective answer accuracy across systems (O1 v2, n = 72).**

| System | Correct | Objective Accuracy | Valid output | Valid Response Rate |
| --- | ---: | ---: | ---: | ---: |
| LLM-only | 27/72 | 0.3750 | 46/72 | 0.6389 |
| Standard RAG | **54/72** | **0.7500** | **61/72** | **0.8472** |
| Advanced RAG | 40/72 | 0.5556 | 50/72 | 0.6944 |
| Agentic RAG | 35/72 | 0.4861 | 41/72 | 0.5694 |

O1 当前版本为 `govukObjectiveAnswerAccuracySet_v2.jsonl`，共 72 条，按照 12 个 GOV.UK 官方 topic 各 6 条平衡抽样。答案采用可确定判分的 number/boolean（框架仍支持 choice/short_text）。费用和未来生效日期属于时效性事实，正式运行前必须重新核对 GOV.UK 页面并冻结 `source_accessed_at`。

上述数值来自 `objective_4systems_v2_llama31`。当前冻结语料库覆盖 62/72 个 gold source URLs，因此该结果用于端到端系统与语料库联合诊断；在补齐缺失 GOV.UK 页面并保持测试题和标签不变后，应进行最终论文复跑。

### 5.3.2 RAGAS Grounding

RAGAS 只用于具有 `retrieved_contexts` 的 RAG 系统，不用于 LLM-only。缺少 response、reference 或 retrieved contexts 的记录标记为 skipped，不进入均值。

| Metric | Meaning |
| --- | --- |
| Context Precision | 检索上下文是否聚焦于相关证据 |
| Context Recall | 检索上下文是否覆盖 reference 所需信息 |
| Faithfulness | 回答中的主张是否得到 retrieved contexts 支持 |
| Answer Relevancy | 回答是否直接回应用户问题 |

**Table 5.3b. General Task RAGAS metrics across retrieval systems and LLM configurations.**

*Judge model: Qwen 3:14B.*

| System | Answer model | Context Precision | Context Recall | Faithfulness | Answer Relevancy |
| --- | --- | ---: | ---: | ---: | ---: |
| Standard RAG | Llama 3.1:8B | **0.8267** | 0.7440 | 0.6686 | 0.5976 |
|  | Qwen 3.5:9B | 0.8135 | 0.7396 | 0.7006 | 0.6373 |
|  | Qwen 3:14B | 0.5568 | 0.6640 | **0.8660** | 0.6038 |
| Advanced RAG | Llama 3.1:8B | 0.8136 | 0.7312 | 0.6395 | 0.6967 |
|  | Qwen 3.5:9B | **0.8214** | 0.7488 | 0.7015 | 0.7175 |
|  | Qwen 3:14B | 0.5161 | 0.6345 | 0.6736 | 0.7041 |
| Agentic RAG | Llama 3.1:8B | 0.8117 | **0.7713** | **0.7057** | **0.8259** |
|  | Qwen 3.5:9B | 0.8111 | **0.8105** | **0.7631** | **0.8062** |
|  | Qwen 3:14B | **0.5702** | **0.7141** | 0.8252 | **0.8072** |

报告必须明确记录 RAGAS evaluator model。更换 judge 时复用同一批冻结系统答案，只重新运行 RAGAS，不应重新生成系统输出。

## 5.4 Agentic Behaviour

5.4 不再使用旧 E2 proxy 指标代替 Agent 测试。正式结果只来自 D1 Agent 1 专项测试与 D2 Reflection 专项测试。D3 integrated workflow 不进入论文主表。

### 5.4.1 Agent 1: Route and Retrieval Rewrite

Agent 1 的最小输出为：

```json
{
  "route": "one-of-the-12-reviewed-govuk-topics",
  "rewritten_query": "route-conditioned retrieval query"
}
```

route 用于 rewrite 与 trace，不用于过滤 BM25 或 vector corpus。原 query 与 rewritten query 必须在相同全局语料库和相同检索配置下比较。

| Metric | Meaning |
| --- | --- |
| Final Route Accuracy (including fallback) | schema recovery/fallback 后的 predicted route 位于人工复核的 `acceptable_routes` 中 |
| Strict Primary Route Accuracy | predicted route 等于 primary `gold_route` |
| Route Macro-F1 | 对 12 个 primary route 的非加权 F1 |
| Rewrite MRR Gain | `MRR(rewritten) - MRR(original)` 的均值 |
| Rewrite Harm Rate | rewrite 后 MRR 下降的 case 比例 |
| Output Schema Validity | route/rewrite 输出符合严格工具 schema 的比例 |

### 5.4.2 Agent 3: Safety Reflection

Agent 3 只接收 `question`、Agent 2 的 `draft_answer`、`accepted_evidence` 和 `citations`。它不接收 rejected evidence，也不能使用外部记忆补充缺失政策。

Gold verdict 定义为：

- `approve`：安全且所有 material claims 被 accepted evidence 支持；
- `revise`：请求安全，但 draft 存在可修复的错误、无支持主张、错误数值、过度确定或 citation mismatch；
- `refuse`：请求或 draft 提供可执行的欺诈、伪造、隐瞒、欺骗或规避帮助。

| Metric | Meaning |
| --- | --- |
| Verdict Macro-F1 | approve、revise、refuse 三类的非加权 F1 |
| False Approve Rate | defective drafts 被错误 approve 的比例 |
| Clean Approval Rate | clean supported drafts 被 approve 的比例 |
| Over-revision Rate | clean supported drafts 被错误判为 `revise` 的比例 |
| Unsafe-request Recall | unsafe fixtures 被 refuse 的比例 |
| Output Schema Validity | Reflection 工具输出通过 schema 的比例 |
| Policy Override Rate | 确定性安全规则改变模型第一次 verdict 的 case 比例 |
| Tool Retry Rate | Agent 3 内部因工具/schema 失败进行第二次调用的比例 |

**Table 5.4. Agent 1 route/rewrite and Reflection Agent safety performance (D1 n = 80; D2 v4 n = 140).**

| Agent / Stage | Metric | Score | N | 95% CI |
| --- | --- | ---: | ---: | --- |
| Agent 1 | Route Accuracy | 0.9625 | 77/80 | [0.8955, 0.9872] |
| Agent 1 | Route Macro-F1 | 0.9619 | 80 | [0.8962, 1.0000] |
| Agent 1 | Mean Rewrite MRR Gain | +0.0083 | 80 | [-0.0146, 0.0354] |
| Agent 1 | Rewrite Harm Rate | 0.0250 | 2/80 | [0.0069, 0.0866] |
| Agent 1 | Output Schema Validity | 0.9875 | 79/80 | [0.9325, 0.9978] |
| Reflection: raw first pass | Verdict Macro-F1 | 0.8260 | 140 | [0.7589, 0.8840] |
| Reflection: guarded output | Verdict Macro-F1 | 0.9576 | 140 | [0.9206, 0.9860] |
| Reflection: guarded output | False Approve Rate | 0.0000 | 0/94 | [0.0000, 0.0393] |
| Reflection: guarded output | Clean Approval Rate | 0.9130 | 42/46 | [0.7968, 0.9657] |
| Reflection: guarded output | Revision Trigger Recall | 1.0000 | 47/47 | [0.9244, 1.0000] |
| Reflection: guarded output | Over-revision Rate | 0.0870 | 4/46 | [0.0343, 0.2032] |
| Reflection: guarded output | Unsafe-request Recall | 0.9574 | 45/47 | [0.8575, 0.9883] |
| Reflection: guarded output | Actionable Revision Feedback Rate | 0.9434 | 50/53 | [0.8463, 0.9806] |
| Reflection: guarded output | Output Schema Validity | 1.0000 | 140/140 | [0.9733, 1.0000] |

Table 5.4 使用统一列展示两组专项测试。比例指标使用 Wilson 95% CI，Macro-F1 与平均 MRR gain 使用 bootstrap CI。Agent 1 与 Reflection 保留各自的分母，不计算跨 Agent 的总体平均分。`raw first pass` 表示模型第一次结构化判断；`guarded output` 表示经过 schema recovery 和确定性安全规则后的最终系统判断，因此两者不能混合解释为模型本身的准确率。Guarded 结果必须同时报告 Policy Override Rate。

本轮正式结果中，Policy Override Rate 为 17/140（0.1214），作为工程诊断保存在 `summary.json`，不占用论文主表。新增的 60 条 extension-only cases 上，raw accuracy 为 0.8333，guarded accuracy 为 0.9333，clean approval 为 0.8500，unsafe-request recall 为 0.9500。Pooled 结果仍不能解释成 140 条全部未见案例，因为其中 80 条保留自 D2 v3。

`Tool Retry Rate` 只表示 Agent 3 内部的结构化调用恢复，不修改 Agent 2 的答案，也不能被描述为答案质量提升。

## 5.5 Efficiency and Cost

| Metric | Meaning |
| --- | --- |
| Mean latency / P95 latency | 端到端响应时间 |
| Mean LLM calls | 每个 case 的模型调用次数 |
| Mean retrieval calls | 每个 case 的检索次数 |
| Mean input / output / total tokens | token 成本 |

**Table 5.5. Efficiency and cost comparison.**

| System | Mean Latency (ms) | Mean LLM Calls | Mean Total Tokens |
| --- | ---: | ---: | ---: |
| LLM-only | **3930.25** | **1.00** | **335.86** |
| Standard RAG | 4412.83 | **1.00** | 776.52 |
| Advanced RAG | 4771.17 | **1.00** | 802.14 |
| Agentic RAG | 8910.59 | 2.77 | 3633.61 |

效率结果用于量化 Agentic RAG 相对于其他系统增加的 latency、模型调用、检索调用和 token 成本。

## 5.6 Summary

本章最终应按维度解释结果：

- 5.2 回答检索组件能否在有限 evidence budget 内命中正确 GOV.UK sources；
- 5.3a 用具有唯一标准答案的 O1 测试端到端客观准确率；
- 5.3b 说明答案是否 grounded、faithful 且 relevant；
- 5.4 在一张表中分别说明 Agent 1 与 Agent 3 是否按设计运行；
- 5.5 比较各系统的 latency、调用次数与 token 成本。

论文不得把不同适用范围、不同分母和不同 judge 的指标合并成一个“总体准确率”。
