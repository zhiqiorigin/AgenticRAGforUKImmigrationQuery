# Agentic Agents 后续构建计划

本文档记录下一阶段要构建的 Agentic Agent。已完成能力和实现记录见 `05d_AGENTIC_RAG_ROADMAP.zh-CN.md`。

当前已实现的 Agentic RAG 可以视为 **Policy QA Agent 的雏形**。后续不是推倒重做，而是在它之上明确 agent 边界：

```text
User
  -> Router Agent
  -> Policy QA Agent / Content Generation Agent
  -> Runtime Evaluation Agent
  -> Final answer
```

## 总体顺序

建议按这个顺序推进：

```text
1. 稳固 Policy QA Agent
2. 增加 Router Agent 分流
3. 构建 Runtime Evaluation Agent
4. 构建 Content Generation Agent
5. 形成完整 agentic flow
6. 补齐 PostgreSQL integration test
```

## 任务 1：稳固 Policy QA Agent

当前 `AgentService + AgentRouter + tools + verifier` 已经承担 Policy QA Agent 的主要职责。下一步先把它命名清楚、边界稳住。

Policy QA Agent 负责：

- 政策事实问答。
- 费用查询。
- 资格判断。
- 材料要求。
- 多轮澄清。
- citation-grounded answer。

近期增强：

- 已扩展多轮 evaluation cases：student / work / visitor。
- 已扩展 fee rules：family inside/outside UK、Standard Visitor、Student。
- 继续扩展 fee rules：work fee、child / dependant 细分、priority / super priority、IHS。
- 增加更多 document / eligibility expectations。
- 保持 `ConversationMemoryService` 独立，不把存储逻辑塞进 agent 核心。

验收标准：

- `agentic_rag_smoke.jsonl` 已新增非 family 的 multi-turn cases，并覆盖 visitor / student fee rule。
- `wrong_fee_rate`、`turn_sequence_accuracy`、`next_question_accuracy` 可用于观察改进。
- Policy QA 相关逻辑仍集中在 agent / tools / verifier，而不是散落在 API 层。

### 子任务：Conversation Memory 后续优化

基础风险已先行修复：

- 当前问题 category 优先于旧 memory category。
- 非法 `conversation_id` 返回 400。
- 不存在的 `conversation_id` 返回 404。
- `ConversationMemoryService` 不再直接 `commit()`。
- 最新 assistant message 读取增加稳定二级排序。
- `asked_missing_facts` 的内部状态升级为 `asked_missing_fact_keys`。

后续仍建议继续做：

1. 显式 turn ordering  
   增加 `turn_index` 字段，避免长期依赖时间戳和 id 排序。

验收标准：

- Evaluation 仍能记录 `next_question` 和 missing fact state。
- Conversation memory service 测试不依赖内部 commit。
- 新增 turn index ordering tests。

## 任务 2：Router Agent 分流

目标：把入口路由从“只判断 policy QA 内部工具”升级为“判断应该交给哪个下游 agent”。

建议 route 类型：

```text
policy_qa
content_generation
clarification
unsupported
```

Router Agent 输出建议：

```json
{
  "route": "policy_qa",
  "selected_agent": "policy_qa_agent",
  "intent": "fees",
  "selected_namespace": "family-visas",
  "selected_tool": "fee_rule"
}
```

验收标准：

- 能区分政策问答和写作生成请求。
- 需要政策依据的问题必须进入 Policy QA Agent。
- 信息不足时仍进入 clarification。
- unsupported 请求不会直接交给生成 agent 编造答案。

## 任务 3：Runtime Evaluation Agent

目标：把当前 `CitationVerifier` 升级为最终输出前的可靠性闸门。

第一版可以保持规则型，不必立刻调用 LLM：

```text
approved
needs_revision
needs_clarification
unsupported
```

Evaluation Agent 检查：

- citation 是否存在。
- citation 是否来自正确 GOV.UK 页面。
- fee answer 是否匹配 structured rule。
- 是否存在 unsupported policy claim。
- 当前回答是否应该先澄清。
- Content Generation Agent 是否输出了未经政策支撑的政策判断。

验收标准：

- decision 写入 `agent_state`。
- unsupported answer 不作为最终可靠答案直接返回。
- offline evaluation 可以统计 decision accuracy。
- Policy QA 和 Content Generation 的候选输出都经过 Evaluation Agent。

## 任务 4：Content Generation Agent

目标：把写作型任务和政策问答分开。

适合处理：

- 材料准备计划。
- 待办清单。
- 邮件或说明信草稿。
- 时间线整理。
- 用户情况总结。

边界：

- 可以组织和润色用户材料。
- 不能编造政策要求。
- 涉及政策事实时必须转交 Policy QA Agent 或调用 policy-grounded tool。
- 最终输出仍需经过 Runtime Evaluation Agent。

验收标准：

- Router 能把 content generation 请求交给 Content Generation Agent。
- Content Generation Agent 不直接回答费用、资格、材料硬性要求。
- 如果生成内容中包含政策判断，必须附带 Policy QA evidence 或被 Evaluation Agent 拦截。

## 任务 5：完整 Agentic Flow

目标：把各 agent 串成稳定流程。

目标 flow：

```text
User request
  -> Router Agent
     -> Policy QA Agent
     -> Content Generation Agent
     -> Clarification
     -> Unsupported
  -> Runtime Evaluation Agent
  -> Final answer
```

返回结构建议：

```json
{
  "answer": "...",
  "citations": [],
  "agent_state": {
    "route": "policy_qa",
    "selected_agent": "policy_qa_agent",
    "selected_tool": "fee_rule",
    "evaluation_decision": "approved"
  }
}
```

验收标准：

- `agent_state` 能解释 route、agent、tool 和 evaluation decision。
- evaluation 能比较 Standard RAG、Policy QA Agent、Full Agentic Flow。
- 多轮 conversation memory 可跨 Policy QA / Content Generation 使用，但存储模块仍独立。

## 任务 6：PostgreSQL Integration Test

目标：补齐生产数据库路径验证。

当前 SQLite integration 已覆盖基本 ORM 行为，但 PostgreSQL 仍应单独验证：

- UUID。
- JSONB。
- pgvector。
- Conversation / Message 写入读取。
- Retrieval metadata filter。

验收标准：

- CI 或本地脚本可启动 PostgreSQL test service。
- integration test 不依赖生产数据库。
- 测试数据可重复创建和清理。

## 暂不优先

- Knowledge graph。
- 多 agent 自主协作。
- 完整 LLM entailment verifier。
- 大规模重写 Router。

这些可以等 Policy QA、evaluation 和 structured tools 更稳定后再做。
