# UK VISA COMPOSS 前端技术架构

本文只描述 UK VISA COMPOSS 前端的工程架构、模块边界和技术实现约束。页面功能、页面结构和视觉方向请见 [INTERVIEW_FRONTEND_PLAN.zh-CN.md](./INTERVIEW_FRONTEND_PLAN.zh-CN.md)。Stage 03 与 BFF 的接口契约请见 [STAGE03_BFF_ALIGNMENT.zh-CN.md](./STAGE03_BFF_ALIGNMENT.zh-CN.md)。

## 1. 架构定位

UK VISA COMPOSS 前端是一个面向英国签证办理场景的 AI 证据工作台。它不是单一聊天页，而是围绕“案件事实、政策问答、材料准备、可靠性审查、运维观测”组织的单页应用。

架构目标：

- 使用 React + TypeScript + Vite 构建现代 SPA。
- 使用 React Router 管理公开页、工作台页和 URL 状态。
- 使用 Zustand 管理跨页面状态，如布局、聊天、会话、用户偏好。
- 使用 Axios 统一封装 REST API。
- 使用 SSE 支撑 AI 流式回答。
- 使用可组合 Chat 组件承载 Markdown、引用、工具调用和回答状态。
- 使用 `layouts / views / features / components / api / store` 分层，避免页面组件承担过多业务逻辑。

## 2. 技术栈

| 分类 | 技术 | 职责 |
| --- | --- | --- |
| 构建 | Vite | 本地开发、HMR、生产构建 |
| UI | React 19 | 组件化界面 |
| 类型 | TypeScript | API、状态、组件 props 类型约束 |
| 路由 | React Router | 页面路由、重定向、URL 参数 |
| 状态 | Zustand | 布局、聊天、会话、用户偏好 |
| 请求 | Axios | REST 请求、拦截器、错误归一化 |
| 流式回答 | `@microsoft/fetch-event-source` / SSE | POST 流式请求、取消、重连、事件解析 |
| Markdown | `react-markdown` + `remark-gfm` + `rehype-sanitize` | LLM 回答渲染与安全过滤 |
| 样式 | Tailwind CSS + CSS modules/files | 设计 token、响应式布局、页面样式 |
| 包管理 | pnpm workspace | monorepo 管理 |

## 3. 当前目录分层

当前前端目录以 `apps/frontend/src` 为根：

```text
apps/frontend/src/
|-- app/                 # Provider、router、错误边界、兼容重定向
|-- api/                 # Axios client、REST endpoints、SSE client
|-- components/          # 跨页面复用组件，包含通用 Chat 组件
|-- features/            # 可复用业务能力
|-- i18n/                # 字典和翻译 hook
|-- layouts/             # PublicLayout、WorkspaceLayout、Topbar、Sidebar
|-- routes/              # 路由适配组件
|-- store/               # Zustand stores
|-- styles/              # 全局样式、tokens、工作台样式
|-- types/               # API 与领域类型
`-- views/               # 页面级入口，与路由基本一一对应
```

分层职责：

| 层级 | 职责 | 约束 |
| --- | --- | --- |
| `app/` | 应用装配、路由、错误边界 | 不写具体页面业务 |
| `layouts/` | 公共门户和工作台骨架 | 只处理导航、顶部栏、主体容器 |
| `views/` | 页面编排 | 组合组件和业务能力，不沉淀通用逻辑 |
| `features/` | 完整业务能力 | 可被多个页面复用 |
| `components/` | 通用 UI 与 Chat 组件 | 不直接依赖页面私有状态 |
| `api/` | 请求和流式通信 | 对外提供稳定导出入口 |
| `store/` | 跨页面状态 | 只保存可序列化或清晰生命周期的状态 |
| `styles/` | 全局样式与 token | 避免页面内散落重复样式 |

## 4. 路由架构

应用分为公开门户和登录后工作台两层。

```text
/
`-- LandingView

/workspace
|-- /overview
|-- /assistant
|-- /conversations
|-- /conversations/:conversationId
|-- /materials
|-- /policy-library
|-- /review
`-- /operations
```

当前兼容旧路径：

```text
/overview          -> /workspace/overview
/assistant         -> /workspace/assistant
/conversations     -> /workspace/conversations
/materials         -> /workspace/materials
/policy-library    -> /workspace/policy-library
/review            -> /workspace/review
/operations        -> /workspace/operations
```

路由规范：

- 公开页使用 `PublicLayout`。
- 工作台页使用 `WorkspaceLayout`。
- 工作台默认入口为 `/workspace/overview`。
- 会话详情可以通过 `/workspace/conversations/:conversationId` 恢复到 Assistant 页面。
- 后续接入鉴权后，`/workspace/*` 应统一走鉴权守卫。

## 5. Layout 架构

应用存在两类 Layout：公开入口使用顶部导航，工作台内部使用侧边栏导航。两者不要混在同一个结构里描述。

公开入口结构：

```text
+--------------------------------------------------+
| Topbar / Public navigation                       |
+--------------------------------------------------+
| Landing / public route content                   |
+--------------------------------------------------+
```

工作台结构：

```text
+----------------+---------------------------------+
| Sidebar        | Main Content                    |
|                |                                 |
| Navigation     | Current route view              |
+----------------+---------------------------------+
```

职责划分：

- `PublicLayout`：承载公开入口页面，顶部导航由 Topbar / public navigation 负责。
- `WorkspaceLayout`：组合 Sidebar、主内容区和路由出口。
- `Topbar`：只用于公开入口或需要顶部导航的非工作台页面，不作为工作台主导航。
- `Sidebar`：工作台主导航，承载 Overview、Assistant、Conversations、Materials 等工作台入口。
- `Main Content`：只承载当前 view。
- 页面右侧上下文面板由具体 view 决定，例如 Assistant 的证据面板、Materials 的完整度面板。

## 6. View 架构

`views/` 中每个目录代表一个页面入口：

```text
views/
|-- landing/
|-- overview/
|-- assistant/
|-- conversations/
|-- materials/
|-- policy-library/
|-- reliability-review/
`-- operations/
```

View 编写规范：

- `XxxView.tsx` 只做页面编排。
- 页面私有组件放在 `views/<page>/components/`。
- 页面私有数据组装 hook 放在 `views/<page>/hooks/`。
- 多页面复用的业务能力上移到 `features/`。
- 多页面复用的展示组件上移到 `components/`。

判断标准：

| 场景 | 放置位置 |
| --- | --- |
| 只服务单个页面的展示组件 | `views/<page>/components/` |
| 单页面数据组装逻辑 | `views/<page>/hooks/` |
| 多页面复用的业务组件 | `features/<feature>/components/` |
| 多页面复用的通用 UI | `components/` |
| API 请求、SSE、错误处理 | `api/` |

## 7. API 架构

REST 请求统一通过 `api/` 封装。

```text
api/
|-- axiosClient.ts
|-- client.ts
|-- index.ts
|-- visaAssistantApi.ts
|-- endpoints/
|   |-- chat.api.ts
|   |-- conversations.api.ts
|   |-- health.api.ts
|   |-- monitoring.api.ts
|   `-- policy.api.ts
`-- sse/
    |-- chatStreamClient.ts
    `-- streamParser.ts
```

规范：

- 业务组件不直接拼 URL。
- endpoint 文件负责接口函数和接口类型。
- `axiosClient.ts` 负责 baseURL、timeout、拦截器和错误归一化。
- `api/index.ts` 作为稳定导出入口，减少跨层直接依赖内部文件。
- 请求取消统一使用 `AbortController`。

推荐错误模型：

```ts
type ApiError = {
  type: 'network' | 'timeout' | 'server' | 'business' | 'unauthorized'
  message: string
  status?: number
  code?: string
  traceId?: string
  detail?: unknown
}
```

## 8. SSE 流式回答架构

AI 回答使用 SSE。原因是签证政策问答需要持续输出正文 token 和公开进度状态，SSE 比普通 HTTP 更适合服务端单向推送。引用不单独流式输出，而是在最终 `final.response.citations` 中统一返回。

推荐事件模型：

```ts
type ChatStreamEvent =
  | { type: 'progress'; stage: AgentProgressStage; label: string; detail?: string }
  | { type: 'message_delta'; delta: string }
  | { type: 'reliability_delta'; reliability: AssistantResponse['reliability'] }
  | { type: 'final'; response: AssistantResponse }
  | { type: 'error'; error: ApiError }
  | { type: 'done' }
```

`progress` 只展示公开执行阶段，例如理解问题、检索证据、审查证据、生成回答、检查回答、准备引用。前端不展示 chain-of-thought、prompt 原文、raw tool arguments、raw retrieval trace 或 provider 原始 token log。

流式渲染规范：

- 不要每个 token 都触发 React state 更新。
- delta 先进入内存 buffer。
- 使用 `requestAnimationFrame` 或短 interval 批量 flush。
- final 到达后用完整 response 覆盖最终消息，并统一渲染 citations、reliability 和 conversation 状态。
- 用户取消时标记为 `cancelled`，不要当成 `failed`。
- 网络失败时保留 partial answer，并提供重试入口。

## 9. Chat 组件架构

AI 对话不是普通聊天框，需要支持：

- Markdown 回答。
- 政策引用。
- 工具调用过程。
- 回答状态。
- 停止生成和重试。
- 可靠性提示。

当前通用组件位于：

```text
components/chat/
|-- ChatWindow.tsx
|-- ChatMessage.tsx
|-- ChatMarkdown.tsx
|-- ChatComposer.tsx
|-- ChatMessageActions.tsx
|-- index.ts
`-- markdown/
    |-- markdownComponents.tsx
    `-- normalizeStreamingMarkdown.ts
```

组件约束：

- `ChatWindow` 负责整体布局、滚动和空状态。
- `ChatMessage` 负责不同角色消息展示。
- `ChatMarkdown` 统一渲染 assistant 正文。
- `ChatComposer` 负责输入、快捷键、发送、停止生成。
- 引用、工具调用和可靠性信息应通过组合组件或 slot 扩展，避免堆大量 boolean props。

Markdown 安全要求：

- 不使用 `dangerouslySetInnerHTML` 渲染模型输出。
- 使用 `rehype-sanitize` 过滤潜在危险 HTML。
- 外链统一设置 `target="_blank"` 和 `rel="noreferrer"`。
- 长 URL、长代码行和表格不能撑破消息容器。
- 流式输出中未闭合代码块或表格由 `normalizeStreamingMarkdown` 做临时容错。

## 10. Zustand 状态架构

当前 store：

```text
store/
|-- useChatStore.ts
|-- useConversationStore.ts
|-- useLayoutStore.ts
|-- useUserPreferenceStore.ts
`-- useVisaAssistantStore.ts
```

状态边界：

| Store | 职责 |
| --- | --- |
| `useLayoutStore` | 侧边栏、移动端菜单等布局状态 |
| `useChatStore` | 当前输入、流式状态、选中引用、当前对话 UI 状态 |
| `useConversationStore` | 会话列表、当前会话、历史消息、本地草稿 |
| `useUserPreferenceStore` | 语言、主题、显示偏好 |
| `useVisaAssistantStore` | 签证助手旧版或聚合状态，后续应逐步拆薄 |

规范：

- 组件订阅 store 时只选择需要字段。
- 高频 token buffer 不直接放 store。
- 持久化状态要有版本号。
- 请求实例、AbortController 等生命周期对象不要长期放入全局 store。
- Store action 内可以做轻量状态编排，复杂业务流程放 feature service/hook。

## 11. 国际化架构

当前使用：

```text
i18n/
|-- dictionaries.ts
`-- useTranslation.ts
```

规范：

- 导航、按钮、空状态、错误提示和页面标题不直接写死文案。
- GOV.UK 政策标题、引用原文和官方材料名默认保留英文。
- 面向中文用户的解释文案可以中英并列。
- 当文案规模变大时迁移到 `i18next`，并按模块拆分语言包。

## 12. 样式架构

样式入口：

```text
styles/
|-- tokens.css
|-- shell.css
|-- workspace-pages.css
|-- chat.css
|-- panels.css
`-- responsive.css
```

样式规范：

- 全局颜色、间距、字体、圆角沉淀到 token。
- 工作台样式以高密度、可扫描、克制为主。
- 页面私有复杂样式可以放在 view 自己的 CSS 文件中。
- 重复使用的视觉单元应组件化，而不是复制长 class。
- 按钮、状态标签、进度、引用卡片应保持一致的视觉语言。

## 13. 错误处理

错误分层：

| 类型 | 处理方式 |
| --- | --- |
| 网络错误 | 显示可重试提示 |
| 超时错误 | 提示稍后重试 |
| 业务错误 | 在表单或局部区域提示 |
| 鉴权错误 | 跳转登录或刷新 token |
| SSE 错误 | 保留 partial answer，允许重试 |
| 渲染错误 | 由 ErrorBoundary 兜底 |

AI 对话错误要求：

- 生成失败时保留用户问题。
- 已生成的部分回答不直接清空。
- 用户主动停止时状态为 `cancelled`。
- 错误对象中保留 trace id，便于排查。

## 14. 性能约束

- SSE token 批量 flush。
- 长会话后续应使用分页或虚拟列表。
- Markdown 渲染按 message memo。
- 大型页面可用 React Router lazy loading。
- Zustand selector 保持细粒度。
- 不在 render 中做大型 filter/sort/transform。
- 动画优先使用 transform 和 opacity。

## 15. 测试建议

优先覆盖高风险模块：

| 层级 | 重点 |
| --- | --- |
| 单元测试 | SSE parser、Markdown normalizer、API error adapter、store actions |
| 组件测试 | ChatWindow、ChatComposer、ChatMarkdown、Evidence panel |
| E2E | 进入工作台、发送问题、流式回答、停止生成、查看引用 |

SSE 必测场景：

- 正常 token 流。
- final 事件。
- error 事件。
- 用户取消。
- 网络中断。
- 重复 event 去重。
- Markdown 半截输出。

## 16. 后续架构演进

优先级建议：

1. 补齐 `api/index.ts` 的统一导出边界。
2. 将 `useVisaAssistantStore` 中过重的状态拆分到 chat、conversation、case profile 等明确 store。
3. 新增 Case Profile 页面后，把结构化案件事实作为 Assistant 和 Materials 的共享上下文。
4. 为 Assistant 的 Evidence Desk 抽象独立 feature，避免只绑定一个页面。
5. 为 SSE 和 Markdown normalizer 增加测试。
