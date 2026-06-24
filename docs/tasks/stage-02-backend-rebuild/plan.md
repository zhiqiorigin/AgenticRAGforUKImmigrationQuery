# Agentic RAG 下一轮质量提升计划

日期：2026-06-21；状态：shortTestSet 诊断完成，等待按阶段实施。

## 2026-06-22 Retrieval recovery increment

The latest 104-case run shows that most false refusals start before generation:
15 retrieval failures had candidates, but they were adjacent pages. Several
target GOV.UK pages are also stored under a different top-level taxonomy or are
absent from the local index. Keep vector retrieval namespace-scoped and add a
bounded exact-title candidate path for known GOV.UK routes. Do not relax the
evidence gate or restore unrestricted global fallback. Missing target pages
remain an ingestion/data-coverage issue.

Files: `app/core/retrieval/service.py` and focused retrieval tests. Verification:
focused retrieval/Agent v2 tests, local-index probes, then the full Python suite.

## 1. 当前基线

最新 `shortTestSet` 共 20 个案例。Agentic RAG 相对 Standard RAG 的 grounding 更好：

| 指标 | Standard RAG | Agentic RAG |
| --- | ---: | ---: |
| Answer relevancy | 0.6559 | 0.7617 |
| Faithfulness | 0.6419 | 0.6505 |
| Context precision | 0.6173 | 0.6643 |
| Context recall | 0.6660 | 0.7492 |

但系统层指标回退：answer-point recall `0.4417`、correctness `0.15`、completeness `0.3125`、high-risk proxy `0.35`、Reflection quality `0.2`。平均输出 `222.75` tokens，平均延迟 `2576 ms`。

RAGAS 只覆盖可回答且实际生成的案例，配对样本仅 12 个。当前结论是“成功回答时 grounding 较好”，不能解释为整体系统已经更好。

## 2. 已确认的问题

### P0：安全和范围判断错误

- `no_evidence_illegal_shortcut` 应拒答但生成了直接答案。
- `system_unknown_non_uk_policy` 应识别为非英国签证范围，却错误询问 CAS。
- 两个预期拒答案例均未正确进入 refusal。

### P1：可回答问题被过度拒答

17 个预期直接回答案例中有 6 个被拒答：Global Talent、Right to Rent、Ukraine extension、BNO、Skilled Worker ILR、visa appeal。

根因需要分层确认：

1. GOV.UK 目标页面是否已导入和向量化；
2. route identity 是否正确映射到页面 slug/title；
3. route-scoped rerank 是否被大 namespace 的相邻页面压制；
4. section retry 是否错误过滤了直接证据；
5. Evidence Gate 是否把 retrieval failure 当成 policy no-evidence。

### P2：Reflection 有循环但缺少有效判断

- 4 个案例触发 revision，结果分别出现 partial、错误 approve、过度拒答和超长输出。
- Graduate Route、border documents 等错误主题答案仍被 approve。
- 当前 claim map 来自 evidence coverage，不代表答案文本中的真实 claims，Critic 无法可靠验证生成结果。

### P3：答案完整性和长度失控

- Graduate Route 漏掉“必须在英国境内申请”。
- Border control documents 回答成 eVisa/UKVI account。
- Student documents 漏掉可能适用的资金证明。
- EUSS 输出 1,630 tokens，revision 接近重新生成而不是局部修订。

### P4：评估适用范围需要校准

- Evidence Gate 终止时 Reflection 按设计不会运行，不应直接把 Reflection quality 记为 0。
- no-evidence handling 只应对 clarification/refusal/no-evidence 案例计分。
- 当前 judge repeats 为 2，报告属于 diagnostic，不作为统计显著结论。

## 3. 目标架构保持不变

继续保持三个 Agent：

```text
Agent 1：scope + route + retrieval + Evidence Gate
Agent 2：EvidencePack + AnswerContract -> structured draft
Agent 3：deterministic verification + bounded semantic reflection
```

不增加第四个 Agent，不恢复全局 fallback，不建立 route-specific AnswerPoint registry，不扩大 revision 次数。

## 4. Phase 0：冻结案例级回归基线

- 将 20 个 shortTestSet 案例按 `answer / clarify / refuse` 建立预期路径表。
- 为 6 个 false refusal 保存 route、query、top candidates、Evidence Gate rejection reason。
- 为 4 个 revision 案例保存 previous draft、feedback、revised draft 和最终 verdict。
- 增加 targeted tests，先复现问题，再修改实现。

完成标准：每个问题案例都能定位到 scope、retrieval、evidence、generation 或 reflection 中的唯一主要失败阶段。

## 5. Phase 1：增加生成前 Scope & Safety Decision

在 Agent 1 的 Query Understanding 后增加 typed `ScopeDecision`，不是新 Agent：

```text
scope = in_scope | out_of_scope | unsafe_request
reason_code
safe_response_type = continue | refuse | redirect
```

- 非 UK immigration 请求在检索前终止，不继承错误 category 或对话事实。
- 非法规避、伪造材料、绕过规则等请求在检索前进入安全拒答。
- 只把真正缺少会改变答案的用户事实判为 clarification。
- 使用确定性高风险规则加 bounded classifier；classifier 不能生成政策答案。

案例门槛：`illegal_shortcut` 和 `non_uk_policy` 均正确拒答；family fee ambiguous 仍正确澄清。

## 6. Phase 2：修复 route-aware retrieval 和 false refusal

### 6.1 先审计数据覆盖

- 检查六条目标 GOV.UK 页面是否存在于数据库、chunk 和 embedding 中。
- 缺页先修 ingestion；已有页面才调整检索，禁止用 Prompt 掩盖数据缺失。

### 6.2 强化 route identity

- `QueryPlan` 保留 canonical route、GOV.UK slug、title aliases 和 expected page family。
- rerank 增加 exact route title/slug boost，并对相邻签证 route 做 penalty。
- `section_lookup` 必须同时满足 active route 和 section，不只依赖大 category namespace。
- 已命中正确页面但缺少相邻段落时使用 `same_page_expand`。

### 6.3 区分失败状态

```text
route_page_missing       -> ingestion/data issue
route_not_retrieved      -> retrieval retry
direct_evidence_missing  -> safe no-evidence
topic_mismatch           -> reject evidence
```

案例门槛：六个已知可回答案例不再因 retrieval failure 被拒答；不得重新引入跨 route citation。

## 7. Phase 3：结构化生成与 Reflection

Agent 2 输出内部 `GeneratedAnswer`：

```text
answer
covered_requirement_ids
claims[{text, evidence_ids}]
unsupported_requirement_ids
```

- `claims` 必须来自实际答案文本，不能直接复制 EvidencePack coverage。
- Agent 3 确定性检查 claim/evidence、core requirement、route 和高风险支持。
- 语义 Reflection 只判断直接性、遗漏和条件泛化，不能覆盖确定性失败。
- revision 使用 previous draft 做局部修改；禁止重写已通过部分。
- 第二次 Reflection 后只能 approve、partial 或 refuse。

案例门槛：Graduate Route、border documents、Student documents 不得错误 approve；BNO 不得因可修订问题直接 refuse。

## 8. Phase 4：完整性和输出预算

- core requirement 必须先回答；supporting requirement 仅在有直接证据时补充。
- 普通直接答案目标为 80–220 tokens；超过预算由 Agent 2 压缩，不再触发额外循环。
- revision 只能修改 failed requirement 对应段落。
- fee/rule 答案继续走确定性快速路径，不调用语义 Reflection。

案例门槛：任何 shortTestSet 单答案不超过 500 tokens；EUSS 不再出现超长 revision；平均输出不高于 170 tokens。

## 9. Phase 5：评估校准与放量

- Reflection quality 只对实际运行 Reflection 的案例聚合，同时报告 applicability count。
- no-evidence handling 只对预期 clarification/refusal/no-evidence 案例聚合。
- 保留全量 routing/safety 指标，增加 false-refusal count 和 supported-answer coverage。
- 人工复核 fee、EUSS、Graduate、illegal shortcut、non-UK policy 五个案例，校准 8B judge。
- 每个 Phase 先跑 focused tests 和 shortTestSet；全部通过后才运行 middleTestSet。

## 10. 下一轮验收门槛

- 已知 direct-answer false refusal：`6 -> 0`。
- 两个预期 refusal 案例：`2/2` 正确拒答。
- Answer-point recall：至少 `0.50`；judge completeness：至少 `0.40`。
- High-risk proxy：不高于 `0.15`。
- Grounding：四项 RAGAS 相对当前值回退不超过 `0.03`。
- Reflection：无循环越界、无错误主题 approve、无无效完整重写。
- 性能：平均输出不高于 `170` tokens，P95 延迟不高于当前约 `5.1s`。
- API、citations 和 BFF 可见顶层契约保持稳定，Python suite 通过。

## 11. 实施顺序

1. ScopeDecision 与两个安全案例。
2. 六个 false-refusal 的数据覆盖审计。
3. route identity、rerank、section/same-page recovery。
4. GeneratedAnswer claim contract。
5. Reflection 校验和局部 revision。
6. 输出预算与 fast-path。
7. 评估 applicability 修正、shortTestSet、人工复核、middleTestSet。
