# PublicAgentEvent v1 契约

日期：2026-07-23

## 目的

`PublicAgentEvent v1` 是 Python Agent、NestJS BFF 和前端聊天界面之间唯一公开的
Agent 运行事件协议。它用于展示真实执行状态，同时把内部 graph state、prompt、
chain-of-thought、检索内容、工具参数和 trace 留在服务端。

Python 是事件语义的生产者；BFF 负责运行时校验、错误映射和转发；前端负责把公开
事件转换成用户可理解且无障碍的运行状态。

## Wire 基础字段

所有事件必须包含：

```json
{
  "schemaVersion": "agent-event.v1",
  "runId": "run-...",
  "sequence": 0,
  "timestamp": "2026-07-23T12:00:00Z",
  "type": "run_started"
}
```

- `schemaVersion`：协议版本，当前固定为 `agent-event.v1`。
- `runId`：一次 Agent run 的稳定标识。
- `sequence`：同一 run 内从 0 开始单调递增，不允许重复或倒退。
- `timestamp`：UTC ISO-8601 时间。
- `type`：事件 discriminant。

Wire 统一使用 camelCase。Python 必须通过 `public_agent_event_payload` 序列化，
不能直接对 Pydantic model 调用默认 snake_case dump。

## 事件状态机

```text
run_started
    |
    +--> activity(stage/tool started/completed/failed/skipped)*
    |
    +--> answer_delta*
    |
    +--> final
    |
    `--> error(failed/cancelled/timed_out)
```

规则：

- 第一条事件必须是 `run_started`。
- `activity` 和 `answer_delta` 可以出现零次或多次。
- `final` 与 `error` 是互斥的唯一语义终态。
- 终态之后不得发送业务事件。
- SSE 连接关闭属于 transport 行为，不使用额外 `done` 业务事件。
- BFF 和前端必须按 `runId + sequence` 去重并拒绝倒序事件。

Python emitter 已保证单个 run 内 sequence 单调递增。BFF 的去重与倒序拒绝将在
真实 streaming relay 任务中实现；v1 类型和边界校验已先固定。

## 事件类型

### `run_started`

```json
{
  "schemaVersion": "agent-event.v1",
  "runId": "run-123",
  "sequence": 0,
  "timestamp": "2026-07-23T12:00:00Z",
  "type": "run_started",
  "label": "Working on your question"
}
```

### `activity`

`activity` 可以表示公开 stage 或 allowlisted tool。

```json
{
  "schemaVersion": "agent-event.v1",
  "runId": "run-123",
  "sequence": 2,
  "timestamp": "2026-07-23T12:00:01Z",
  "type": "activity",
  "activityId": "tool-1",
  "kind": "tool",
  "name": "route_search",
  "status": "started",
  "label": "Searching relevant GOV.UK guidance"
}
```

公开 stage：

- `scope_check`
- `understanding_question`
- `planning_response`
- `retrieving_evidence`
- `reviewing_evidence`
- `generating_answer`
- `checking_answer`
- `preparing_citations`

公开 tool：

- `route_search`
- `section_lookup`
- `fee_rule_lookup`

activity status：

- `started`
- `completed`
- `failed`
- `skipped`

`activityId` 用来配对同一步骤或工具的 started/terminal event，并支持重试时生成新实例。

### `answer_delta`

```json
{
  "schemaVersion": "agent-event.v1",
  "runId": "run-123",
  "sequence": 5,
  "timestamp": "2026-07-23T12:00:04Z",
  "type": "answer_delta",
  "delta": "Based on the current GOV.UK guidance..."
}
```

delta 只包含最终回答通道的增量，不包含候选草稿、reflection 文本或 reasoning。

### `final`

`final.response` 使用稳定的 Agentic response contract，包含最终回答、公开 citations
和经过现有 mapper 限制的 public agent state。

### `error`

```json
{
  "schemaVersion": "agent-event.v1",
  "runId": "run-123",
  "sequence": 6,
  "timestamp": "2026-07-23T12:00:05Z",
  "type": "error",
  "error": {
    "status": "timed_out",
    "code": "timeout",
    "message": "The request took too long. Please try again.",
    "retryable": true
  }
}
```

公开错误不得包含 stack、raw upstream response、prompt、工具参数或用户敏感正文。

## 安全投影

内部 graph/node/tool 事件不能直接发送到客户端，必须经过 Python public projector。

允许：

- allowlisted stage/tool name；
- started/completed/failed/skipped；
- 固定或受控的用户可见 label；
- 不含用户数据与内部参数的简短 detail；
- final answer 和公开 response contract。

禁止：

- 任意 `data`、`metadata` 或 `payload` 容器；
- chain-of-thought、reasoning content、prompt；
- query、namespace、tool arguments；
- raw retrieved chunks、evidence pack、scores；
- candidate answer、critic/reflection instructions；
- node trace、token、stack、数据库或模型错误详情。

BFF parser 使用 exact-key validation，遇到未声明字段直接拒绝，不能静默透传。

## 与 Conversation Memory 的边界

公开事件用于当前 run 的实时 UI，不自动进入 conversation memory。

- activity、tool、delta 和 error 不进入 memory。
- retrieval evidence、tool results 和 trace 不进入 memory。
- 只有用户消息和已经发布的 assistant final answer 可以形成历史对话 memory。
- 新一轮政策判断仍重新检索 GOV.UK。

## 演进规则

- v1 只能向已有事件增加真正 optional 且不改变语义的字段。
- 新事件类型、终态语义、基础字段或枚举破坏性变化必须发布 v2。
- 新内部工具默认不可见；只有加入 Python、BFF、前端三端 allowlist 后才可公开。
- BFF 必须拒绝未知 schema version。
- 前端可以兼容旧模拟事件直到真实 relay 完成，但新 Python stream 只能产生 v1。
