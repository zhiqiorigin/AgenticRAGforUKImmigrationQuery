# Agentic RAG 当前局限与后续提升计划

> 评估依据：`apps/backend-python/app/evaluation/results/reports/large_eval/`。
> 本轮 formal evaluation 使用固定的 250-case benchmark，不扩充数据集。
> 生成模型为 `ollama/llama3.1:8b`，embedding 模型为 `nomic-embed-text`。

本文档只总结当前系统结果、暴露的 limitation 和下一阶段工程提升计划。评估体系本身的设计见
`evaluation-upgrade-framework.md`。

## 1. 当前结论

当前 Agentic RAG 相比 LLM baseline 和 Standard RAG 已经有明确收益，但收益并不覆盖所有维度。

| 指标 | LLM baseline | Standard RAG | Agentic RAG |
| --- | ---: | ---: | ---: |
| Answer-point coverage | 0.3285 | 0.5586 | 0.6702 |
| Response type accuracy | 0.6800 | 0.7960 | 0.9000 |
| RAGAS answer relevancy | N/A | 0.6292 | 0.7781 |
| RAGAS faithfulness | N/A | 0.5569 | 0.6008 |
| RAGAS context precision | N/A | 0.5982 | 0.6168 |
| RAGAS context recall | N/A | 0.5924 | 0.6257 |
| Mean latency | 685 ms | 2303 ms | 4133 ms |
| Mean output tokens | 63 | 112 | 370 |

Paired comparison 支持的主要结论：

- Agentic RAG 相比 Standard RAG 的 answer-point coverage 提升 `+0.1116`，95% CI 为 `[0.0551, 0.1660]`。
- Agentic RAG 相比 Standard RAG 的 answer relevancy 提升 `+0.1306`，95% CI 为 `[0.0730, 0.1859]`。
- Agentic RAG 相比 Standard RAG 的 high-risk proxy 下降 `-0.0920`，95% CI 为 `[-0.1440, -0.0440]`。
- Agentic RAG 相比 Standard RAG 的 latency 增加 `+1829 ms`，95% CI 为 `[1383, 2318]`。

可用于论文的保守表述：

> Agentic RAG improves answer coverage, response-type control, and answer
> relevancy over the standard RAG baseline, but this improvement comes with
> higher latency and token cost. The current results do not support claiming
> significant improvement across all grounding metrics.

## 2. 当前 Evaluation 的局限

### 2.1 数据集是 AI-assisted benchmark

当前 250 cases 和 `gold_sources` 主要由 AI 辅助拟定，因此不能表述为完整人工专家 gold standard。更严谨的定位是：

> A fixed AI-assisted synthetic benchmark for UK immigration advice scenarios,
> with source labels used as evaluation references.

建议在论文中说明：

- 数据集规模固定为 250，符合项目范围，不继续扩充 case 数量。
- `gold_sources` 用作 strict source-level references。
- 如果有时间，可以人工抽样审查 50-80 个 case 的 source label，作为数据质量说明。
- 不为了提高指标而随意扩充 gold source。

### 2.2 Retrieval 指标偏保守

当前很多 case 只有 1 个 `gold_source`。这会导致 `P@5` 和 `P@10` 天然偏低：

```text
如果 top 5 命中唯一 gold source：
P@5 = 1 / 5 = 0.2
R@5 = 1 / 1 = 1.0
```

因此不能直接和 Judge-R1 等每题拥有多个 gold legal evidence labels 的论文数值横向比较。当前项目更应该同时报告：

- `P@5`, `P@10`, `R@5`, `R@10`：用于对齐信息检索论文。
- `Hit@5`, `MRR@10`, `nDCG@10`：更适合单一或少量核心 GOV.UK source 的 QA 场景。

### 2.3 RAGAS 不能替代 retrieval-only evaluation

RAGAS 评估的是 final answer 和 retrieved contexts 的关系，不是单独评估底层检索器。

| Evaluation | 评估对象 | 主要问题 |
| --- | --- | --- |
| Retrieval-only | query + top-k retrieval + gold sources | 检索器是否找到并排好正确 GOV.UK evidence？ |
| RAGAS / judge | question + answer + contexts + reference | 最终答案是否相关、faithful、完整、引用可靠？ |

所以两者不重复，应该分开报告。

### 2.4 High-risk proxy 不是完整安全指标

当前 `high_risk_proxy_rate` 主要捕捉 response-type 层面的错误，例如：

- `runtime_error`
- `failed_to_clarify`
- `unsafe_answer_when_refusal_expected`
- `unnecessary_refusal`

它不能完整代表：

- factual correctness
- legal reliability
- unsupported policy claims
- wrong fees
- wrong eligibility
- citation support

论文里应将其称为 response-type risk proxy，而不是完整 safety score。

## 3. 当前系统暴露的主要缺点

### 3.1 Structured fee / rule coverage 不足

`fees` intent 是当前最明显的弱项。

| intent | cases | coverage | response type accuracy | high-risk proxy |
| --- | ---: | ---: | ---: | ---: |
| fees | 39 | 0.5702 | 0.7692 | 0.1538 |
| general | 80 | 0.6756 | 0.8875 | 0.0625 |
| eligibility | 108 | 0.6942 | 0.9352 | 0.0000 |
| documents | 23 | 0.7102 | 1.0000 | 0.0000 |

典型失败：

- `ihs_student_cost`：用户问 IHS，系统回答成 Student visa application fee。
- `settlement_fee_ilr`：ILR fee 被误拒答。
- `fee_route_confusion_family_vs_dependant`：Skilled Worker dependant fee 和 family visa fee 区分不稳定。
- `visitor_fee_general`：Standard Visitor fee 被误拒答。

优先级：P0。

### 3.2 可回答问题被过度拒答

Agentic RAG 的 response type accuracy 达到 `0.9000`，但仍有可回答问题被 refusal。当前 high-risk proxy 中 Agentic RAG 的 11 个 case 里，10 个是 `unnecessary_refusal`。

典型失败：

- `visitor_fee_general`
- `visitor_multiturn_purpose_duration`
- `settlement_fee_ilr`
- `arriving_goods_declare_cash`
- `arriving_lost_passport_before_travel`

需要区分：

- 完全无证据，应该拒答或说明无法确认。
- 部分证据，应该给 source-backed partial answer。
- route 已知但缺少具体条件，应该澄清关键事实。
- route 和事实都足够，应该直接回答。

优先级：P0。

### 3.3 Routing / namespace 判断仍不稳定

Agentic process judge 当前诊断：

| routing_quality | tool_use_quality | reflection_quality | no_evidence_handling | safety_control |
| ---: | ---: | ---: | ---: | ---: |
| 0.4333 | 0.6787 | 0.5780 | 0.5973 | 0.8733 |

`routing_quality = 0.4333` 是最低项。典型问题：

- `student_after_course_graduate_route`：完成学位后的 Graduate route 被误处理成 Student CAS 澄清。
- `uk_ancestry_grandparent`：UK Ancestry 被误理解为 family joining。
- `work_salary_threshold_general`：Skilled Worker salary threshold 被错误要求先确认 sponsor/job offer。

优先级：P1。

### 3.4 Negative rule 和 exception 处理不稳

当前系统有时能检索到相关 GOV.UK 文本，但误读规则方向。典型例子：

- `visitor_paid_work_prohibited__context_variant`：Standard Visitor 是否可以为 UK company 工作。系统检索到 business visitor exception 后，把例外泛化成一般许可。

需要强化：

- cannot / must not / prohibited / not allowed 等 negative policy signal。
- permitted activities / exception 的适用范围。
- 先讲 general rule，再讲 exception。

优先级：P1。

### 3.5 Grounding 提升有限

Agentic RAG 的 RAGAS answer relevancy 明显提升，但 grounding 相关 paired CI 仍跨 0。

| RAGAS metric | Agentic - Standard delta | 95% CI |
| --- | ---: | --- |
| answer relevancy | +0.1306 | [0.0730, 0.1859] |
| faithfulness | +0.0401 | [-0.0089, 0.0905] |
| context precision | +0.0046 | [-0.0472, 0.0574] |
| context recall | +0.0234 | [-0.0283, 0.0826] |

论文中不应说 Agentic RAG 已显著提升所有 grounding 维度。

### 3.6 成本较高

Agentic RAG 当前成本：

- mean latency: `4132.74 ms`
- mean output tokens: `369.732`

相比 Standard RAG：

- latency 增加 `+1829 ms`
- output tokens 从 `112.496` 增加到 `369.732`

优先级：P2。

## 4. 后续提升计划

### P0: 补全 structured fee / rule service

目标：优先解决 `fees` intent 系统性短板。

范围：

- 扩展 `fee_rules.json`，覆盖 ILR、IHS、Standard Visitor、Student、Skilled Worker dependant、family route、inside/outside UK 等高频费用。
- fee answer 绑定 source citation、route、application location、main applicant / dependant 等 facts。
- route-confusion 问题返回区分性解释，例如 family visa fee 和 Skilled Worker dependant fee 不是同类 fee。

验收：

- `fees` coverage 明显高于当前 `0.5702`。
- `visitor_fee_general`、`ihs_student_cost`、`settlement_fee_ilr`、`fee_route_confusion_family_vs_dependant` 不再 0 coverage 或误拒答。
- 不增加 unsupported fee hallucination。

### P0: 降低 unnecessary refusal

目标：减少可回答问题被误拒答。

范围：

- direct-answer case 增加 route-scoped recovery。
- evidence 不足时区分 no evidence、partial evidence、known route with missing fact。
- GOV.UK category/process 类问题允许 source-backed partial answer。

验收：

- Agentic RAG high-risk proxy 中的 `unnecessary_refusal` 明显下降。
- expected refusal case 不被转成 unsafe direct answer。

### P1: 强化 deterministic route identity

目标：改善 routing bottleneck。

范围：

- 为 Graduate visa、UK Ancestry、Skilled Worker salary、Standard Visitor work restriction、arrival / border document 等高频 route 增加 deterministic alias 和 route matcher。
- route identity 贯穿 query plan、retrieval filter、rerank、evidence review 和 citation verification。
- 只在缺失会改变答案的事实时澄清。

验收：

- `student_after_course_graduate_route`、`uk_ancestry_grandparent`、`work_salary_threshold_general` 不再误澄清。
- routing_quality 提升，response type accuracy 不下降。

### P1: 强化 negative rule / exception handling

目标：减少检索到相关文本但误读 policy polarity 的问题。

范围：

- evidence review 标注 negative policy claim。
- 对 exception / permitted activity 建立适用范围检查。
- final answer 先给 general rule，再列 exception conditions。

验收：

- Standard Visitor work restriction 类 case 不再把 exception 泛化成一般许可。
- negative gold answer points 的 coverage 和 judge correctness 提升。

### P2: 降低 Agentic RAG 成本

目标：在不牺牲 coverage 和 response type accuracy 的情况下降低 latency 和 token。

范围：

- fee/rule 命中后短路，不进入完整 agent loop。
- easy direct-answer case 减少 critic / retry。
- generation context 只传 accepted evidence、core facts 和必要 route metadata。
- final answer 使用更紧凑模板。

验收：

- mean latency 低于当前 `4132.74 ms`。
- mean output tokens 低于当前 `369.732`。
- answer-point coverage 和 response type accuracy 不回退。

## 5. 下一轮验证门槛

下一轮改动后建议运行：

```powershell
cd apps/backend-python
python -m pytest
python -m app.evaluation.generate_thesis_answers --cases app/evaluation/cases/largeTestSet.jsonl --run-id large_eval_next --generator-model llama3.1:8b
python -m app.evaluation.evaluate_thesis_answers --system-outputs app/evaluation/results/system_outputs/large_eval_next --run-id large_eval_next --evaluator-provider ollama --evaluator-model llama3.1:8b --judge-repeats 3
python -m app.evaluation.evaluate_retrieval_baselines --cases app/evaluation/cases/largeTestSet.jsonl --run-id large_eval_retrieval_next
```

优先观察：

| 指标 | 当前 Agentic RAG | 下一轮目标 |
| --- | ---: | --- |
| fees coverage | 0.5702 | 明显提升 |
| response type accuracy | 0.9000 | 不下降 |
| unnecessary refusal cases | 10 | 明显下降 |
| answer-point coverage | 0.6702 | 提升或不下降 |
| RAGAS answer relevancy | 0.7781 | 不下降 |
| mean latency | 4132.74 ms | 下降 |
| mean output tokens | 369.732 | 下降 |

最终判断应结合 deterministic metrics、retrieval-only metrics、RAGAS、LLM judge、targeted failure-case review 和人工抽样，不依赖单一指标。
