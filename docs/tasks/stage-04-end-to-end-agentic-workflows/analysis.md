# Stage 04 当前实现分析

## 检查范围

- `apps/frontend/src/api/sse`
- `apps/frontend/src/components/chat`
- `apps/frontend/src/store/useChatStore.ts`
- `apps/frontend/src/store/useConversationStore.ts`
- `apps/frontend/src/features/application`
- `apps/frontend/src/views/application`
- `apps/frontend/src/views/policy-library`
- `apps/backend-bff/src/chat`
- `apps/backend-bff/src/conversations`
- `apps/backend-bff/src/python`
- `apps/backend-bff/src/policy`
- `apps/backend-python/app/api/chat.py`
- `apps/backend-python/app/core/agent_v2`
- `apps/backend-python/app/core/memory`
- `apps/backend-python/app/ingestion/govuk`
- Python conversation/message/source-document models

## 1. Chat 状态并非真实 Agent stream

前端已经通过 `fetchEventSource` 调用 `/chat/agentic/stream`，并能处理 progress、
message delta、final、error 和 done。

但是 BFF `ChatController.streamAgentic` 当前：

1. 先发送 queued、understanding、retrieving；
2. 调用阻塞式 `ChatService.agentic`；
3. Python 完整返回后再发送 reviewing、generating；
4. 把完整答案按 80 字符切片伪装为 delta。

`PythonAgentClient` 虽已有 `streamAgentic` 方法，但 Python `/api/chat` 没有
`/agentic/stream` endpoint，BFF controller 也没有消费该 generator。因此 UI
当前显示的是预设进度，不是 graph/node/tool 的真实状态。

## 2. Conversation Memory 有存储基础，但没有历史语义输入

Python 的 `ConversationMemoryService.persist` 已经写入 user/assistant message、
citations 和 agent state。`load` 只读取最后一条 assistant message 的：

- selected category；
- intent；
- extracted facts；
- asked missing facts。

`AgentV2Service.query` 调用 graph 时仍传入 `"messages": []`。这意味着：

- Agent 看不到用户与 assistant 的近期原始对话；
- 没有滚动摘要；
- 没有事实确认/纠正的生命周期；
- 没有 summary provenance；
- memory 主要是“上一轮状态继承”，不是完整多轮记忆。

Stage 04 的目标 memory projection 不应继续把 retrieval evidence 或完整
`agent_state` 当作历史证据注入下一轮。历史对话上下文应由用户消息和已发布的
assistant final answer 构成；raw citations、retrieval chunks、evidence pack、
tool results 和 node trace 留在单次 run 边界之外。final answer 只能用于保持对话
连续性，新的政策事实仍需重新检索验证。

BFF 维护另一个 in-memory conversation catalog，并把 BFF conversation id 映射到
Python conversation id。Stage 04 可以先在固定用户与现有 Python DB 下完成真实多轮
记忆；BFF catalog 的重启持久化留到 Stage 05。

## 3. 对话到申请已有 fact proposal，但不是流程总结

前端 `useChatStore` 会把 `agentState.extractedFacts` 交给
`proposeAssistantFacts`，并通过 `WorkflowProposalReview` 让用户审核。这是良好基础。

当前缺失：

- 对整段历史对话做结构化总结；
- 从 summary 生成 route/steps/materials；
- summary/proposal 的版本、来源和 citation；
- 冲突与 stale 检测；
- 对“事实建议”与“流程建议”的明确区分。

## 4. 申请流程存在两套路径

当前已有：

- 通用 `ApplicationFlowTemplate` schema；
- `import.meta.glob('./workflows/*.json')` 模板加载；
- 通用 `ApplicationFlowRenderer`；
- `student.json`。

但是 `templates.ts` 仍以 TypeScript 条件分支创建 Student、Skilled Worker、Family
的 fields/materials。`ApplicationView` 只有找到 JSON template 才使用新 renderer，
否则回退 `LegacyProfileTab`。

结论：组件方向基本正确，但配置层尚未统一。Stage 04 应保留通用 renderer，把
Skilled Worker、Family 迁移为 JSON 模板，并升级 schema 表达能力。每个签证独立
组件会造成布局、状态和审核逻辑重复，不建议采用。

## 5. GOV.UK 数据已经能入库，但结构化展示链路不完整

Python 已有：

- `GovUkRecord`，包含 category path、topic、text、sections 和更新时间；
- `GovUkImporter`，写入 `source_documents` 和 `document_chunks`；
- content hash 与 knowledge base/import run；
- documents list/detail API。

当前问题：

- `SourceDocumentResponse` 不返回正文、sections 或大部分 metadata；
- BFF relations 主要按同 category 推导，children 为空；
- graph 最多读取有限页面；
- 前端详情只能显示标题、关系数量和来源链接，不能阅读结构化政策内容。

因此 Stage 04 的重点不是重新发明存储，而是确认导入可靠性、保留结构字段、扩展
只读 API，并构建知识型界面。

## 架构风险

- 把 raw node trace 直接传前端会泄露内部推理、prompt 或敏感工具参数。
- 无限制历史消息会快速增加 token、延迟与成本。
- 模型总结若没有来源消息和用户确认，可能把历史 final answer 中的推断固化为申请事实。
- 把旧 final answer 当成当前政策证据会传播过时或错误结论，因此政策判断必须重新检索。
- 通用 schema 若过早追求覆盖所有 GOV.UK 表单，会成为难维护的低代码平台。
- 政策结构与 RAG chunk 不应混为同一前端展示模型；页面内容、关系和检索片段用途不同。
- Stage 04 使用 fixed user，只能证明产品流程，不能证明生产用户隔离。

## 当前进度判断

Stage 04 不是从零开始：每个工作流都有局部基础，但关键链路仍是模拟、双轨或只读
元数据。建议首先冻结真实 Agent event contract，因为它同时决定 Python、BFF、
前端和后续 memory/run 可观测性。

2026-07-23 已完成 `PublicAgentEvent v1` 第一项实现：

- 使用 `run_started/activity/answer_delta/final/error` 五类事件；
- `final/error` 是互斥的唯一语义终态；
- stage/tool 使用三端 allowlist；
- 事件不提供任意 `data` 字段；
- BFF exact-key validator 拒绝未知字段和内部工具名；
- Python 通过唯一 helper 输出 camelCase wire payload；
- 前端 parser 可兼容 v1，并暂时映射到现有单进度 UI。

这使下一项真实 streaming relay 可以直接围绕稳定协议实现。当前仍缺少 sequence
去重、倒序拒绝、Python graph event emitter 和前端 activity timeline。

## Python 真实 stream 实现反馈

2026-07-23 已完成 Python request-scoped emitter 与
`/api/chat/agentic/stream`：

- `ContextVar` 隔离并发 run，不向 policy/domain 层传播 transport 参数；
- 现有 graph node decorator 在真实执行前后发 stage lifecycle；
- 三个真实工具通过统一 decorator 发 started/completed/failed；
- 工具 query、arguments、results 和 exception 不进入公开事件；
- conversation memory flush 后先 commit，再发 final；
- error 和 client cancellation 均 rollback；
- graph run trace id 与 public runId 对齐。

完整回归第一次出现 2 项失败：给 `final_response` 增加内部 trace 改变了 evaluation
预期的 node 集合。修正方案是把 public lifecycle 与 internal diagnostic trace
拆成独立 decorator。修复后完整 Python 测试 474 项全部通过。

这次反馈进一步确认：UI 运行状态和内部评估 trace 虽然来自同一执行边界，但不能共享
同一个持久化 contract。下一项 BFF relay 必须保留这种隔离，并对 final response
使用既有 mapper，不能直接透传 Python raw agent state。

## BFF 真实 relay 实现反馈

2026-07-23 已完成 BFF `/chat/agentic/stream` 真实 relay：

- 删除 controller 模拟 progress 和 80 字符答案切片；
- Python stream event 先经过 exact-key parser，再检查 runId/sequence；
- sequence 跳号、runId 改变、缺失 terminal 均转为安全 upstream error；
- Python final 先经过 `ChatResponseMapper`，再保存 conversation、同步 case；
- raw run/node/retrieval trace 不进入前端；
- response close 通过 AbortSignal 传播到 Python；
- 普通与流式 chat 共享 prepare/complete/fail 逻辑。

实现前普通与流式调用复用了 `agentic()`，因此 controller 只能在阻塞式结果前后模拟
进度。本次把业务收口从 transport 中抽到 ChatService 后，SSE controller 只负责
连接与 frame 写入。完整 BFF 15 suites、43 tests 通过，前端 build 通过。

下一项应升级前端 store：保留完整 v1 activity list，按 activityId 合并状态，而不是
继续把 activity 压缩成单一 `message.progress`。

## Conversation Memory Context 实现反馈

2026-07-23 已完成 bounded recent memory 第一层：

- 数据库只投影 user message 与拥有非空 `agent_state` 的已发布 assistant final；
- citations、raw snippets、tool role、候选 assistant message 和完整 agent state 不进入
  graph payload；
- recent turns 受条数、单条字符和总字符硬限制；
- confirmed case facts 与 assistant-inferred conversation facts 分开表达；
- memory 使用独立 `conversation_memory` data channel，不进入 LangGraph 运行期
  `messages` 总线；
- 显式切换 route 时移除旧 route history、inferred facts 和 asked facts；
- route 不明确的短追问只允许使用最近的 route-bearing user message 补全检索问题；
- assistant final answer 保留为会话历史，但不能参与 retrieval query 构造。

测试发现 SQLite JSON `null` 无法仅靠 SQL `IS NOT NULL` 区分未发布候选回答，因此
最终回答判定移到 Python projection 层。测试同时发现同一次 flush 的 user/final
时间戳可能相同，已通过显式写入顺序和同时间戳 role 排序保证历史稳定。

完整 Python 回归 482 项通过，Ruff 通过。下一项是 rolling structured summary：
增加 provenance、纠正/失效、token budget 和 summary version，再把 summary 作为第三层
data channel 注入 graph。

## 验证基线

本次为阶段重构，仅检查代码和文档，没有修改运行时代码，也没有重新运行 build/test。
正式实现前先运行三端 focused baseline，并记录现有失败。

## Policy Graph WebGL 迁移分析（2026-07-25）

当前 `features/policy-graph` 已经有独立 feature 边界、Graph DTO adapter、自定义
布局和交互组件，但渲染器仍是绝对定位 HTML button 加 SVG line。节点拖动、缩放、
展开和 Fit 都由一个 300 行以上的 React 组件管理。持续力导向动画会迫使 React
高频更新坐标，并随着节点数量增长产生 DOM、布局和文本重绘压力。

现有 BFF graph contract 已足够支撑第一版 WebGL 前端迁移，不需要修改政策推理或
Python RAG。Graph 模式当前只有 root/category/page 三层；更深层 section/chunk
仍依赖后续结构化 policy API。

选型结论：

- Sigma.js 负责 WebGL node/edge rendering、camera、picking 和交互事件；
- Graphology 负责图数据、邻居查询和属性更新；
- `graphology-layout-forceatlas2/worker` 负责主线程外力导向布局；
- React 负责 mount/unmount、hover/focus/selection 产品状态和详情回调；
- 星空使用独立轻量 visual layer，不能把装饰节点混入政策 Graphology 数据；
- Hierarchy 保留现有 DOM 路径，弥补 WebGL 的键盘和 screen-reader 限制。

主要风险：

- ForceAtlas2 与直接拖动可能争抢坐标，需要明确暂停、拖动和恢复状态机；
- 每次 hover 若修改整个 graph 会产生不必要开销，应使用 reducer 和邻居集合；
- 星空粒子、发光和 labels 同时开启可能降低中低端设备帧率；
- WebGL context、Sigma instance、worker 和 animation frame 必须完整 cleanup；
- Sigma labels 的视觉样式与现有设计系统不同，需要显式字体、颜色和 hover renderer。
