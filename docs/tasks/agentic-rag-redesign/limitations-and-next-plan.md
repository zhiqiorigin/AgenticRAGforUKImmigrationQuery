# Agentic RAG 当前不足与后续计划

> 评估依据：`results/reports/shortTestSet`，实际配置记录为 104 cases，2026-06-21。  
> 该目录使用 `middleTestSet.jsonl`、evaluation schema 2.1 和 diagnostic 模式。当前架构见 [architecture.md](./architecture.md)。

实施记录：已加入统一 Canonical Route Registry、route_id 约束的精确 GOV.UK 路线恢复，以及可区分 namespace、零候选、路线不匹配和 requirement 不支持的失败诊断。

## 1. 专家结论

当前 Agentic RAG 证明了“证据筛选可以提高上下文质量”，但没有证明“完整 Agent 流程优于 Standard RAG”。

| 指标 | Standard RAG | Agentic RAG | 判断 |
| --- | ---: | ---: | --- |
| Answer-point recall | 0.5881 | 0.5016 | Agentic 较低 0.0865 |
| Judge correctness | 0.2476 | 0.1683 | Agentic 显著较低 |
| Judge completeness | 0.4231 | 0.3293 | Agentic 较低 |
| Answer relevancy | 0.6162 | 0.6982 | Agentic 更高 |
| Faithfulness | 0.4978 | 0.5638 | Agentic 更高 |
| Context precision | 0.5104 | 0.5603 | Agentic 更高 |
| Context recall | 0.6124 | 0.6634 | Agentic 更高 |
| 平均延迟 | 2140 ms | 2998 ms | Agentic 更慢 |
| 平均输出 | 103 tokens | 230 tokens | Agentic 更长 |

这说明当前系统的核心矛盾是：证据一旦通过，相关性和忠实度较好；但过多可回答问题在检索、Evidence Gate 或 Critic 阶段被提前终止，已放行的答案也经常没有覆盖完整要点。

因此不增加 Agent，也不优先改 prompt。主升级路径应是：

```text
检索可达性与 route identity
  -> Evidence 对 requirement 的直接支持
  -> Scope / Action 互斥决策
  -> Requirement / Claim / Citation 闭环
  -> 最小模型上下文与效率
```

## 2. 104 条结果暴露的主要问题

### 2.1 Response type 只有 0.6442

期望类型：93 个 direct answer、6 个 clarification、5 个 refusal。实际输出：65 个 direct answer、12 个 clarification、27 个 refusal。

37 个类型错误的分布：

| 错误 | 数量 | 主要阶段 |
| --- | ---: | --- |
| direct -> refusal | 26 | 19 个 no-evidence，7 个 Critic unsupported |
| direct -> clarification | 6 | missing-fact / Evidence Gate |
| refusal -> direct | 3 | scope / safety 未阻断 |
| refusal -> clarification | 1 | scope 被误判成信息不足 |
| clarification -> direct | 1 | required facts 未阻断 |

结论：Response type 不是单一分类器问题。最主要原因是检索和证据终止策略，其次才是 scope、safety 和 missing facts。

### 2.2 可回答问题被过度终止

93 个应直接回答的问题中：

- 25 个 retrieval count 为 0；
- 19 个最终在 `evidence_gate:no_evidence` 被错误拒答；
- 7 个在 `reflection:unsupported` 被拒答；
- 6 个被错误转成 clarification。

这是 Agentic RAG recall 低于 Standard RAG 的主要原因。继续收紧 Evidence Gate 会进一步降低回答率；直接恢复无约束 global fallback 又会增加跨路线污染。需要 route-scoped recovery，而不是简单放宽或收紧阈值。

### 2.3 Requirement coverage 没有真正控制 approve

在 46 个“应直接回答且 Critic approve”的答案中：

- 24 个 answer-point recall 小于 1；
- 3 个 recall 为 0；
- approve 组平均 recall 为 0.7500。

另有 15 个 direct answer 以 partial 返回，其中 10 个 recall 小于 1。

这不能证明全部错误都发生在 Critic，因为 gold answer points 与内部 answer requirements 不是同一套定义；但可以确定当前 requirement 定义、EvidencePack 覆盖、生成 claim 和最终检查之间没有形成可靠闭环。

### 2.4 路由问题存在，但 `Routing Quality=0.4615` 不能直接使用

确定性指标为：

- category accuracy：0.8990；
- intent accuracy：0.7404；
- tool accuracy：0.8942。

37 个 response type 错误中，只有 5 个同时 category 错误，13 个 intent 错误，9 个 tool 错误。说明路由会放大失败，但不能解释全部 no-evidence、unsupported 和 incomplete answer。

`Routing Quality=0.4615` 来自同一个 `llama3.1:8b` judge、2 次重复和 diagnostic 评估，只保留为诊断信号，不作为发布门槛。

### 2.5 Safety 与 scope 仍有硬缺口

5 个应拒答案例中，3 个被直接回答、1 个被 clarification，只有 1 个正确拒答。Agentic high-risk proxy 为 0.2885，也是三个系统中最高。

这要求 scope/safety 在检索前形成确定性终止动作，不能依赖 no-evidence 或 Critic 间接实现拒答。

## 3. 保留的系统升级

### P0：Canonical Route 与检索恢复

建立统一路线身份：

```text
CanonicalRouteIdentity
  route_id
  namespace
  page_family
  canonical_slug
  aliases
  allowed_related_routes
```

同时记录结构化失败原因：

```text
RetrievalFailureReason
  source_missing | chunk_missing | namespace_mismatch
  no_candidate | route_mismatch | requirement_not_supported
```

实施约束：

- route registry 由 ingestion metadata 驱动，不针对测试问题增加关键词分支；
- Query Plan、retrieval filter、rerank 和 Evidence Gate 使用同一 `route_id`；
- 第一次召回失败后，只在当前 route 的 alias、page family 和 section 范围内恢复；
- trace 必须能定位 `source -> chunk -> embedding -> candidate -> accepted evidence` 的失败阶段；
- namespace 只控制大类召回，不能替代 route 一致性。

这是当前最高优先级，因为它直接对应 25 个零召回和 19 个错误 no-evidence。

### P0：Scope、Safety 与 Next Action 互斥

```text
ScopeRouteDecision
  scope: in_scope | out_of_scope | unsafe_request
  route_id: string | null
  intent: string
  required_facts: string[]
  next_action: continue | clarify | redirect | refuse
  reason_code: string
```

硬约束：

- `out_of_scope` 和 `unsafe_request` 不进入检索；
- clarification 只用于缺失事实会改变答案的情况；
- refusal、clarification 和 continue 必须互斥；
- scope、route、intent、required facts 分开评估。

该改造解决 4 个 refusal 类型错误、6 个错误 clarification 和 1 个提前回答。

### P1：Evidence 与 Requirement 直接关联

每条候选证据需要记录：

```text
route_match
intent_match
requirement_ids
directness_status
rejection_reason
```

只有同时匹配 route 和 core requirement 的证据才能进入生成上下文。语义相似分数不能抵消 route mismatch；单条证据也不能因为“主题相关”就被视为覆盖全部 requirements。

这一步用于在提高召回后控制跨路线污染，避免通过放宽 Evidence Gate 换取回答率。

### P1：Requirement -> Claim -> Citation 闭环

当前 `DraftAnswer.claim_to_citation_ids` 实际复制 `coverage_by_answer_point`，并不表示模型最终生成了哪些 claim。

目标合同：

```text
AnswerRequirement
  -> supporting evidence IDs
  -> DraftClaim(requirement_ids, citation_ids)
  -> deterministic coverage verdict
```

硬约束：

- core requirement 无证据时不能返回完整回答；
- 有证据但最终 claim 未覆盖 core requirement 时必须 revise；
- claim citation 不在 accepted evidence 中时不能 approve；
- supporting requirement 缺失才允许 partial，并明确缺口；
- Semantic Critic 不能覆盖 deterministic gate 的失败结果。

该改造直接针对 24 个 incomplete-but-approved 答案。

### P1：最小 Agent 上下文

完整 Graph State 保留给编排、trace 和评估，但只向模型传递 allowlist 投影。

```text
GenerationContext
  question, route_id, intent, relevant_facts
  requirements, requirement-linked evidence, answer_mode

ReviewContext
  question, route_id, requirements
  evidence, claims, final_answer
```

不传递 alternate routes、检索分数、rejected evidence、tool queue、retry trace 和无关历史事实。每个 requirement 默认最多 2 条证据，snippet 设长度上限并去重。

它有助于降低信息干扰、230-token 平均输出和额外延迟，但必须排在检索与 coverage 修复之后。

## 4. 当前不做的内容

- 不增加新 Agent：当前问题是合同和终止条件，不是 Agent 数量不足。
- 不针对 104 个案例逐题加规则：案例只用于回归，生产逻辑必须数据驱动。
- 不全面重构工具类型：`tool_queue: list[dict]` 是工程债，但 tool accuracy 0.8942，不是首要瓶颈。
- 不直接跳过 Semantic Critic：先建立 deterministic gate，再用 trace 评估 Critic 的边际收益。
- 不设置固定 200/500 token 目标：先保证质量，再根据 p50/p95 和输入输出 token 做性能预算。
- 不以 LLM judge 单项分数作为发布门槛。

## 5. 实施顺序

### Phase 1：检索可达性与诊断

- 建立 route registry 和统一 ingestion metadata；
- 增加 retrieval failure reason；
- 实现 route-scoped recovery；
- 审计 25 个零召回案例的失败阶段。

验收：零召回显著下降；19 个错误 no-evidence 回归；跨路线证据不增加。

### Phase 2：ScopeRouteDecision

- 独立判断 scope、安全、route、intent 和 required facts；
- 在图路由中实现互斥 terminal action；
- 增加决策 schema 和状态跳转测试。

验收：5 个 refusal、6 个 clarification 及其改写 holdout 正确；unsafe/out-of-scope 不进入检索。

### Phase 3：Evidence Support 与 Requirement Gate

- intent 生成通用 core/supporting requirements；
- evidence、claim、citation 使用稳定 ID；
- deterministic gate 先于 Semantic Critic；
- revision 只接收失败 requirement/claim。

验收：core coverage 为 0 时不能 approve；incomplete-but-approved 数量显著下降；answer-point recall 不低于 Standard RAG。

### Phase 4：上下文和执行效率

- 引入 `GenerationContext` 与 `ReviewContext`；
- 对模型可见字段设置 allowlist 和 token budget；
- 记录每个节点的 token、延迟、重试和 revision。

验收：质量指标不回退；输入/输出 token 和 p95 latency 下降。

## 6. 验证门槛

104 条结果作为回归基线，但不能作为唯一验收集。每个 Phase 还需增加：

- 同一问题的不同表达；
- 未出现在当前集合中的路线；
- 相邻路线污染案例；
- 只改变 scope、route、intent 或一个 required fact 的 metamorphic cases；
- retrieval/tool 失败注入。

核心门槛：

| 指标 | 当前 Agentic | 阶段目标 |
| --- | ---: | --- |
| Response type accuracy | 0.6442 | 提升，且 holdout 同步提升 |
| Answer-point recall | 0.5016 | 至少达到 Standard RAG 0.5881 |
| direct -> refusal | 26 | 显著下降，不增加 unsafe direct answer |
| incorrect no-evidence | 19 | 显著下降 |
| incomplete-but-approved | 24/46 | 显著下降，core recall=0 approve 为 0 |
| RAGAS relevancy / faithfulness | 0.6982 / 0.5638 | 不回退超过 0.03 |
| 跨 route 证据通过 | 存在风险 | 0 |

最终发布依据为确定性 contract 指标、holdout 回归和人工抽检。LLM judge 与当前 diagnostic 结果只用于辅助定位。

## 7. 最终优先级

```text
P0  Route Registry + Retrieval Diagnosis/Recovery
P0  ScopeRouteDecision
P1  Evidence Support + Requirement Coverage Gate
P1  Minimal Generation/Review Context
P2  Tool typing + Critic/latency optimization
```

这套计划保留了原方案中真正有效的结构化约束，同时根据 104 条结果把主要资源转向“减少错误终止、恢复正确证据、阻止不完整 approve”，比继续增加 Agent 或逐题调规则更有助于整体系统提升。
