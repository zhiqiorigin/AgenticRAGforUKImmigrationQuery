# BFF Agent Stream Relay 实现记录

日期：2026-07-23

## 本任务结果

NestJS BFF 的 `/api/chat/agentic/stream` 已从模拟进度改为真实 relay Python
`PublicAgentEvent v1`。BFF 不再预先猜测 Agent 阶段，也不再把完整答案按 80 字符
切片伪装成 token stream。

## 请求链路

```text
Frontend SSE request
    |
    v
ChatController
    |  create AbortController
    |  prepare SSE headers
    v
ChatService.streamAgentic
    |  prepare conversation/case context
    |  resolve Python conversation id
    |  merge authorized case facts
    v
PythonAgentClient.streamAgentic
    |  parse exact v1 event shape
    v
ChatService protocol gate
    |  verify first event / runId / sequence
    |  map and persist final response
    v
ChatController writes unchanged safe v1 event frames
```

## 共享生命周期

普通 `agentic` 与流式 `streamAgentic` 现在共享三类内部操作：

- prepare：
  - conversation/case binding；
  - Python conversation id；
  - authorized case facts；
  - Python request DTO。
- complete：
  - `ChatResponseMapper`；
  - conversation messages；
  - case facts/missing facts；
  - monitoring completed；
  - audit completed。
- fail：
  - timeout/cancel/upstream/failed 分类；
  - monitoring；
  - audit failure。

这避免非流式和流式请求在 case、conversation、audit 或 monitoring 上产生不同结果。

## 协议校验

BFF 在 relay 前检查：

- 第一条 Python 事件必须是 `run_started`；
- 第一条 sequence 必须为 0；
- 后续 sequence 必须严格连续；
- 同一 stream 的 runId 不得改变；
- Python event parser 拒绝未知 schema、未知字段和未 allowlist 的 stage/tool；
- stream 必须以 `final` 或 `error` 结束。

如果 Python 在 `run_started` 之前失败，BFF 会生成：

```text
run_started(sequence=0) -> error(sequence=1)
```

如果已经收到有效事件后发生协议或网络错误，BFF 使用下一个 sequence 生成安全 error。

## Final response 边界

Python `final.response.agent_state` 含有供服务端诊断和评估使用的内部字段。BFF 不直接
relay 该对象。

正确顺序：

```text
Python final
    -> ChatResponseMapper allowlist
    -> save conversation exchange
    -> sync case facts
    -> monitoring/audit completed
    -> emit browser final
```

`run_trace`、`node_traces`、retrieval trace 和其他 raw agent state 不进入浏览器 final。

## Error 行为

Python 合法 terminal error 保留其公开 code/status/message。

BFF 自己生成的错误使用固定安全文案：

- timeout：`The assistant took too long to respond.`
- cancelled：`The request was cancelled.`
- upstream/internal：`The assistant could not complete this request.`

不会发送 Nest exception、Python raw response、stack 或服务地址。

## Client disconnect

Controller 监听 response close：

1. 记录 `client_disconnect`；
2. abort BFF request signal；
3. `PythonBackendClient` 将 signal 传播给 Python；
4. Python SSE generator 取消 Agent task并 rollback；
5. BFF 不再向关闭的 response 写 terminal event。

正常 response end 前设置 completed，避免把正常关闭误判为 client disconnect。

## SSE headers

- `content-type: text/event-stream; charset=utf-8`
- `cache-control: no-cache, no-transform`
- `connection: keep-alive`
- `x-accel-buffering: no`

## 验证

- ChatService/Python client/Controller 聚焦测试：11 passed。
- 完整 BFF Jest：15 suites、43 tests passed。
- BFF build：passed。
- Frontend build：passed。

覆盖：

- 真实 v1 relay；
- final mapper 与 raw agent state 隔离；
- conversation 保存；
- sequence gap；
- Python timeout terminal；
- upstream invalid event；
- client disconnect 与 abort signal。

## 当前限制

- Python 尚未产生 token-level `answer_delta`，因此 BFF 只 relay 当前真实 stage/tool
  lifecycle 和 final。
- 前端已保存并呈现完整 activity timeline；Python 增加真实增量输出后，无需修改
  timeline 状态模型即可直接显示 `answer_delta`。
- BFF conversations/cases 仍是固定用户与 in-memory；生产持久化属于 Stage 05。
