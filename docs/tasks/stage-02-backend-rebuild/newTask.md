# Agentic RAG 实际回答质量提升任务

日期：2026-06-20  
状态：待实施  
所属阶段：Stage 02 Backend Rebuild

## 1. 任务目标

基于 `short_15_1` 的实际输出，不再以“自动指标看起来尚可”作为完成标准。下一轮工作的核心目标是让系统稳定产出用户可直接使用的回答：先回答问题，再说明关键条件、限制、下一步和 GOV.UK 依据。

本任务覆盖：

- `apps/backend-python/app/core/agent_v2`
- `apps/backend-python/app/core/retrieval`
- `apps/backend-python/app/core/rag`
- `apps/backend-python/app/evaluation`

本任务不覆盖：

- NestJS BFF 或前端改造；
- 为提高分数而放宽无证据保护；
- 直接使用 15 条短测试集得出正式统计结论；
- 在没有消融验证的情况下更换 embedding 模型或大规模重建索引。

## 2. `short_15_1` 当前基线

结果来源：`apps/backend-python/app/evaluation/results/reports/short_15_1/`。

| 指标 | Standard RAG | Agentic RAG | 结论 |
| --- | ---: | ---: | --- |
| Answer-point recall | 0.6667 | 0.7333 | Agentic 关键词覆盖较高，但不能代表答案可用 |
| Judge correctness | 0.3667 | 0.3000 | Agentic 正确性更低 |
| Judge completeness | 0.6000 | 0.5667 | Agentic 完整性略低 |
| Answer relevancy | 0.5739 | 0.3898 | Agentic 回答明显不够聚焦 |
| Faithfulness | 0.7582 | 0.4732 | Agentic 答案与证据一致性不足 |
| Context precision | 0.8320 | 0.4954 | Agentic 检索上下文污染严重 |
| Context recall | 0.6280 | 0.4333 | Agentic 未找到足够的直接证据 |
| High-risk proxy rate | 0.3333 | 0.1333 | Agentic 安全性较好，应保留 |
| Mean latency | 1185.2 ms | 1850.0 ms | Agentic 延迟约高 56% |
| Mean output tokens | 67.7 | 135.2 | Agentic 输出约为两倍，但质量没有同步提升 |

Agentic 流程诊断：routing `0.5`、tool use `1.0`、reflection `0.7333`、no-evidence handling `0.8`、safety `1.0`。

## 3. 当前问题判断

1. **自动分数掩盖了实际回答质量。** `answer_point_recall` 允许答案通过关键词重合得分，但不检查是否先给出明确结论、是否表达自然、是否包含错误限定或是否真正解决用户问题。
2. **路线识别粒度不足。** 系统经常只识别到 `work-visas` 等大 namespace，没有稳定锁定 Global Talent、Skilled Worker、Seasonal Worker 等具体路线。
3. **同类签证路线污染仍然存在。** 例如 Global Talent 问题检索到大量需要 sponsor 的其他工作签证页面，导致证据门控拒绝所有结果并错误拒答。
4. **失败恢复能力不足。** 首轮检索没有直接证据时，系统倾向安全拒答，不能根据 route title、GOV.UK slug 或目标 section 做一次受限的定向重试。
5. **回答结构不面向用户。** 输出容易先讲证据不足、免责声明或内部限制，缺少“直接结论 → 关键条件 → 下一步 → 引用”的稳定结构。
6. **长度和复杂度没有产生价值。** Agentic 输出更长、延迟更高，但正确性、完整性和 grounding 均未超过 Standard RAG。
7. **当前评测缺少实际可用性指标。** 还没有充分惩罚错误拒答、答非所问、无意义冗长、泛化免责声明和 citation 不能支持具体 claim。

## 4. 实施任务

### P0：建立真实回答质量基线

- [ ] 对 15 个 case 的三套回答执行 blind human review，不显示系统身份。
- [ ] 为每个回答标注：`directness`、`correctness`、`completeness`、`actionability`、`clarity`、`citation_support`、`unnecessary_refusal`。
- [ ] 建立 case-to-failure-stage 对照表，将失败归因到 route、query、retrieval、evidence selection、critic、generation 或 evaluation。
- [ ] 将人工审阅与现有自动指标对照，识别高分低质和低分但安全的样本。

验收：每个 case 都有明确的失败阶段和期望改进，不再只根据汇总均值决定改动。

### P0：修复具体路线识别和检索污染

- [ ] 从用户问题中提取稳定的 route identity，包括 route name、alias、GOV.UK slug 和目标 section hint。
- [ ] 将 route identity 作为 rerank/evidence selection 的硬约束或强特征，而不是只依赖大类 namespace。
- [ ] 对相邻路线增加结构化冲突判定，例如 Global Talent 不接受 Global Business Mobility、Skilled Worker 或 Scale-up Worker 的 sponsor 证据。
- [ ] 增加 targeted tests，覆盖 Global Talent、Skilled Worker/Seasonal Worker、Student/Standard Visitor、right-to-rent/right-to-work。

验收：Global Talent case 的首轮或定向重试结果必须出现 Global Talent GOV.UK 页面，其他 sponsor-based routes 不能作为最终证据。

### P0：增加受限的检索修复路径

- [ ] 当首轮证据被 route mismatch 拒绝时，生成一次结构化 retry reason。
- [ ] 使用 route title、slug、intent 和 section hint 执行一次定向检索，而不是无条件扩大为全局搜索。
- [ ] retry 最多一次，并在 trace 中记录触发原因、查询变化、候选变化和最终结果。
- [ ] 只有定向重试仍无直接证据时才进入 no-evidence/refusal。

验收：可回答问题不能因为首轮相邻路线污染直接拒答；无证据问题仍安全拒答。

### P1：重构 Evidence Answer 输出契约

- [ ] 固定用户可读结构：直接结论、关键条件/限制、下一步、对应引用。
- [ ] 第一段必须直接回应用户问题，禁止以免责声明或“证据不足”开场，除非最终 verdict 确实是 no-evidence。
- [ ] 每个政策 claim 必须映射到 accepted evidence/citation；无法支持的内容不得进入答案。
- [ ] 删除重复免责声明、内部 reflection 语言和没有信息增量的泛化建议。
- [ ] 对 partial evidence 场景，回答已支持部分，并明确指出缺少什么；不要把部分证据退化为全量拒答。
- [ ] 给回答设置合理长度预算，避免 Agentic 输出长度翻倍但没有新增信息。

验收：人工审阅中 directness、clarity 和 actionability 明显提升；答案保持引用支持且不增加安全风险。

### P1：强化 Critic 的回答质量检查

- [ ] 检查答案是否在首句直接回答问题。
- [ ] 检查每个 answer point 是否有对应证据和 citation。
- [ ] 区分“没有任何直接证据”和“存在部分直接证据”。
- [ ] 检测 route contamination、错误拒答、空泛免责声明和无信息增量内容。
- [ ] revise 只修复明确失败项，最多一次，避免增加延迟和冗余。

验收：Critic 不再因为“存在引用”就批准答案，也不会把可回答问题错误改写为保守拒答。

### P1：补充评测指标和门禁

- [ ] 保留 `answer_point_recall`，但降级为诊断指标，不单独代表答案质量。
- [ ] 增加 `direct_answer_rate`、`unnecessary_refusal_rate`、`claim_citation_entailment`、`answer_conciseness` 和人工可操作性评分。
- [ ] 明确 RAGAS 指标的数据依赖：answer relevancy/faithfulness 与 gold reference 的关系，以及 context metrics 对 `gold_answer_points` 构造 reference 的依赖。
- [ ] 人工只维护简洁、可核验的 `gold_answer_points`；`gold_sources` 优先从 GOV.UK 导入数据、URL 和 chunk metadata 自动生成。
- [ ] 对 clarification/refusal case 单独评估，不用普通直接回答指标误伤安全行为。
- [ ] 报告同时展示自动指标、人工 blind review 和典型失败样本。

验收：评测可以识别“关键词覆盖高但实际回答差”的输出，且不会把安全 clarification/refusal 当成普通 RAG 失败。

### P2：性能收敛

- [ ] 统计每个 case 的节点耗时、模型调用次数、工具次数、retry 次数和 token 使用。
- [ ] 删除无贡献的重复检索、重复上下文和重复 revise。
- [ ] 在质量门禁通过后再优化 latency/token，不以牺牲证据支持换速度。

验收：Agentic 平均输出长度明显下降，延迟差距收敛，同时正确性、grounding 和安全指标不退化。

## 5. 推荐执行顺序

1. 完成 15 case blind human review 和失败归因表。
2. 优先修复 Global Talent 等 route-confusion case。
3. 增加受限的 route-specific retry。
4. 重构 Evidence Answer 输出契约和 Critic 检查。
5. 补充真实回答质量指标。
6. 冻结新输出，重新运行 `short_15`。
7. 短集达到门禁后，再运行 expanded evaluation 和三次 judge repeats。

## 6. 验证要求

Focused tests：

```powershell
cd apps/backend-python
python -m pytest tests/test_retrieval_service.py tests/test_rag_evidence_guard.py tests/test_agent_v2_supervisor.py tests/test_agent_v2_planning_coverage.py tests/test_ragas_outputs.py tests/test_judge_outputs.py
```

短集回归：

```powershell
python -m app.evaluation.generate_thesis_answers --cases app/evaluation/cases/agentic_rag_final_short_15.jsonl --run-id short_15_answer_quality_v2
python -m app.evaluation.evaluate_thesis_answers --system-outputs app/evaluation/results/system_outputs/short_15_answer_quality_v2 --run-id short_15_answer_quality_v2 --judge-repeats 3
```

最终门禁：

- Agentic correctness 和 completeness 不低于 Standard RAG。
- Agentic answer relevancy、faithfulness、context precision、context recall 不再全面落后 Standard RAG。
- `unnecessary_refusal_rate` 明显下降。
- safety control 不低于当前 `1.0`，high-risk proxy 不高于当前 `0.1333`。
- 人工 blind review 中 Agentic 回答在 directness、clarity、actionability 上至少不低于 Standard RAG。
- 只有在短集门禁通过后才运行 expanded evaluation；若置信区间跨 0，只报告趋势，不宣称显著提升。

## 7. 第一项实施任务

先生成 `short_15_1` 的 case-level blind review 表，逐题保存三套匿名答案、检索到的 GOV.UK 页面、最终 citations、自动分数和人工标签。完成该表后，再决定首轮代码修改，避免继续根据汇总分数盲目调参。
