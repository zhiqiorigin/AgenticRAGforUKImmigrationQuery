# Stage 04 实施计划

## 总体方法

按“契约先行、纵向切片、真实端到端验证”推进。优先打通一个真实 Agent run，
再扩展 memory、申请流程和政策知识。每个 workstream 同时覆盖 Python、BFF、前端
及测试，避免分别完成后才发现契约不兼容。

## Workstream 0：冻结跨服务契约

定义并评审：

- `PublicAgentEvent`；
- `ConversationMemoryContext`；
- `ConversationSummary`；
- `ApplicationWorkflowProposal`；
- `ApplicationFlowTemplate v2`；
- `PolicyPageDetail/Section/Relation`。

输出应先落入任务文档或共享 DTO，再开始大规模 UI 实现。

## Workstream 1：真实 Agentic stream

Python：

- 在 graph/node/tool 边界发出内部 typed events。
- 建立 public event projector，过滤内部推理与敏感字段。
- 增加 `/api/chat/agentic/stream`。
- 支持 sequence、run id、取消、terminal event 与错误。

BFF：

- 使用 `PythonAgentClient.streamAgentic`。
- 真实 relay SSE，不再伪造 progress 或切片完整答案。
- 对 `runId + sequence` 做单调性检查和去重。
- final response 先经过既有 mapper，再执行 conversation/case 同步。
- 规范化 upstream error、timeout、cancel 和 client disconnect。

状态：已完成。实现记录见 `bff-agent-stream-relay-implementation.md`。

前端：

- 将单一 progress label 升级为 activity timeline。
- 显示当前阶段、工具用途、成功/失败和最终回答。
- 保持 citations、clarification、proposal 和停止操作可用。

## Workstream 2：Conversation Memory

- 加载 bounded recent turns。
- 设计滚动摘要 schema 与更新时机。
- memory projector 只选取用户消息和 assistant final answer。
- 明确排除 retrieval chunks、evidence pack、tool results、候选草稿和内部 trace。
- 区分 observed user fact、assistant inference、confirmed case fact。
- 将 recent turns、summary、case facts 作为独立字段进入 Agent runtime。
- 对新的政策问题重新检索，不把旧 final answer 当作当前 GOV.UK 证据。
- 增加纠正、route change、prompt injection、超长历史和 token budget tests。
- 提供历史对话摘要读取能力，供 UI 和流程生成使用。

Stage 04 复用 Python DB；BFF 生产 repository 在 Stage 05 实现。

## Workstream 3：历史总结到申请流程

- 新增 summary-to-workflow service/endpoint。
- 输出 typed proposal，而不是自由文本。
- 每个步骤、材料和高风险要求携带 citation 或明确标记待确认。
- 对比当前 application version，生成 add/update/remove/conflict changes。
- 前端扩展 proposal review，确认后才写入当前申请。
- 保留撤销或版本记录。

## Workstream 4：通用多签证申请流程

- 将 schema 升级为 v2，只加入三种验证模板真实需要的能力。
- 建立 component registry，不把 `component` 判断散落在页面中。
- 将 Student 模板迁移/验证到 v2。
- 新增 Skilled Worker、Family JSON 模板。
- 移除三种已支持 route 对 `LegacyProfileTab` 的依赖。
- 用相同 smoke suite 验证三种 route。
- 记录尚需专用组件或政策确认的差异。

## Workstream 5：政策数据库与知识界面

Python：

- 验证 JSONL importer 的 repeatability、更新和失败恢复。
- 保留/返回 sections、category path、topic 和更新时间。
- 增加结构化详情、关系和筛选 API。

BFF：

- 稳定 policy DTO、分页、错误和空数据行为。

前端：

- 构建知识导航 + section cards + relations + source metadata。
- 保留列表/树作为无障碍主控件；关系图只作为增强展示。
- 联通“询问 AI”和“与当前申请比较”。

## Workstream 6：端到端收口

至少验证以下旅程：

1. 创建固定用户的当前申请。
2. 发起 Agentic chat，看到真实阶段和工具状态。
3. 继续历史对话，回答能正确引用近期上下文且不泄漏旧 route。
4. 从历史生成申请流程 proposal，审核后更新申请。
5. 分别创建 Student、Skilled Worker、Family 流程并完成主要步骤。
6. 浏览数据库中的 GOV.UK 政策知识，并从政策页进入 AI/申请比较。

## Workstream 5.1：Policy Graph WebGL 迁移

Frontend dependencies:

- `sigma`
- `graphology`
- `graphology-layout-forceatlas2`

Implementation:

1. 将 BFF `PolicyGraph` 转换为 Graphology graph，建立稳定节点颜色、尺寸和初始位置。
2. 用 Sigma component 替换 prototype `PolicyGraphCanvas` 的 DOM/SVG renderer。
3. 将 renderer lifecycle、ForceAtlas2 worker、hover/focus、drag 和 camera 分拆为 hooks。
4. hover 使用 neighbor set 和 Sigma reducers，不复制或重建整张图。
5. click focus 只突出局部邻域，并保持 page node 进入站内详情。
6. drag 时暂停布局、更新 node coordinates，释放后平滑恢复。
7. 增加星空、星轨、进入和 focus 动画；对 reduced-motion 和低性能设备降级。
8. 保留现有 toolbar、search、Hierarchy mode 和 Policy detail drawer。
9. 删除不再使用的 prototype layout/types/rendering code。

Verification:

```powershell
pnpm --filter ./apps/frontend build
pnpm --filter ./apps/frontend lint
```

Browser smoke must cover initial entrance, hover neighborhood, focus/reset,
drag/release, zoom/pan, detail opening, hierarchy fallback, reduced motion,
mobile layout, and route cleanup.

## 推荐实施顺序

1. Workstream 0：event 与 memory contract。
2. Workstream 1：真实 stream 纵向切片。
3. Workstream 2：memory。
4. Workstream 3：summary-to-workflow。
5. Workstream 4：三种签证模板。
6. Workstream 5：政策知识展示。
7. Workstream 6：完整 E2E 与修复。

## 验证命令

```powershell
pnpm --filter ./apps/frontend build
pnpm --filter ./apps/backend-bff build
pnpm --filter ./apps/backend-bff test

cd apps/backend-python
python -m pytest
python -m app.evaluation.run_agent_system_eval
```

跨工作区契约稳定后运行：

```powershell
pnpm build
```

并执行浏览器 smoke，记录三种签证及完整工作区旅程。
