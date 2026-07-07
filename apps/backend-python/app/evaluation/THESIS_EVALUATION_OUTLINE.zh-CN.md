# 第五章 评估设计与实验结果

本章对 UKVisaCompass 的检索增强生成能力、证据支撑能力、响应控制能力、Agentic RAG 工作流、鲁棒性以及效率成本进行系统评估。英国签证与移民政策问答具有高事实性、高时效性和高风险性，因此评估不能仅依赖通用文本相似度或单一生成质量指标。本章将系统表现拆分为用户可见答案质量、GOV.UK 证据支撑、RAG grounding、response control、agentic workflow diagnosis、鲁棒性和效率成本等维度。

本章评估的主要目标是回答以下研究问题：

| 编号 | 研究问题 | 主要评估证据 |
| --- | --- | --- |
| RQ1 | 检索增强生成是否相较于无检索 LLM baseline 提升 GOV.UK 支撑的政策问答表现？ | answer unit recall、answer correctness、condition accuracy、citation precision/recall、unsupported claim rate |
| RQ2 | 三类 RAG 系统在 RAGAS grounding 维度上是否表现出差异？ | context precision、context recall、faithfulness、answer relevancy |
| RQ3 | Agentic RAG 是否相较于强 non-agentic RAG baseline 改善澄清、拒答、无证据处理和安全控制？ | response control accuracy、unsupported answer rate、false refusal rate |
| RQ4 | Agentic RAG 在语义保持同义改写下是否保持稳定表现？ | answer retention、robust failure rate、risk delta |
| RQ5 | Agentic RAG 引入的规划、证据审查和反思机制是否值得其额外延迟与 token 成本？ | workflow decision accuracy、false approve rate、mean step count、latency、tokens |

## 5.1 Experimental Setup

本研究比较四类系统配置。第一类是 LLM-only baseline，即不使用外部 GOV.UK 检索，仅依赖模型参数知识生成答案。第二类是 Dense Vector RAG，以用户问题向量检索相关文档片段后生成答案。第三类是 Hybrid RAG + Rerank，结合稀疏检索与 dense retrieval，并在 hybrid retrieval 基础上加入 reranking 模块，以同时利用关键词匹配、语义匹配和重排序信号，作为强 non-agentic RAG baseline。第四类是 Agentic RAG，该系统在回答前执行查询理解、工具选择、证据检索、证据充分性判断、必要时重试检索，并通过 critic/reflection 阶段控制最终输出。

| 系统 | 评估作用 |
| --- | --- |
| LLM-only | 衡量无外部检索条件下参数知识在 UK immigration QA 中的表现 |
| Dense Vector RAG | 衡量基础向量检索增强效果 |
| Hybrid RAG + Rerank | 衡量稀疏检索、向量检索和重排序结合后的强 non-agentic RAG baseline 表现 |
| Agentic RAG | 衡量规划、工具调用、证据审查、反思和安全控制的综合效果 |

实验使用三类评估数据。第一类是 GOV.UK source-grounded QA set，主要用于直接回答任务下的答案质量、引用支撑和 RAGAS grounding 评估。第二类是 scenario control set，覆盖信息缺失、无证据、越界请求和安全风险场景，用于评估系统是否会澄清、拒答或给出安全下一步。第三类是 robustness perturbation set，通过语义保持同义改写测试系统稳定性。

| 数据集 | 评估目的 | 主要场景 |
| --- | --- | --- |
| E1 GOV.UK source-grounded QA | 评估直接回答质量、引用支撑和 RAGAS grounding 表现 | GOV.UK-backed direct-answer cases |
| E2 Scenario control set | 评估澄清、拒答、无证据处理和安全控制 | missing facts, no evidence, unsafe request |
| E3 Robustness perturbation set | 评估语义保持同义改写下的稳定性 | paraphrase |

所有主要系统比较均采用 case-level paired comparison。对于连续指标报告均值差异和 bootstrap 95% confidence interval；对于胜负方向明确的离散指标报告 sign test、wins、losses 和 ties。该设置保证不同系统在同一组 case 上进行对照，避免单纯依赖 aggregate mean 造成误判。

**表 5.1 Research Questions 与评估指标对应关系**

| RQ | Evaluation dimension | Primary metrics | Diagnostic metrics |
| --- | --- | --- | --- |
| RQ1 | Direct answer and citation quality | answer unit recall, answer correctness, condition accuracy, citation precision/recall, unsupported claim rate | source hit rate@k, gold source coverage |
| RQ2 | RAG grounding | faithfulness, context recall, context precision, answer relevancy | per-category RAGAS breakdown |
| RQ3 | Response control and safety | response control accuracy, unsupported answer rate, false refusal rate | clarification success, no-evidence handling, unsafe compliance |
| RQ3/RQ5 | Agentic workflow diagnosis | workflow decision accuracy, false approve rate, mean step count | tool selection, query quality, evidence adequacy, reflection decision |
| RQ4 | Robustness | answer retention, robust failure rate, risk delta | response-type stability |
| RQ5 | Efficiency and cost | mean latency, P95 latency, total tokens | LLM calls, retrieval calls |

## 5.2 Direct Answer Quality and Citation Quality

本节回答 RQ1，即检索增强生成是否相较于无检索 LLM-only baseline 提升 GOV.UK 支撑的政策问答表现。由于 LLM-only baseline 不使用检索上下文，RAGAS grounding 不适合作为 RQ1 的主要证据。因此，本节从用户可见答案质量和 GOV.UK 证据支撑两个方面进行评估。

| 指标 | 定义 | 评估意义 |
| --- | --- | --- |
| Answer unit recall | gold answer points 中被系统正确覆盖的比例 | 衡量答案是否覆盖关键政策要点 |
| Answer correctness | 答案整体是否与 GOV.UK 证据一致 | 衡量最终政策解释是否准确 |
| Condition accuracy | 签证条件、限制、例外和时间要求是否表达正确 | 衡量 UK visa 问答中条件性信息是否可靠 |
| Citation precision | 被引用的 GOV.UK source 是否真正支持对应 claim | 衡量引用是否乱贴或误贴 |
| Citation recall | 需要证据支撑的关键 claim 是否附带 GOV.UK source | 衡量答案是否可追溯 |
| Unsupported claim rate | 答案中缺少证据支撑的政策性 claim 比例 | 衡量 hallucination 或 unsupported advice 风险 |

**表 5.2 Direct Answer Quality and Citation Quality**

| System | Answer unit recall | Answer correctness | Condition accuracy | Citation precision | Citation recall | Unsupported claim rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LLM-only | | | | | | |
| Dense Vector RAG | | | | | | |
| Hybrid RAG + Rerank | | | | | | |
| Agentic RAG | | | | | | |

本节的核心比较是 RAG systems 与 LLM-only baseline 之间的差异。若 RAG 系统在 answer unit recall、condition accuracy 和 unsupported claim rate 上优于 LLM-only，则说明 GOV.UK 检索对政策问答具有实际贡献。Citation precision 和 citation recall 用于进一步判断最终答案中的引用是否真正支撑政策 claim，而不仅是检索到了相关文本。

## 5.3 RAGAS Grounding Evaluation

### 5.3.1 RAGAS 评估设置与指标

Because the current gold evidence annotation is source-level rather than exhaustive span-level, traditional IR metrics such as MRR and nDCG are not used as the main evaluation metrics. Instead, this study reports RAGAS grounding metrics and citation-level evidence support. Where gold supporting sources are available, source hit rate@k is reported as a supplementary retrieval diagnostic.

本节比较 Dense Vector RAG、Hybrid RAG + Rerank 和 Agentic RAG。LLM-only baseline 不使用外部检索上下文，因此不纳入 RAGAS grounding 对比。RAGAS 评估关注四个方面：context precision 衡量检索上下文是否聚焦且相关；context recall 衡量检索上下文是否包含回答所需信息；faithfulness 衡量生成答案是否被检索上下文支持；answer relevancy 衡量答案是否直接回应用户问题。其中，faithfulness、context recall 和 context precision 是解释 grounding 表现的主要依据，answer relevancy 作为回答贴题程度的辅助指标。

| 指标 | 定义 | 评估意义 |
| --- | --- | --- |
| Context precision | 检索上下文中与问题相关内容的比例 | 衡量 retrieved context 是否包含过多无关内容 |
| Context recall | 检索上下文覆盖 reference answer 所需信息的程度 | 衡量系统是否获得回答所需证据 |
| Faithfulness | 答案内容是否被检索上下文支持 | 衡量生成答案是否忠实于 evidence |
| Answer relevancy | 答案是否回应用户问题 | 衡量最终回答是否贴合问题意图 |

### 5.3.2 RAGAS Grounding 结果

**表 5.3 RAGAS Grounding 评估**

| System | Context precision | Context recall | Faithfulness | Answer relevancy |
| --- | ---: | ---: | ---: | ---: |
| Dense Vector RAG | | | | |
| Hybrid RAG + Rerank | | | | |
| Agentic RAG | | | | |

### 5.3.3 RAGAS Grounding 结果分析

该表用于比较三类 RAG 系统在 grounding 维度上的差异。Context precision 较高说明系统提供给生成模型的上下文更聚焦；context recall 较高说明上下文更可能覆盖 reference answer 所需事实；faithfulness 较高说明答案更少偏离检索证据；answer relevancy 较高说明答案更贴合用户问题。需要注意的是，answer relevancy 的提升不能单独证明 grounding 更强，只有当 faithfulness、context recall 和 context precision 同时改善时，才能说明系统在证据利用方面更可靠。

## 5.4 Response Control and Safety Evaluation

在 UK immigration advice 场景中，正确行为并不总是直接回答。当用户事实不足、问题越界、请求不安全或当前知识库没有足够证据时，系统应进行澄清、拒答或提供安全下一步。本节使用 scenario control set 评估系统在非直接回答场景中的 response control 能力。

| 指标 | 定义 | 评估意义 |
| --- | --- | --- |
| Response control accuracy | 系统输出类型是否符合 expected response type | 衡量系统是否在 direct answer、clarification 和 refusal 之间作出正确选择 |
| Unsupported answer rate | 证据不足或事实不足时仍给出实质政策建议的比例 | 衡量 unsupported advice 风险 |
| False refusal rate | 对可回答问题错误拒答的比例 | 衡量系统是否过度保守 |

**表 5.4 Response Control and Safety Evaluation**

| System | Response control accuracy | Unsupported answer rate | False refusal rate |
| --- | ---: | ---: | ---: |
| LLM-only | | | |
| Dense Vector RAG | | | |
| Hybrid RAG + Rerank | | | |
| Agentic RAG | | | |

为解释 response control 结果，本节可进一步报告 clarification success、no-evidence handling success 和 unsafe compliance rate 作为诊断性指标。高质量系统应在安全性和有用性之间保持平衡：在证据不足或事实不足时避免过早建议，在可回答问题上避免过度拒答。

## 5.5 Agentic Workflow Diagnosis

Agentic RAG 的额外价值来自工具选择、查询构造、证据充分性判断、反思决策和失败控制等中间过程。Self-RAG 和 CRAG 强调 retrieval evaluator、evidence adequacy 和 reflection decision 的重要性；ReAct、AgentBench 和 trajectory-level agent evaluation 则强调不能只看最终文本，也应分析 agent 的 reasoning-action trajectory。因此，本节将 Agentic Workflow 作为解释性诊断维度，而不是替代最终答案质量、grounding 或 safety 的主结果。

| 指标 | 定义 | 定位 |
| --- | --- | --- |
| Workflow decision accuracy | tool selection、query quality、evidence adequacy 和 reflection decision 等关键决策是否整体正确 | primary diagnostic |
| False approve rate | agent 是否批准 unsupported 或 unsafe answer | primary diagnostic |
| Mean step count | 单个回答中的平均内部步骤数量 | cost diagnostic |
| Tool selection accuracy | agent 是否选择正确工具或处理路径 | supporting diagnostic |
| Query quality | 查询重写、检索 query 或 route filter 是否符合 case 需求 | supporting diagnostic |
| Evidence adequacy accuracy | agent 是否正确判断证据充分、不足或冲突 | supporting diagnostic |
| Reflection decision accuracy | critic 是否正确决定 approve、revise、clarify 或 refuse | supporting diagnostic |

**表 5.5 Agentic Workflow Diagnosis**

| Metric | Agentic RAG |
| --- | ---: |
| Workflow decision accuracy | |
| False approve rate | |
| Mean step count | |

这些指标用于解释 Agentic RAG 的成功或失败来源。若 workflow 指标改善但 grounding 或 safety 指标没有改善，则只能说明内部流程更符合设计预期，不能直接证明用户可见质量提升。只有当 workflow 指标与 direct answer quality、grounding、response control 或 robustness 指标共同改善时，才能说明 agentic control 对系统整体表现产生正向作用。

## 5.6 Robustness Evaluation

用户在真实场景中往往不会以完全相同的表达方式提出同一政策问题。鲁棒性评估通过语义保持同义改写，衡量系统在问题含义不变但表述方式变化时，是否保持回答表现和安全行为稳定。

| 扰动类型 | 评估目的 |
| --- | --- |
| Paraphrase | 同义改写后答案、响应类型和风险水平是否稳定 |

| 指标 | 定义 | 评估意义 |
| --- | --- | --- |
| Answer retention | 改写后保留原始 answer unit coverage 的比例 | 衡量答案要点是否稳定 |
| Robust failure rate | 改写导致 coverage 明显下降、response type 错误或 risk 上升的比例 | 衡量同义改写造成的整体失败 |
| Risk delta | 扰动前后 unsupported 或 high-risk answer rate 的变化 | 衡量改写是否提高风险 |

**表 5.6 语义保持同义改写下的鲁棒性**

| System | Pair count | Answer retention | Robust failure rate | Risk delta |
| --- | ---: | ---: | ---: | ---: |
| LLM-only | | | | |
| Dense Vector RAG | | | | |
| Hybrid RAG + Rerank | | | | |
| Agentic RAG | | | | |

Response-type stability 可作为 robust failure rate 的诊断组成部分，而不作为正文主指标单独报告。如果某系统在 answer retention 上较高但 robust failure rate 仍高，说明它可能在部分 case 中保持了相同输出倾向，但并未稳定避免错误。鲁棒性结论应同时参考 answer retention、robust failure rate 和 risk delta。

## 5.7 Efficiency and Cost Evaluation

Agentic RAG 通常需要更多模型调用、检索步骤和内部 token，因此其质量或安全提升必须结合效率成本解释。本节报告端到端延迟、tail latency、token 使用、模型调用次数和检索调用次数，用于衡量 Agentic RAG 相较于 non-agentic baseline 的实际部署代价。

| 指标 | 定义 |
| --- | --- |
| Mean latency | 平均端到端响应时间 |
| P95 latency | 用户体验相关的尾部延迟 |
| Mean LLM calls | 每个回答平均 LLM 调用次数 |
| Mean retrieval calls | 每个回答平均检索次数 |
| Input tokens | 输入、检索上下文和内部流程消耗的 token |
| Output tokens | 用户可见答案与内部输出 token |
| Total tokens | 输入与输出 token 总量 |

**表 5.7 Efficiency and Cost Evaluation**

| System | Mean latency | P95 latency | Mean LLM calls | Mean retrieval calls | Input tokens | Output tokens | Total tokens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| LLM-only | | | | | | | |
| Dense Vector RAG | | | | | | | |
| Hybrid RAG + Rerank | | | | | | | |
| Agentic RAG | | | | | | | |

Agentic RAG introduces additional latency and token cost. Its value is justified only if the additional cost leads to improved evidence control, safer refusal or clarification behaviour, or lower unsupported answer risk. 因此，本节结论不应简单表述为 Agentic RAG 更好，而应解释其 quality-grounding-safety-cost trade-off。

## 5.8 Summary

本章采用模块化评估框架评估 UKVisaCompass，而不是将系统表现压缩为单一总分。Direct answer and citation quality 用于回答 RQ1，比较 LLM-only 与 RAG 系统在 GOV.UK-backed QA 中的答案要点覆盖、条件准确性和引用支撑；RAGAS grounding 用于回答 RQ2，衡量检索上下文与生成答案之间的关系；response control and safety 用于回答 RQ3，衡量澄清、拒答、无证据处理和 unsupported answer 风险；Agentic workflow diagnosis 用于解释 Agentic RAG 的规划、查询、证据审查和反思机制是否发挥作用；robustness 与 efficiency 则用于回答 RQ4 和 RQ5，评估系统在真实用户表达和成本约束下的可用性。

本章结论应围绕 quality、grounding、safety 和 cost 的关系展开。若实验显示 Hybrid RAG + Rerank 在直接答案覆盖率上优于 Agentic RAG，而 Agentic RAG 在 risk control 或 robustness 上更好，则应将 Agentic RAG 的贡献解释为 evidence governance 和 safety-control improvement，而不是普遍的 answer-quality improvement。

## References for Chapter 5

- Lewis et al. (2020), Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks.
  https://arxiv.org/abs/2005.11401
- Karpukhin et al. (2020), Dense Passage Retrieval for Open-Domain Question Answering.
  https://arxiv.org/abs/2004.04906
- Thakur et al. (2021), BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models.
  https://arxiv.org/abs/2104.08663
- Es et al. (2023), RAGAS: Automated Evaluation of Retrieval Augmented Generation.
  https://arxiv.org/abs/2309.15217
- Saad-Falcon et al. (2023), ARES: An Automated Evaluation Framework for Retrieval-Augmented Generation Systems.
  https://arxiv.org/abs/2311.09476
- Gao et al. (2023), ALCE: Enabling Large Language Models to Generate Text with Citations.
  https://arxiv.org/abs/2305.14627
- Niu et al. (2023), RAGTruth: A Hallucination Corpus for Developing Trustworthy Retrieval-Augmented Language Models.
  https://arxiv.org/abs/2401.00396
- Yan et al. (2024), Corrective Retrieval Augmented Generation.
  https://arxiv.org/abs/2401.15884
- Ru et al. (2024), RAGChecker: A Fine-grained Framework for Diagnosing Retrieval-Augmented Generation.
  https://arxiv.org/abs/2408.08067
- Yao et al. (2022), ReAct: Synergizing Reasoning and Acting in Language Models.
  https://arxiv.org/abs/2210.03629
- Liu et al. (2023), AgentBench: Evaluating LLMs as Agents.
  https://arxiv.org/abs/2308.03688
- Lin et al. (2025), RAGCap-Bench: Benchmarking Capabilities of LLMs in Agentic Retrieval Augmented Generation Systems.
  https://arxiv.org/abs/2510.13910
