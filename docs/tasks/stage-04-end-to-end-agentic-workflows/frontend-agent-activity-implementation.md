# 前端 Agent Activity Timeline 实现记录

日期：2026-07-23

## 目标

将聊天界面的单一 `message.progress` 提示升级为与 `PublicAgentEvent v1`
同步的 Agent run/activity 时间线，同时保留旧 SSE 事件兼容、停止生成、引用、
可靠性说明、澄清问题和申请变更建议。

## 架构决定

### 1. 公开运行状态是消息的一部分

`Message.agentRun` 保存当前公开运行快照：

- `runId`、`lastSequence` 和 run terminal status；
- 有序 `activities`；
- 每项 activity 的 stage/tool kind、公开 name、label、detail 和状态；
- 首次与最近事件 sequence、时间戳。

该模型只保存公开事件，不保存 prompt、chain-of-thought、raw trace、工具参数、
retrieval chunks 或内部 agent state。

### 2. 事件归并独立于 Zustand 和 React

`features/chat/agentRun.ts` 是纯状态归并边界。它负责：

- 按 `activityId` 将 started 更新为 completed/failed/skipped；
- 保持 activity 首次出现顺序；
- 拒绝不同 `runId` 或非递增 sequence；
- 将 final/error 映射为唯一 run terminal status；
- 为客户端停止或旧接口降级提供显式结束函数。

因此 Store 只协调网络与消息更新，UI 只读取稳定快照。后续增加运行检查器、
移动端界面或持久化时不需要重新解析 SSE。

### 3. v1 原样进入 Store，旧事件继续兼容

stream parser 不再把 v1 activity 压缩成 legacy progress。v1 event 保留
`schemaVersion` 和完整 payload 进入 Store；旧 `progress`、`message_delta`、
`final`、`error`、`done` 仍按原逻辑处理。

### 4. 过程透明不等于展示思维链

界面只显示服务端公开 allowlist 中的用户可理解阶段与工具用途：

- 运行时自动展开，显示当前活动和有序历史；
- stage 与 tool 使用不同标签；
- 完成后折叠为“How this answer was prepared”；
- failed、cancelled、timed_out 保留可检查的终态；
- 不显示内部推理文本、检索内容、工具输入或调试 trace。

### 5. 可访问性策略

- 运行时只有当前简短状态使用 `aria-live="polite"` 与 `aria-atomic`；
- 完整历史不放入 live region，避免每个事件都重读全部活动；
- 完成态使用原生 `details/summary`，支持键盘展开；
- 动画遵循 `prefers-reduced-motion`。

## 主要文件

- `apps/frontend/src/types/api.ts`
- `apps/frontend/src/features/chat/agentRun.ts`
- `apps/frontend/src/api/sse/streamParser.ts`
- `apps/frontend/src/store/useChatStore.ts`
- `apps/frontend/src/components/chat/AgentActivityTimeline.tsx`
- `apps/frontend/src/components/chat/ChatMessage.tsx`
- `apps/frontend/src/components/chat/chat.css`

## 验证

- `pnpm --filter ./apps/frontend build`：通过。
- 桌面浏览器端到端隔离 smoke：通过。
  - v1 activity started/completed 可按同一 id 归并；
  - 运行时面板自动展开并显示当前状态；
  - stage/tool 可区分，公开 detail 正常显示；
  - final 后时间线折叠，最终回答和 GOV.UK citation 正常呈现；
  - 原生 summary 可用键盘/点击展开完整活动。
- 生产构建仍有既存的单 chunk 大于 500 kB 警告，本任务未增加依赖。

## 残余风险

- 尚未完成窄屏移动端浏览器 smoke。
- 当前 Python 主要产生真实 stage/tool lifecycle 与 final；状态模型已支持
  `answer_delta`，但 token-level 增量体验取决于 Python 后续输出能力。
- activity 随前端 Zustand 本地消息保存；服务端长期恢复与跨设备持久化属于
  Stage 05。
