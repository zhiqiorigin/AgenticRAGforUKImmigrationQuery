# Agent 前端流式输出契约

## 1. 目标与边界

新 Agent Core 的运行过程和最终答案都必须通过版本化事件流发送到 BFF/前端，让用户持续
看到系统正在路由、思考、查询、评估证据、验证和生成答案。

“展示 thinking 过程”在公共产品中定义为**可公开的结构化推理摘要**，包括当前目标、
动作原因、证据缺口、观察结论和下一步状态，不等于模型原始私有 chain-of-thought。以下
内容不得发送给客户端：

- 原始 hidden reasoning / chain-of-thought；
- Core system prompt、Skill instruction 原文和 provider 内部消息；
- 未脱敏的工具参数、credential、scope、个人敏感信息；
- 未校验的检索正文和内部异常堆栈；
- Final Gate 前的未验证回答草稿。

## 2. 双通道事件模型

同一 SSE/WebSocket 连接传输两类逻辑通道：

```text
Process Stream: status + thinking_summary + tool + evidence + verification
Answer Stream:  answer.started + answer.delta* + answer.completed
```

过程通道可以从 run 启动后立即输出；答案通道只在 canonical answer 通过 Final Gate 后
开始。这样前端仍然获得逐步反馈，而不会把可能被 verifier 推翻的政策草稿展示给用户。

## 3. PublicStreamEventV1

所有事件使用统一 envelope：

```typescript
type PublicStreamEventV1<T> = {
  schemaVersion: "1";
  eventId: string;
  runId: string;
  conversationId: string;
  sequence: number;
  timestamp: string;
  type: PublicEventType;
  phase: PublicAgentPhase;
  payload: T;
};
```

约束：

- `sequence` 在单个 run 内严格递增；
- `eventId` 全局唯一，可用于去重；
- 重连通过 `Last-Event-ID` 或最后确认的 `sequence` 续传；
- 相同 `eventId` 必须具有相同 payload；
- BFF 只做 schema 校验、兼容映射和透传，不重新解释 Agent 推理；
- 未知事件类型对旧客户端必须可忽略，terminal/answer 事件不得被静默丢失。

## 4. 事件类型

### 4.1 生命周期和状态

| 事件 | 公共含义 |
| --- | --- |
| `run.started` | 请求已接收，包含公开 handler/activity label |
| `agent.status` | 当前 phase、简短状态文案和进度元数据 |
| `run.waiting` | 等待授权或必要用户信息 |
| `run.resumed` | 从 checkpoint 恢复 |
| `run.completed` | 整个 run 正常完成 |
| `run.failed` | 安全、可公开的失败类别和恢复建议 |
| `run.cancelled` | 用户或系统取消 |

`agent.status` 示例 phase：

```text
routing -> planning -> searching -> observing -> evaluating
-> drafting -> verifying -> streaming -> completed
```

### 4.2 可公开 thinking 摘要

```typescript
type ThinkingSummaryPayload = {
  stepId: string;
  iteration: number;
  summaryKind:
    | "goal"
    | "action_reason"
    | "evidence_gap"
    | "observation"
    | "next_step";
  delta: string;
  isFinal: boolean;
};
```

事件：

- `thinking.started`：一个公开摘要开始；
- `thinking.delta`：摘要文本增量；
- `thinking.completed`：摘要完成，可带最终结构化 summary。

thinking 可以流式产生，但发送前必须通过 Public Reasoning Projector：

1. 只读取 `WorkingState` 中允许公开的字段；
2. 删除 prompt、内部规则、敏感事实、raw query arguments 和隐藏推理；
3. 限制每步字符数和总事件数；
4. 使用产品化表达，例如“正在确认 Student visa 的资金要求”，而不是伪装成逐字内部思想；
5. 投影失败时只发送 `agent.status`，不能回退发送原始模型文本。

### 4.3 工具与检索

| 事件 | payload |
| --- | --- |
| `tool.started` | public tool label、call id、iteration |
| `tool.progress` | 可选阶段和候选计数，不含内部参数 |
| `tool.completed` | 成功/降级、结果数量、耗时 |
| `tool.failed` | 公共错误类别、是否将重试 |
| `retrieval.stage` | dense/sparse/fusion/rerank/selection 的公开阶段状态 |
| `evidence.updated` | accepted source 数量、覆盖的 answer-point 数量和剩余 gap |

`knowledge_base_search` 可公开搜索主题的脱敏摘要，但默认不发送原始查询表达式、namespace
filter、完整 chunk、score 明细或 reranker 输入。

### 4.4 验证

| 事件 | 公共含义 |
| --- | --- |
| `verification.started` | 开始检查 grounding、coverage 和 citation |
| `verification.retrying` | 发现缺口，返回检索或修订 |
| `verification.completed` | Final Gate 已接受 canonical answer |

失败明细只显示用户能理解的结果，例如“仍缺少可支持该费用的来源”，不发送内部 critic
prompt 或自由文本诊断。

### 4.5 最终答案流

```typescript
type AnswerDeltaPayload = {
  answerId: string;
  draftVersion: number;
  offset: number;
  delta: string;
};
```

事件顺序：

```text
answer.started
answer.delta (0..N)
citations.updated (可与相关段落增量关联)
answer.completed
run.completed
```

最终答案必须以流式 `answer.delta` 展示，但默认实现采用“先内部生成并验证 canonical
answer，再分块流式发送”。这属于真实网络流式交付，同时避免前端看到验证后被撤回的政策
内容。未来若要边生成边发送，必须先实现 claim/section 级增量验证，不能直接透传 provider
token stream。

`answer.completed` 包含最终 answer hash、字符数、citations、terminal reason 和完整性
标记。前端通过 `answerId + offset` 幂等拼接，不能简单按到达顺序无条件追加。

## 5. Public Event Projector

内部 trace 与公共事件必须分离：

```text
Internal Run State / Trace
          |
          v
Public Event Projector
  - allowlist event types
  - redact fields
  - normalize labels
  - enforce sequence
  - validate public schema
          |
          v
Event Store -> FastAPI Stream -> BFF -> Frontend
```

Handler、Tool 和 Skill 不直接发送前端事件，只产生内部 typed domain events。
`PublicEventProjector` 是唯一公共投影入口，负责：

- 内部 phase 到公共 phase 的映射；
- thinking summary 安全投影；
- 工具名和参数脱敏；
- schema validation；
- sequence/event id；
- event 持久化和 resume cursor；
- event rate limit、合并和 backpressure。

## 6. 状态与 Context 的关系

- `WorkingState` 是内部运行事实；
- `thinking.*` 是 WorkingState 的可公开、可丢弃投影；
- `GenerationCursor.public_event_sequence` 记录最后持久化公共事件；
- `published_char_offset` 记录已发送 canonical answer 的偏移；
- 前端展示状态不能反向写入 Context 或作为政策证据；
- 重连时优先从 Event Store 重放，不能要求模型重新生成 thinking 或 answer delta。

thinking delta 不进入 Conversation Memory。只有完整用户消息和通过 Final Gate 的最终
assistant answer 可以进入长期对话历史。

## 7. 前端展示状态

前端至少维护：

```typescript
type AgentStreamViewState = {
  runStatus: "running" | "waiting" | "completed" | "failed" | "cancelled";
  phase: PublicAgentPhase;
  thinkingSteps: PublicThinkingStep[];
  activeTools: PublicToolActivity[];
  evidenceSummary: PublicEvidenceSummary | null;
  verificationStatus: "idle" | "running" | "retrying" | "accepted";
  answer: string;
  answerId: string | null;
  expectedAnswerOffset: number;
  lastSequence: number;
};
```

建议 UI：

- 默认显示简洁的“处理过程”时间线，可折叠查看 thinking/tool/evidence/verification；
- thinking delta 原位更新同一个 step，不为每个 token 创建组件；
- 工具只显示用户可理解的 label，例如“正在检索 GOV.UK 指南”；
- answer stream 使用独立区域，不与 thinking 文本混在同一个 Markdown buffer；
- citation 在对应答案段落稳定后更新；
- 断线后显示“正在恢复”，按 sequence 重放，避免重复动画和文本；
- 错误保留已完成过程，但未完成答案要明确标识，不伪装成最终结果。

## 8. 流控、背压与失败

- thinking/status 高频事件需要节流或聚合，例如每 50–150ms 一个可见更新；
- answer delta 可以按字符块、句子或 Markdown-safe chunk 发送；
- Event Store 先持久化后发送，或者使用等价的可重放 outbox；
- 客户端慢时合并非关键 thinking/status delta，但不能丢 terminal、answer 或 authorization；
- tool retry 只发公共 `tool.failed(retrying=true)`，内部 attempt 明细留在 trace；
- 公共 projector 失败不应中断 Agent 推理；可以退化为 status-only，最终 answer stream 仍需
  经过 schema 校验；
- 连接断开不自动取消 run，除非用户显式 cancel 或超出 retention/timeout。

## 9. 验证门槛

- 事件 schema、sequence、event-id 和未知事件兼容测试；
- thinking projector 不泄露 CoT、system prompt、Skill 内容、PII 或原始工具参数；
- routing、search、observation、verification 和 answer 都能形成正确事件顺序；
- Final Gate 前没有 `answer.delta`；
- answer delta offset 可去重、可乱序检测并可断点续传；
- 重连重放不重新执行 Tool、不重新生成 answer；
- BFF DTO/normalizer 与 Python schema contract 测试；
- 前端 reducer 对重复、缺失、未知和恢复事件的测试；
- Markdown chunk、citation 更新和终止事件的 UI 测试；
- backpressure 下 terminal/answer 事件不丢失；
- cancelled/failed run 不产生虚假的 `answer.completed`。
