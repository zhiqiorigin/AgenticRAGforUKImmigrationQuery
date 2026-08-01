# Python Agent Stream 实现记录

日期：2026-07-23

## 本任务结果

Python 已提供真实 `/api/chat/agentic/stream` SSE endpoint。运行状态来自实际 graph
node 和 tool execution boundary，不再由 BFF 根据等待时间猜测。

## 运行结构

```text
FastAPI stream endpoint
    |
    +-- create AgentRunEventEmitter(runId)
    +-- create background Agent task
    |      |
    |      +-- bind emitter with ContextVar
    |      +-- AgentV2Service.query(run_id=runId)
    |      +-- trace_node -> public stage lifecycle
    |      +-- tool decorator -> public tool lifecycle
    |      +-- conversation memory flush
    |      +-- database commit
    |      `-- emit final
    |
    `-- read emitter queue -> serialize camelCase -> SSE frames
```

## 为什么使用 ContextVar

Emitter 是 request-scoped runtime dependency。使用 `ContextVar` 有三个目的：

- 不把 emitter 参数加入每个 graph node、policy 和 tool service；
- 并发请求各自拥有独立 runId、sequence 和 queue；
- 非流式调用未绑定 emitter 时保持原行为。

事件逻辑只存在于 runtime decorator 和 API transport，不进入政策推理、retrieval
policy 或 prompt。

## Public lifecycle 与内部 trace 分离

现有 `trace_node` 同时负责内部 timing/token diagnostics。本任务在第一次完整回归中
发现：直接给 `final_response` 添加 `trace_node` 会改变 evaluation 对
`agent_state.node_traces` 的既有断言。

最终设计：

- 既有模型/政策节点继续使用 `trace_node`，同时在绑定 emitter 时发公开 lifecycle。
- `final_response` 使用 `trace_public_stage`，只发公开 UI 状态，不改变内部 trace。
- 工具使用 `trace_public_tool`，不输出 arguments、query、results 或 exception。

UI lifecycle 和 evaluation trace 是两个不同 contract，今后不得相互替代。

## Stage 映射

| Internal node | Public stage |
| --- | --- |
| `scope_decision` | `scope_check` |
| `scope_response` | `generating_answer` |
| `query_understanding` | `understanding_question` |
| `tool_dispatch` | `planning_response` |
| `evidence_review` | `reviewing_evidence` |
| `retrieval_reflection` | `reviewing_evidence` |
| `evidence_answer` | `generating_answer` |
| `critic` | `checking_answer` |
| `final_response` | `preparing_citations` |

未知 internal node 默认不公开。新增 node 必须显式加入安全映射。

## Tool 映射

当前允许公开：

- `route_search`
- `section_lookup`
- `fee_rule_lookup`

工具事件只包含 tool public name、started/completed/failed 和固定用户可见 label。
用户问题、检索 query、namespace、结果数量、chunks 和内部异常均不进入事件。

## 事务与终态

成功顺序：

```text
Agent result -> memory flush -> db.commit -> final event
```

失败顺序：

```text
exception/commit failure -> db.rollback -> safe error event
```

这保证客户端不会先收到 `final`，随后才发现对话没有保存。

客户端断开或关闭 generator 时：

1. 取消后台 Agent task；
2. Agent task 捕获 cancellation；
3. rollback 当前数据库事务；
4. 不保存伪 completed。

## 当前限制

- Python 已输出真实 stage/tool lifecycle，但当前模型调用仍返回完整 answer，
  尚未产生 token-level `answer_delta`。
- BFF controller 仍使用旧的模拟 progress；下一任务需要真正消费 Python stream。
- BFF 必须使用 `ChatResponseMapper` 转换 `final.response`，不能直接把 Python raw
  `agent_state` relay 给前端。
- BFF/前端的 `runId + sequence` 去重和倒序拒绝尚未实现。
- 当前 event queue 是内存 queue，但 graph recursion limit 为 50，且没有 token delta，
  单次 run 事件数量有明确上界。

## 验证

- 新增 emitter、node/tool lifecycle、脱敏、SSE、事务、错误和取消测试。
- 聚焦测试：20 passed。
- 完整 Python 回归：474 passed。
- 第一次完整回归发现 2 项 trace 语义回归；分离 public lifecycle 与 internal trace
  后已修复并全量通过。

