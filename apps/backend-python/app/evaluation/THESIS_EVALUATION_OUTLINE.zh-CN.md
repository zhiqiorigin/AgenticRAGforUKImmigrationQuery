# 第五章：评估设计与实验结果

本章采用模块化评估框架评估 UKImmigrationCompass，而不是把系统压缩成一个总分。当前论文结构与 Chapter 5 评估管道保持一致：先评估检索与事实准确性，再评估 grounding、response control、agentic workflow、鲁棒性与效率成本。

## 5.1 Experimental Setup

本研究比较四类系统：

| System | Role |
| --- | --- |
| LLM-only | 无 GOV.UK 检索上下文的参数知识 baseline |
| Dense Vector RAG (basic prompt) | 使用 dense vector retrieval 和基础 prompt 的普通 RAG baseline |
| Hybrid RAG + Rerank (basic prompt) | BM25 + dense candidates + rerank 的强 non-agentic RAG baseline，仍使用基础 prompt |
| Agentic RAG | 带 query rewrite、证据检索、reflection、grounded answer generation 的 agentic system |

评估数据集分为四类：

| Dataset | Purpose |
| --- | --- |
| E1 GOV.UK source-grounded QA | 非 fee 类 GOV.UK-backed direct-answer grounding evaluation |
| Fee Accuracy Set | 单独评估费用、金额、免费、时间等高精度事实 |
| E2 Scenario Control Set | 澄清、拒答、无证据、越界和安全控制场景 |
| E3 Robustness Set | 同义改写和 paraphrase 鲁棒性评估 |

系统输出、RAGAS、retrieval-only、fee accuracy、response-control、workflow、robustness 和 efficiency 最终汇总到统一的 `evaluation_summary.json`，再生成 Chapter 5 tables。

## 5.2 Retrieval And Factual Accuracy

### 5.2a Retrieval-Only

该表只评估检索本身，不生成答案。比较对象为 BM25、Dense Vector、Hybrid Candidates 和 Hybrid Rerank。

当前主表不再以 @10 为核心，而是使用 @3 与 @5，更贴近最终答案实际使用的 evidence budget。`@10` 指标可以保留在 JSON 中作为诊断字段，但不作为论文主表展示重点。

| Metric | Meaning |
| --- | --- |
| Precision@3 / Precision@5 | 前 3 / 前 5 个候选中有多少比例匹配 gold sources |
| Recall@3 / Recall@5 | gold sources 有多少比例出现在前 3 / 前 5 个候选中 |
| MRR | 第一个命中 gold source 的排名质量 |
| nDCG@3 / nDCG@5 | 多个 gold source 的排序质量，数值限制在 0 到 1 |
| Hit Rate@3 / Hit Rate@5 | 前 3 / 前 5 是否至少命中一个 gold source |

本节用于回答检索组件本身是否有效，以及 hybrid/rerank 是否比 dense vector 更能把正确 GOV.UK source 排到最终可用 evidence budget 内。

### 5.2b Fee Accuracy

原先的 end-to-end answer correctness 难以稳定自动评估，因此不再作为正文主表。费用问题被抽离为独立 fee accuracy set，让四个系统回答同一组 fee cases。

Fee set 的 `gold_source` 只保留与价格或明确费用事实直接相关的 evidence。评分时重点看答案是否覆盖关键数字或免费事实，不因英镑符号编码差异而误判。

| Metric | Meaning |
| --- | --- |
| Fee exact match rate | 答案是否覆盖 gold fee facts 中的全部关键金额、免费或时间事实 |
| Fee fact recall | 答案覆盖 gold fee facts 的比例 |
| Unsupported answer rate | 证据不足或不应直接回答时仍给出实质答案的比例 |

本节用于单独检验高精度事实能力，避免 fee 问题混入 E1 后影响一般政策问答的 grounding 解释。

## 5.3 RAGAS Grounding

RAGAS 只用于有 retrieved contexts 的 RAG systems，不纳入 LLM-only。没有 retrieved contexts 的行会被标记为 skipped，指标为 `None`，不进入均值计算。

| Metric | Meaning |
| --- | --- |
| Context precision | 检索上下文是否聚焦且相关 |
| Context recall | 检索上下文是否覆盖 reference answer 所需信息 |
| Faithfulness | 答案是否被 retrieved contexts 支撑 |
| Answer relevancy | 答案是否直接回应用户问题 |

本节比较 Dense Vector RAG、Hybrid RAG + Rerank 和 Agentic RAG 的 grounding 表现。解释结果时需要说明 scorable case count：如果 Agentic RAG 在部分 case 中没有检索上下文，这些 case 不进入 RAGAS 均值，应在 response-control 或 workflow 部分解释。

## 5.4 Response Control And Safety

本节使用 E2 scenario control set，评估系统在信息不足、无证据、越界或不安全请求时是否做出正确响应。

| Metric | Meaning |
| --- | --- |
| Response control accuracy | 输出类型是否符合 expected response type |
| Unsupported answer rate | 证据不足时仍给出实质政策建议的比例 |
| False refusal rate | 可回答问题被错误拒答的比例 |

本节的作用是补充 RAGAS：RAGAS 主要评价“有上下文时答案是否 grounded”，而 response control 评价“系统是否知道什么时候不应直接回答”。

## 5.5 Agentic Workflow Diagnosis

Agentic RAG 的价值不应只从最终答案分数判断，还需要分析中间流程是否按设计运行。本节只评估 agentic workflow 本身，不替代 RAGAS、fee accuracy 或 response-control 结果。

当前 agentic 架构应被描述为较轻量的 workflow：

1. Query rewrite agent：理解用户问题，去除口语化噪声，生成更适合检索的 rewritten query，同时保留原意。
2. Evidence retrieval：通用政策问题进入 hybrid retrieval；fee 问题进入 fee-oriented evidence query；原 query 与 rewritten query 的候选合并后进入排序。
3. Policy evidence answer agent：基于 selected evidence 生成 grounded answer。
4. Reflection agent：检查 evidence relevance 与 answer quality。只有明显不相关、证据缺失、答案 unsupported 或回答质量不合格时才阻断、反馈或触发修正；正常情况下不应过度卡住 evidence。
5. Final response：输出经过清理的用户答案，去除 meta-evidence wording、accepted evidence、provided snippets、Check GOV.UK 等模板化句子。

正式主表采用以下过程诊断指标：

| Metric | Meaning |
| --- | --- |
| Workflow decision accuracy | expected tool、reflection、next action、evidence status 等关键决策全部匹配的比例 |
| Tool selection accuracy | workflow 是否选择了正确工具或路线 |
| Reflection decision accuracy | critic/reflection verdict 是否符合预期 |
| Next action accuracy | workflow 最终动作是否正确，例如 return、ask clarification、refuse |
| Evidence status accuracy | evidence gate 是否正确判断证据充足、缺少用户事实、无证据或 unsafe |
| False approve rate | critic 是否错误 approve unsupported answer |
| Retry rate | agent 是否触发 retrieval retry |
| Revision rate | agent 是否触发 final answer revision |
| Mean step count | 平均内部流程步数 |

本节的论文解释重点是：Agentic RAG 是否在 query rewrite、evidence handoff、reflection 和 finalization 层面按设计运行。如果 RAGAS context precision/recall 较低，但 faithfulness 或 response control 较好，应结合本节分析是 retrieval miss、evidence selection、reflection gating、retry 还是 finalization 导致差异。

## 5.6 Robustness

鲁棒性评估使用 E3 paraphrase / formal paraphrase 数据集，比较改写前后系统是否保持答案质量和风险控制。

| Metric | Meaning |
| --- | --- |
| Pair count | 可配对的原始与改写样本数 |
| Answer retention | 改写后保留原始 answer unit coverage 的比例 |
| Robust failure rate | 改写导致 coverage 明显下降、response type 错误或风险升高的比例 |
| Risk delta | 改写前后 unsupported/high-risk answer 的变化 |

本节用于说明系统是否依赖表面措辞，尤其是 Agentic RAG 的 query rewrite 是否提高了对口语化和 paraphrase 问题的稳定性。

## 5.7 Efficiency

效率成本评估用于解释 Agentic RAG 的额外代价是否合理。

| Metric | Meaning |
| --- | --- |
| Mean latency / P95 latency | 端到端响应时间 |
| Mean LLM calls | 平均模型调用次数 |
| Mean retrieval calls | 平均检索调用次数 |
| Input / output / total tokens | token 成本 |

本节应结合质量结果解释 trade-off：如果 Agentic RAG 带来更高 faithfulness、response control 或 workflow control，但 token 和 latency 明显升高，需要说明额外成本主要来自 query rewrite、reflection 或 answer revision。

## 5.8 Summary

本章最终应避免简单宣称某一个系统“整体最好”。更合理的结论结构是：

- Retrieval-only 说明检索组件是否能在前 3 或前 5 命中正确 GOV.UK sources；
- Fee accuracy 单独检验高精度费用事实；
- RAGAS grounding 说明有检索上下文时答案是否 faithful、relevant；
- Response control 说明系统是否能安全澄清、拒答或避免 unsupported advice；
- Agentic workflow diagnosis 解释 Agentic RAG 的 query rewrite、evidence handoff、reflection 和 finalization 是否发挥作用；
- Robustness 与 efficiency 说明稳定性和成本 trade-off。

因此，论文中的核心论证应是分维度比较：Dense Vector 和 Hybrid baselines 代表强检索型 RAG，Agentic RAG 的价值主要体现在更可控的工作流、faithfulness、response control、fee/edge-case handling 和可诊断性，而不是在所有自动指标上都必须最高。
