# Stage 03 前端与 BFF 契约对齐

本文档用于让 `apps/frontend` 的页面、状态、API client 与 `apps/backend-bff` 的 Stage 03 模块保持一致。

前端仍按照现有架构写法组织：

```text
views/      页面入口和页面编排
features/   可复用业务能力
api/        BFF API client、SSE client、错误适配
store/      Zustand UI 状态和会话状态
types/      前端领域类型和 BFF 响应类型
components/ 通用 UI 与 Chat 组件
```

## 总体对齐原则

- 前端只调用 BFF，不直接调用 Python AI 服务。
- 前端类型以 BFF 契约为准，不直接绑定 Python raw `agent_state`。
- AI 私有推理、prompt、raw trace 不进入普通用户界面。
- 用户可见的是答案、引用、可靠性、公开进度阶段、政策来源和对话上下文。
- `workspace` 当前只是前端布局名称，不代表后端 `workspaces` 团队模块。Stage 03 不引入团队/多租户工作区。

## 模块映射

| BFF 模块 | 前端位置 | 前端职责 |
| --- | --- | --- |
| `chat` | `views/assistant`、`components/chat`、`api/endpoints/chat.api.ts`、`api/sse/chatStreamClient.ts`、`store/useChatStore.ts` | 发送问题、接收流式回答、展示 progress、answer、citations、reliability、取消生成 |
| `conversations` | `views/conversations`、`views/assistant`、`store/useConversationStore.ts` | 新建对话、对话列表、进入历史对话、加载消息上下文、重命名/归档 |
| `users/auth` | `views/public/login`、`views/public/register`、`store/useUserPreferenceStore.ts` | 登录态、当前用户、偏好设置；Stage 03 可先保留 mock/dev user |
| `cases` | `views/overview`、`views/materials`、`views/assistant/components/VisaStatusCard.tsx` | 申请事实、签证路线、已知信息、缺失信息、与对话上下文关联 |
| `policy` | `views/policy-library`、未来 `features/policy`、`api/endpoints/policy.api.ts` | 显示政策页面、父子关系、引用来源、知识图谱、只读来源状态 |
| `monitoring` | `views/operations`、`api/endpoints/monitoring.api.ts` | 展示 BFF 请求量、错误率、延迟、chat 状态、Python upstream 状态 |
| `health` | `views/operations`、`api/endpoints/health.api.ts` | 区分 BFF 健康、Python upstream 健康、政策来源可用性 |
| `python` | 无直接 UI | BFF 内部 client；前端不直接调用 |
| `audit` | 暂无用户 UI | 未来内部排查使用；Stage 03 不作为普通用户功能 |

## 路由对齐

现有前端路由基本可保留：

```text
/workspace/assistant
/workspace/conversations
/workspace/conversations/:conversationId
/workspace/materials
/workspace/policy-library
/workspace/review
/workspace/operations
```

与 BFF 模块关系：

- `/workspace/assistant` 对接 `chat`、`conversations`、`cases`。
- `/workspace/conversations` 对接 `conversations`。
- `/workspace/policy-library` 对接合并后的 `policy` 模块，不再面向用户展示“知识库管理”。
- `/workspace/operations` 对接 `monitoring` 和 `health`。

## Chat API 契约

前端建议把当前 `queryVisaAssistant()` 从 Python-style response 逐步迁移到 BFF-style response。

请求：

```ts
type ChatRequest = {
  question: string
  conversationId?: string
  caseId?: string
  knownFacts?: Record<string, unknown>
  selectedCategory?: string
}
```

响应：

```ts
type Citation = {
  id?: string
  sourceId: string
  title: string
  url: string
  policyPageId?: string
  category?: string | null
  sectionTitle?: string | null
  snippet: string
  score?: number
}

type AssistantResponse = {
  question: string
  answer: string
  citations: Citation[]
  retrievalCount: number
  conversation: {
    id?: string
    knownFacts: Record<string, unknown>
    missingFacts: string[]
    priorIntent?: string
    selectedCategory?: string
  }
  reliability: {
    status:
      | 'grounded'
      | 'partial'
      | 'needs_clarification'
      | 'insufficient_evidence'
      | 'failed'
    evidenceSufficiency?: string
    reflectionVerdict?: string
    checks: string[]
  }
  diagnostics?: {
    tokenUsage?: Record<string, number>
    failureStage?: string
    terminationReason?: string
  }
}
```

前端展示规则：

- `answer` 进入 `ChatMarkdown`。
- `citations` 进入引用列表和 InsightPanel。
- `reliability` 进入可靠性提示和 `/workspace/review`。
- `conversation.missingFacts` 可转成继续追问或补充信息入口。
- `diagnostics` 默认不在普通用户 UI 展示。

## Citation UI 与来源详情

前端需要支持两类 citation 显示：

1. 对话回答内或右侧 InsightPanel 中的引用卡片。
2. 点击引用后进入政策来源详情或 GOV.UK 原文。

引用卡片最小显示：

- 标题：`citation.title`
- 章节或分类：`citation.sectionTitle ?? citation.category`
- 证据片段：`citation.snippet`
- 来源链接：优先内部政策页，其次 GOV.UK URL

点击规则：

```text
if citation.policyPageId exists:
  open /workspace/policy-library?pageId=<policyPageId>
else if citation.url exists:
  open GOV.UK url in new tab
else:
  keep card visible and show source unavailable state
```

前端不需要自己解析 GOV.UK 页面层级。页面详情、父子关系和图谱关系通过 `policy` API 获取。

## SSE 契约

前端 SSE client 只解析 BFF 标准事件：

```ts
type ChatStreamEvent =
  | { type: 'progress'; stage: AgentProgressStage; label: string; detail?: string }
  | { type: 'message_delta'; delta: string }
  | { type: 'reliability_delta'; reliability: AssistantResponse['reliability'] }
  | { type: 'final'; response: AssistantResponse }
  | { type: 'error'; error: ApiError }
  | { type: 'done' }
```

流式显示规则：

- `message_delta`：只负责正文 answer 的流式显示。
- `progress`：显示 Agentic RAG 的公开阶段。
- `final`：接收完整 `AssistantResponse`，包括最终 `answer`、`citations`、`reliability`、`conversation`。
- 前端不要期待 `citation_delta`；引用在 final 后统一渲染。

公开进度阶段：

```ts
type AgentProgressStage =
  | 'queued'
  | 'understanding_question'
  | 'retrieving_evidence'
  | 'reviewing_evidence'
  | 'generating_answer'
  | 'checking_answer'
  | 'preparing_citations'
  | 'completed'
```

前端不展示：

- chain-of-thought
- prompt 原文
- raw tool arguments
- raw retrieval trace
- reflection 内部推理文本
- provider 原始 token log

## Conversations 需求

前端需要从 BFF 获得以下能力：

```text
POST   /api/conversations
GET    /api/conversations
GET    /api/conversations/:id
GET    /api/conversations/:id/messages
PATCH  /api/conversations/:id
```

前端状态分层：

- Server state：conversation list、message pages、conversation detail。
- UI state：当前选中 conversation、侧栏展开状态、草稿输入。
- URL state：`/workspace/conversations/:conversationId`。

## Policy 需求

前端 `PolicyLibraryView` 不再按“用户管理知识库”设计，而是按“用户查看政策”设计。

BFF API：

```text
GET /api/policy/pages
GET /api/policy/pages/:id
GET /api/policy/pages/:id/relations
GET /api/policy/graph
GET /api/policy/by-url
GET /api/policy/source-status
```

前端视图建议：

- 左侧：政策分类、搜索、筛选。
- 中间：政策页面列表或结构树。
- 右侧：页面详情、GOV.UK 链接、父子关系、引用入口。
- 图谱模式：使用 `PolicyGraph` 的 nodes/edges 显示页面关系。

普通用户不能：

- 创建知识库
- 删除知识库
- 切换知识库
- 重建索引
- 触发 GOV.UK 同步

## Monitoring / Health 需求

`OperationsView` 对接：

```text
GET /api/bff/monitoring
GET /api/bff/health
GET /api/python/health
GET /api/policy/source-status
```

旧接口 `/api/bff/metrics` 可以短期兼容，但前端新命名建议使用 `monitoring.api.ts`。

展示内容：

- 总请求数
- 错误率
- 平均延迟、P95 延迟
- chat completed/cancelled/timeout/upstream_error
- BFF/Python/Policy source 状态
- traceId 或 errorId

## 前端待办

- 新增或重命名 `api/endpoints/monitoring.api.ts`，逐步替代 `metrics.api.ts`。
- 新增 `api/endpoints/conversations.api.ts`。
- 新增 `api/endpoints/policy.api.ts`。
- 更新 `api/sse/chatStreamClient.ts`，只消费 BFF 标准 SSE 事件。
- 更新 `types/api.ts`，增加 `AssistantResponse`、`ChatStreamEvent`、`PolicyPage`、`PolicyGraph`、`MonitoringSnapshot`。
- 将 `PolicyLibraryView` 的文案和交互从“知识库管理”改为“政策查看/政策结构”。
- 将 Operations 中的 metrics 命名迁移为 monitoring。
