# Stage 02 后端重构任务

## Active retrieval-recovery increment (2026-06-22)

- [x] Re-score the latest 104 frozen outputs with the type-aware automatic metrics.
- [x] Trace false refusals through routing, retrieval, evidence review, and final response.
- [ ] Add bounded exact GOV.UK route-title discovery without global semantic fallback.
- [ ] Preserve route-title discovery diagnostics in retrieval traces.
- [ ] Add focused retrieval regression tests.
- [ ] Verify against the local index and run the backend Python suite.

Acceptance gates: vector retrieval remains namespace-bound; only known route-title
aliases may add cross-taxonomy candidates; the evidence gate remains strict; API
and citation response shapes remain stable.

## Type-aware evaluation contract refactor (active)

- [x] Confirm the current automatic scoring, judge payload, repeat aggregation, and report data flow.
- [x] Freeze scope: no dataset rename, no answer regeneration, and no Agent/Retrieval/API changes.
- [x] Restrict answer-point coverage and answer-quality judging to expected direct-answer cases.
- [x] Add separate clarification and refusal judge tasks and scoped metrics.
- [x] Update report tables, paired comparisons, sample counts, and formal-run gates.
- [x] Update focused evaluation tests and documentation.
- [x] Re-score frozen outputs and validate judge payloads with a dry run.
- [ ] Calibrate an independent real Judge against a blind human-reviewed sample before formal reporting.

总目标：在 `apps/backend-python` 中基于 evaluation result 持续提升 RAG 与 Agentic RAG 系统表现。双代理 Agentic RAG 架构已经完成，现在重点是让评估结果变好。

## 已完成内容概述

Stage 02 的核心后端重构已经完成：

- 阶段范围已收敛到 Python 后端 Agentic RAG；Python-BFF 和前端集成推迟到后续阶段。
- 已更新后端 README 和设置说明，覆盖本地启动、测试、GOV.UK 数据导入、评估、生成数据和 secrets 规则。
- 已审计当前 agent 流程，包括路由、事实抽取、工具策略、RAG、引用验证和对话记忆。
- 已实现目标双代理流程：

```text
Policy Evidence Agent -> Reflection Agent -> revise / clarify / refuse / return
```

- Agent 模块已拆分为状态构建、规划、工具策略、候选答案、证据包、反思验证、policy evidence 和编排边界。
- `AgentV2Service` 已成为 API、CLI 和 evaluation 的唯一 Agentic RAG 入口。
- 已加入 Reflection Agent verdict：`approve`、`revise`、`ask_clarification`、`refuse_no_evidence`。
- revise loop 已限制为最多一次，避免开放式多代理争论。
- 确定性 fee/rule 答案在规则精确且引用通过时走 no-revise 路径。
- 无证据或低证据场景现在优先返回拒答或澄清，而不是生成无支撑的政策结论。
- 已扩展 `AgentState`、`CandidateAnswer` 和 `EvidencePack`，用于保存反思结果、证据充分性、引用、匹配规则和诊断状态。
- 已补充 approve、revise、clarification、refusal、错误费用防护、引用支撑、路由、检索和评估辅助逻辑的测试。
- 已确定评估方法，覆盖正确性、完整性、groundedness、引用支撑、澄清质量、unsupported-risk 控制、fee/rule 精确性和 Agentic 诊断指标。
- 已准备 `POST /api/chat/agentic`、引用字段、`agent_state` 和错误行为说明，供 Stage 03 Python-BFF 集成使用。
- 已决定持久化策略：Stage 02 不加入 Alembic baseline migration，除非后续共享或生产类似数据库需要。

## 当前待办任务

### shortTestSet 下一轮质量修复（当前优先）

- [x] 完成最新 20-case 聚合指标和逐案例诊断。
- [x] 确认 grounding 提升只覆盖实际生成答案的子集，存在 6 个 direct-answer false refusal。
- [ ] Phase 0：冻结 scope、retrieval、evidence、generation、reflection 的案例级失败归因。
- [ ] Phase 1：实现 typed `ScopeDecision`，修复 unsafe request 和 non-UK OOD。
- [ ] Phase 2：审计六条目标 GOV.UK 页面导入覆盖，修复 route-aware retrieval。
- [ ] Phase 3：实现 `GeneratedAnswer` claim/evidence contract 和有效 Reflection。
- [ ] Phase 4：限制 revision 范围和输出预算，保留 fee/rule fast-path。
- [ ] Phase 5：修正过程指标 applicability，重跑 shortTestSet 和人工复核。
- [ ] shortTestSet 达标后运行 middleTestSet，未达标不得放量。

### Agent 职责与工具调用重构（当前优先）

- [x] 审计现有 QueryUnderstanding、ToolPlanning、ToolExecution、EvidenceAnswer、Critic 和 retry 数据流。
- [x] 确认当前 ToolPlanning LLM 调用不产生实际工具选择或参数规划。
- [x] 确定三个 Agent 及两个独立闭环：Agent 1 负责检索闭环，Agent 3 只负责 Agent 2 的答案闭环。

实施顺序：

- [x] Phase 1：增加 `RetrievalPass` 并隔离 retry 结果；补充循环上限测试。
- [x] Phase 2：移除冗余 ToolPlanning LLM 调用，保持工具 trace 稳定。
- [x] Phase 3：实现 route、section、same-page 三类受限工具。
- [x] Phase 4：在 Agent 1 内加入生成前 Evidence Review，并将 fallback 改为同 route 定向补查一次。
- [x] Phase 5：Prompt 传递当前答案点文本和证据映射。
- [x] Phase 6：实现结构化 `ReflectionDecision`，向 Agent 2 传递 `previous_draft`、失败检查和具体修改要求。
- [x] Phase 7：Agent 3 最多触发一次 revision；最终只能 approve、partial 或 refuse。
- [x] Phase 8：更新 `agent_state`，保持 `RAGQueryResponse` 顶层契约稳定。
- [ ] Phase 9：focused tests 和 Python suite 已通过；由用户运行 shortTestSet、middleTestSet 并比较质量、安全和延迟。

### Evaluation Result 驱动的系统提升

- [x] 以 `apps/backend-python/app/evaluation/results/reports/short_15/` 为当前主要依据，逐项分析 `evaluation_report.md`、`evaluation_summary.json`、`case_failure_groups.json` 和 `ragas_gap_cases.json`。
- [x] 优先处理 Agentic RAG 低 RAGAS faithfulness、低 context recall、低 answer relevancy 和 citation support 不稳定的问题。
- [ ] 对比 Standard RAG 与 Agentic RAG 的 case-level 差异，找出 Agentic RAG 在 retrieval、citation pruning、reflection false approval 和 answer generation 上丢分的具体位置。
- [x] 同时修复 Standard RAG 的 high-risk proxy、低 citation precision、不必要 refusal 和 adjacent-topic retrieval 问题。
- [ ] 每轮系统修改后重新跑 fast evaluation，并用同一组 headline metrics 比较前后变化。

本轮已完成的系统提升：

- Reflection Agent 增加真实评估失败类型的相邻主题防护：right-to-rent 不接受 right-to-work 证据，Skilled Worker ILR 不接受 priority-service 证据，Homes for Ukraine 不接受 Creative Worker / CoS 证据，appeal refusal 不接受 Upper Tribunal 后续上诉证据，Standard Visitor study 不接受 Student Visa 证据。
- Agentic retrieval fallback 增加 `settle-in-the-uk` 和 `tourist-short-stay-visas` 的 route support profile，让 namespace 检索拿到相邻主题时可以触发 alternate/global fallback。
- RAG prompt 增加“直接证据优先”的内部检查步骤，并明确禁止从相邻主题 snippets 生成政策结论。
- Agentic revise 模板改为用户可读的证据范围说明，避免把 reflection/revision 内部指令暴露到最终答案。
- 共用 `RAGEvidenceGuard` 增加 family fee、Student visa documents、Skilled Worker documents、Seasonal Worker horticulture 的证据过滤，减少 Standard RAG 与 Agentic RAG 同时受相邻页面污染。
- 尝试运行 `short_15_grounding_v2` evaluation，但 RAG 与 Agentic RAG 输出因本地 PostgreSQL 未启动而失败：`localhost:5432 connection refused`；Docker Desktop 当前也未运行，无法继续完整指标对比。
- 补充 targeted regression tests，覆盖 Reflection false approval 和 route support adjacent-only 判断。

### 评估与人工复核

- [ ] 用一小批人工盲审样本校准 LLM-as-judge 分数。
- [ ] 增加更广的 dev evaluation cases，覆盖 Graduate、Health and Care Worker、dependants、IHS surcharge、priority service、settlement/ILR、refusals 和误导性前提。
- [ ] 增加 Reflection 专项 cases，覆盖首轮候选答案应被 approve、revise、clarify 或 refuse 的场景。
- [ ] 增加 insufficient-evidence cases，验证 no-evidence fallback 行为。
- [ ] 在本地模型和向量数据可用后运行 Agentic RAG evaluation。
- [ ] evaluation 后生成或更新 comparison notes。
- [ ] 保留 blind human review 流程，作为最终答案质量证据。
- [ ] 自动指标只作为 regression 和 diagnostic 证据使用，除非最终评估方法明确改变。

### 路由与规则覆盖

- [ ] 在产品范围需要确定性回答的地方，继续扩展 fee rules。
- [ ] 为新增 fee rules 添加测试。

### 检索与 GOV.UK 数据导入

- [ ] 设计结构感知的 GOV.UK chunking pipeline，使用原始 HTML 层级，而不是只把页面压平成纯文本。
- [ ] 定义结构化 chunk 契约，包括 `page_title`、`section_title`、`heading_path`、`heading_level`、`content_type`、`ordinal_path`、`url`、可选 fragment anchor、`category`、`page_type`、`token_count` 和原文。
- [ ] 在 `core/vectorization` 或 `ingestion/govuk` 下添加 semantic chunker，优先按语义章节打包，只对过长章节做递归切分。
- [ ] 更新 embedding 文本构造，让向量文本包含页面标题、分类、heading path、内容类型和章节正文。
- [ ] 为缺少 HTML 结构的旧导入记录保留当前 plain-text chunker fallback。
- [ ] 增加检索和评估对比，比较纯文本 chunk 与结构化 chunk 在文档、资格、费用和 no-evidence 场景下的效果。
- [ ] 根据实际导入数据校验 category 和 namespace filters。

### Query Understanding

- [ ] 增加未来的 Query Understanding / Query Rewrite 步骤：保留原始用户问题用于审计，同时生成内部字段，例如 `normalized_question`、`retrieval_query`、检测到的 category、intent、抽取事实、ambiguities 和 missing-fact hints。
- [ ] Query rewrite 先走确定性方案：同义词归一化、route alias、代词/上下文继承和检索 query expansion。
- [ ] 如果以后加入 LLM-assisted rewrite，必须要求严格 JSON 输出、schema validation、确定性 fallback，并禁止 rewrite 步骤生成政策结论。

## 验证门槛

- [x] `apps/backend-python` 下的 `python -m pytest` 通过。
- [x] Agentic RAG smoke evaluation 已运行，或 blocker 已记录。
- [x] 后端文档保持可读且当前。
- [x] 已选评估指标已记录，并连接到 smoke/dev/final case split。
- [x] Reflection Agent verdict 路径已有 focused tests。
- [x] revise loop 有边界且有测试覆盖。
- [x] Python API notes 已可用于 Stage 03 Python-BFF 集成。
- [x] 剩余风险已记录在当前保留的任务文件中。
# LangChain architecture migration (2026-06-20)

- [x] Inspect the current agent, provider, tool, memory, and test contracts.
- [x] Record migration requirements, analysis, implementation plan, and risks.
- [x] Add a rich LangChain message/tool invocation API without breaking `generate()` callers.
- [x] Wrap retrieval and deterministic rule services as typed LangChain tools.
- [x] Replace direct supervisor orchestration with a compiled bounded LangGraph.
- [x] Preserve API, `AgentState`, citation, trace, and conversation-memory contracts.
- [x] Add focused function-calling and graph-route tests.
- [x] Run the backend Python test suite after legacy Agent removal (`159 passed`).
- [x] Modularize agent_v2 into graph, nodes, tools, policies, contracts, and runtime layers.
- [x] Replace manual function execution with LangGraph `ToolNode`, `ToolRuntime`, and `Command` updates.
- [x] Make LangGraph `add_messages` the single owner of inter-node message history.
- [x] Add per-Agent start/end/duration traces and provider-reported token usage for evaluation.
- [x] Trace executed tools and preserve complete retrieved candidate content for retrieval evaluation.
- [x] Isolate and harden the Evidence Answer prompt around accepted GOV.UK evidence only.
- [x] Remove all Agent V2 implementation imports from the legacy `app.core.agent` package.
- [x] Add an architecture test preventing legacy Agent imports from returning.
- [x] Remove the legacy `app/core/agent` package and switch API, CLI, and evaluation entrypoints to Agent V2.
- [ ] Run Agentic RAG smoke evaluation, or record unavailable external dependencies.
