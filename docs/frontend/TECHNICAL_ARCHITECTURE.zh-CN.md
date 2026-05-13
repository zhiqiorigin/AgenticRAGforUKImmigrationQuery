# Memora 前端技术架构与项目规范

## 1. 架构定位

Memora 前端定位为一个面向英国签证场景的 **AI 政策证据工作台**。它不是单一聊天页面，而是由 AI 对话、聊天记录、材料准备、政策知识库、可靠性审查、运维观测等模块组成的前端应用。

技术架构目标：

- 使用 React + TypeScript + Vite 构建现代单页应用。
- 使用 React Router 管理路由、页面结构和 URL 状态。
- 使用 Zustand 管理全局状态和跨模块交互状态。
- 使用 Axios 封装统一请求层。
- 使用 SSE 封装成熟稳定的 AI 流式对话能力。
- 使用 Tailwind CSS 建立统一样式体系。
- 使用 Layout / Views / Components 分层组织页面结构。
- 自研可组合 Chat 对话框组件，满足 AI 对话中的特殊展示和交互需求。

## 2. 最新技术栈

| 分类 | 技术选型 | 项目职责 |
| --- | --- | --- |
| 构建工具 | Vite | 本地开发、HMR、生产构建 |
| UI 框架 | React 19 | 组件化界面与交互 |
| 类型系统 | TypeScript | API 类型、状态类型、组件 props 约束 |
| 路由 | React Router | 页面路由、嵌套路由、URL 参数、权限入口 |
| 全局状态 | Zustand | 会话、用户偏好、布局状态、AI 对话状态 |
| 请求层 | Axios | REST 请求、拦截器、错误归一化、超时、取消 |
| AI 流式对话 | SSE | 处理大模型 token 流、增量渲染、断线、取消 |
| Markdown 渲染 | react-markdown + remark-gfm + rehype-sanitize | 渲染 LLM 返回的 Markdown、表格、列表、链接、代码块 |
| 国际化 | 自定义字典 + Zustand 偏好持久化，后续可迁移 i18next | 支持中英文界面、双语移民辅助场景 |
| 样式 | Tailwind CSS | 原子化样式、设计 token、响应式布局 |
| 表单校验 | React Hook Form + Zod | 复杂表单、材料清单、用户输入校验 |
| 测试 | Vitest + Testing Library + Playwright | 单元测试、组件测试、E2E 测试 |
| Mock | MSW | API mock、SSE mock、前端独立开发 |
| 包管理 | pnpm workspace | monorepo 多应用、多 package 管理 |

## 3. 推荐项目目录规范

目标目录结构：

```text
apps/frontend/src/
|-- app/
|   |-- App.tsx
|   |-- AppProviders.tsx
|   |-- router.tsx
|   `-- ErrorBoundary.tsx
|-- api/
|   |-- index.ts
|   |-- axiosClient.ts
|   |-- endpoints/
|   |   |-- chat.api.ts
|   |   |-- conversations.api.ts
|   |   |-- materials.api.ts
|   |   |-- policyLibrary.api.ts
|   |   `-- metrics.api.ts
|   |-- sse/
|   |   |-- chatStreamClient.ts
|   |   `-- streamParser.ts
|   `-- errors.ts
|-- layouts/
|   |-- RootLayout.tsx
|   |-- PublicLayout.tsx
|   |-- WorkspaceLayout.tsx
|   |-- Topbar.tsx
|   |-- Sidebar.tsx
|   `-- MainContent.tsx
|-- views/
|   |-- landing/
|   |   |-- LandingView.tsx
|   |   |-- components/
|   |   `-- index.ts
|   |-- overview/
|   |   |-- OverviewView.tsx
|   |   |-- components/
|   |   |-- hooks/
|   |   `-- index.ts
|   |-- assistant/
|   |   |-- AssistantView.tsx
|   |   |-- components/
|   |   |-- hooks/
|   |   `-- index.ts
|   |-- conversations/
|   |-- materials/
|   |-- policy-library/
|   |-- reliability-review/
|   `-- operations/
|-- components/
|   |-- ui/
|   |-- common/
|   `-- chat/
|       |-- ChatWindow.tsx
|       |-- ChatMessage.tsx
|       |-- ChatMarkdown.tsx
|       |-- ChatComposer.tsx
|       |-- ChatCitationCard.tsx
|       |-- ChatToolCall.tsx
|       |-- ChatReasoningBlock.tsx
|       `-- ChatStreamingIndicator.tsx
|-- features/
|   |-- assistant/
|   |-- conversations/
|   |-- materials/
|   |-- policy-library/
|   |-- reliability-review/
|   `-- operations/
|-- store/
|   |-- useAppStore.ts
|   |-- useLayoutStore.ts
|   |-- useChatStore.ts
|   |-- useConversationStore.ts
|   `-- useUserPreferenceStore.ts
|-- i18n/
|   |-- dictionaries.ts
|   `-- useTranslation.ts
|-- hooks/
|-- types/
|   |-- api.ts
|   |-- chat.ts
|   |-- conversation.ts
|   |-- domain.ts
|   `-- ui.ts
|-- utils/
`-- styles/
    |-- globals.css
    `-- tailwind.css
```

目录职责：

| 目录 | 职责 |
| --- | --- |
| `app/` | 应用入口、Provider、Router、全局错误边界 |
| `api/` | Axios 请求、SSE 客户端、错误模型、接口封装；通过 `index.ts` 作为统一导出入口 |
| `layouts/` | 公开门户、工作台、顶部栏、侧边栏、主体区域等页面骨架 |
| `views/` | 页面级内容区域，与路由一一对应 |
| `components/` | 小型通用组件、UI 原子组件、通用 Chat 组件 |
| `features/` | 业务模块逻辑，如 assistant、materials、operations |
| `store/` | Zustand store，管理全局和跨模块状态 |
| `i18n/` | 国际化字典、语言切换、翻译 hook |
| `hooks/` | 可复用 hooks |
| `types/` | API、领域模型、UI 状态类型 |
| `styles/` | Tailwind 入口和全局样式 |

## 4. Layout 架构规范

整个应用采用统一工作台布局：

```text
RootLayout
`-- WorkspaceLayout
    |-- Topbar
    |-- Sidebar
    `-- MainContent
        `-- Router Outlet / View
```

视觉结构：

```text
+----------------------------------------------------------+
| Topbar                                                   |
+--------------------+-------------------------------------+
| Sidebar            | Main Content                        |
|                    |                                     |
| - Overview         | 当前 view 的主体内容                 |
| - Assistant        |                                     |
| - History          |                                     |
| - Materials        |                                     |
| - Policy Library   |                                     |
| - Review           |                                     |
| - Operations       |                                     |
+--------------------+-------------------------------------+
```

Layout 规范：

- `layouts/` 只负责页面骨架，不写具体业务逻辑。
- `Topbar` 负责全局状态、用户入口、环境信息、快捷操作。
- `Sidebar` 负责主导航、折叠状态、路由跳转。
- `MainContent` 负责主体滚动区域、padding、响应式容器。
- 业务内容统一放在 `views/` 或 `features/` 中。
- Layout 状态，如侧边栏折叠、移动端抽屉打开，统一放入 `useLayoutStore`。

## 5. 网站设计结构

Memora 前端应设计成一个成熟的英国移民辅助产品，而不是普通聊天工具。整体体验建议拆成两层：公开门户页用于建立品牌感、解释价值和承接登录注册；登录后的工作台围绕“了解政策 -> 建立案件 -> AI 问答 -> 准备材料 -> 检查可靠性 -> 追踪系统状态”展开。

### 5.1 整站信息架构

建议包含 1 个公开门户入口和 8 个工作台主要界面：

```text
Public:
1. Landing                公开门户页

Workspace:
1. Overview               工作台首页
2. Assistant              AI 政策问答
3. Conversations          聊天记录
4. Case Profile           申请人案件档案
5. Materials              材料准备
6. Policy Library         政策知识库
7. Reliability Review     可靠性审查
8. Operations             系统运行监控
```

当前已实现：

- Overview
- Assistant
- Conversations
- Materials
- Policy Library
- Reliability Review
- Operations

建议新增：

- Case Profile

原因：英国移民辅助网站不能只靠一轮问答。用户的国籍、所在地、签证类型、家庭成员、资金情况、CAS/CoS、历史签证等事实会影响回答。需要一个明确的案件档案页承载这些结构化信息。

### 5.1.1 门户页是否需要

建议需要。原因是 Memora 面向的是英国签证和移民辅助，这类产品天然有信任门槛。用户在进入工作台前，需要先理解“这个系统能帮我做什么、是否可信、是否适合我的签证场景、登录后会得到什么”。门户页承担品牌、转化、解释和情绪建立，工作台承担实际操作，两者职责应分离。

门户页不应该只是空泛营销页，而是一个“可信的签证旅程入口”。它要在第一屏就让用户感受到英国 immigration / visa 场景，同时清楚提供登录、注册和进入工作台的入口。

推荐入口关系：

```text
/                     公开门户 Landing
/login                登录
/signup               注册
/workspace/overview   登录后的工作台首页
/workspace/assistant  AI 政策问答
```

未登录用户访问 `/workspace/*` 时跳转到 `/login`。已登录用户可以从门户页的主行动按钮直接进入 `/workspace/overview`。

### 5.2 全局 Layout

公开门户和工作台使用不同 Layout。

公开门户结构：

```text
PublicLayout
|-- PublicNavbar
|-- Landing main content
`-- PublicFooter
```

工作台桌面端结构：

```text
+--------------------------------------------------------------+
| Topbar                                                       |
| - 当前工作区名称                                             |
| - 语言切换                                                   |
| - 当前案件入口                                               |
| - 全局搜索 / 快捷动作                                        |
+-------------------+-----------------------------+------------+
| Sidebar           | Main Content                | Context    |
|                   |                             | Panel      |
| - Overview        | 当前页面主体内容            |            |
| - Assistant       |                             | 仅在需要时 |
| - Conversations   |                             | 展示证据、 |
| - Case Profile    |                             | 上下文、   |
| - Materials       |                             | 校验结果   |
| - Policy Library  |                             |            |
| - Review          |                             |            |
| - Operations      |                             |            |
+-------------------+-----------------------------+------------+
```

设计原则：

- Sidebar 只放导航，不放模式切换、上下文、监控数据。
- Topbar 放全局操作：语言切换、当前案件、搜索、用户设置。
- Main Content 放当前页面主任务。
- Context Panel 是辅助信息区域，不是每个页面都必须展示。
- Assistant 页面展示 Evidence Desk。
- Materials 页面可以展示材料完整度侧栏。
- Operations 页面可以不展示 Evidence Desk，而让主区域承载全部监控数据。

### 5.3 页面设计明细

#### 5.3.0 Landing 公开门户页

定位：公开门户页负责产品第一印象、品牌叙事、登录注册转化和进入工作台。它可以比工作台更炫酷，但仍应保持可信、清晰，避免变成与签证场景无关的通用 SaaS 模板。

第一屏建议：

- 品牌名：Memora
- 主标题方向：`Your UK visa evidence workspace` 或中文 `英国签证申请的 AI 证据工作台`
- 副文案：强调政策引用、案件事实、材料清单和可靠性检查，而不是承诺签证结果。
- 主行动按钮：`Start your case` / `开始建立案件`
- 次行动按钮：`Sign in` / `登录`
- 第一屏视觉：英国签证旅程的沉浸式插画或 3D 场景，例如护照、签证页、GOV.UK 风格引用卡、伦敦天际线、路线轨迹、材料清单浮层。

视觉元素建议：

- 英国 immigration / visa 元素：
  - 护照、签证 vignette、BRP/eVisa 抽象卡片。
  - GOV.UK citation card、policy update timeline、evidence checklist。
  - 伦敦地标可以做背景暗示，但不要喧宾夺主。
  - 使用“旅程路线图”表达从 eligibility 到 evidence review 的流程。
- 交互表现：
  - Hero 中间可以放一组会动的证据卡片：Policy, Case facts, Materials, Review。
  - 鼠标移动时路线线条、引用卡片、材料进度条做轻微视差。
  - CTA 下方可以做一个简短的 route selector：Student / Skilled Worker / Family / Visitor。

门户页内容结构：

```text
1. Hero
   - 品牌、主标题、副文案、Start / Sign in
   - 签证旅程视觉场景
2. Route Selector
   - Student、Skilled Worker、Family、Visitor
3. Evidence Workflow
   - Build case profile -> Ask with policy citations -> Prepare materials -> Review reliability
4. Trust Section
   - GOV.UK citations、unsupported claim checks、bilingual explanations
5. Product Preview
   - 工作台局部截图或仿真 UI，不展示虚假结果承诺
6. Footer
   - legal disclaimer、privacy、contact
```

重要限制：

- 不承诺“保证获签”。
- 不把自己包装成 Home Office 或 GOV.UK 官方服务。
- 明确提示 AI 辅助不能替代法律意见。
- 门户页可以强视觉，但登录后的工作台仍以效率、密度和可靠性为主。

#### 5.3.1 Overview 工作台首页

定位：用户进入网站后的总览页，回答“我现在处于什么状态、下一步该做什么”。

页面内容：

- 顶部欢迎区：
  - 当前产品名称：Memora Visa Helper
  - 一句话说明：英国移民政策和申请材料辅助工作台
  - 当前语言状态
- Case Snapshot：
  - 当前签证路线
  - 申请人所在地
  - 已知关键事实数量
  - 材料完成度
  - 最近一次 AI 回答可靠性状态
- Quick Actions：
  - Ask policy question
  - Build case profile
  - Prepare materials
  - Review latest answer
- Activity Summary：
  - 会话数量
  - 最近引用数量
  - 未解决澄清问题
  - 材料缺失数量
- Next Actions：
  - 根据当前案件状态给出 3-5 个下一步任务

不应该放：

- 大段说明文字
- BFF 低层监控
- 复杂表格

#### 5.3.2 Assistant AI 政策问答

定位：核心 AI 问答界面，用于政策解释、费用查询、材料要求、资格判断。

页面布局：

```text
Main:
  - Assistant Header
  - Mode Switch: Agentic / RAG
  - Suggested Questions
  - Chat Window
  - Chat Composer

Right Context Panel:
  - Case Context
  - Agent State
  - Verification
  - Citations
```

页面内容：

- Assistant Header：
  - 页面标题
  - 当前回答模式说明
  - 是否使用案件档案作为上下文
- Mode Switch：
  - Agentic：适合多轮澄清、工具调用、复杂判断
  - RAG：适合直接政策检索问答
- Suggested Questions：
  - 费用类问题
  - 材料类问题
  - 资格类问题
  - 澄清类问题
- Chat Window：
  - 用户消息
  - AI Markdown 回答
  - 代码块/表格/列表/链接
  - 引用 inline marker
  - 回答状态：streaming/completed/failed/cancelled
- Chat Composer：
  - 多行输入
  - Enter 发送，Shift+Enter 换行
  - 停止生成
  - 重新生成
- Evidence Desk：
  - 当前案件上下文
  - Agent intent
  - selected namespace
  - missing facts
  - verification checks
  - unsupported claims
  - GOV.UK citation cards

#### 5.3.3 Conversations 聊天记录

定位：管理历史会话，支持恢复上下文和复盘之前的政策判断。

页面内容：

- 会话列表：
  - 会话标题
  - 签证路线
  - 模式 Agentic/RAG
  - 消息数量
  - 最后更新时间
  - 最新可靠性状态
- 搜索与过滤：
  - 按关键词搜索
  - 按签证类别过滤
  - 按可靠性状态过滤
- 会话操作：
  - 新建会话
  - 重命名
  - 删除
  - 归档
  - 导出 Markdown

#### 5.3.4 Case Profile 案件档案

定位：收集和维护影响签证判断的结构化事实。

建议新增该页面。

页面内容：

- Basic Information：
  - 国籍
  - 当前所在地
  - 目标签证类型
  - 申请位置：境内/境外
- Immigration Facts：
  - 过往签证
  - 是否有拒签历史
  - 是否有 dependants
  - 当前身份到期时间
- Route-specific Facts：
  - Student：CAS、课程开始时间、资金证明
  - Skilled Worker：CoS、salary、SOC code、sponsor
  - Family：relationship、sponsor income、accommodation
  - Visitor：travel purpose、duration、funding
- AI Extracted Facts：
  - 从对话中自动提取的事实
  - 用户确认/修正入口
- Completeness Score：
  - 当前案件信息完整度
  - 缺失事实列表

设计重点：

- AI 可以提取事实，但必须让用户确认。
- 结构化事实会进入后续 Agentic 对话上下文。

#### 5.3.5 Materials 材料准备

定位：把政策要求转成可执行的材料清单。

页面内容：

- Material Progress：
  - 总完成度
  - 缺失材料数量
  - 需要复核数量
- Checklist Groups：
  - Identity and travel
  - Route evidence
  - Finance
  - Accommodation
  - Translations
  - Dependants
- Material Item：
  - 材料名称
  - 英文名称
  - 中文解释
  - 是否必需
  - 状态：missing / preparing / uploaded / needs review / accepted
  - 来源政策引用
  - 上传入口
- Upload Jobs：
  - 文件名
  - 解析状态
  - 失败原因
  - extracted metadata
- Export：
  - 导出材料准备报告
  - 导出 checklist

#### 5.3.6 Policy Library 政策知识库

定位：让用户和开发者知道 RAG 依赖了哪些政策资料。

页面内容：

- Namespace Overview：
  - family
  - student
  - work
  - visitor
  - settlement
- 每个 namespace 展示：
  - 文档数量
  - chunk 数量
  - 最后更新时间
  - 健康状态
- Document List：
  - GOV.UK 标题
  - URL
  - category
  - imported at
  - indexed status
- Import Runs：
  - queued / running / completed / failed
  - 错误详情
  - 重新导入按钮
- Search：
  - 按关键词搜索政策源
  - 按类别过滤

#### 5.3.7 Reliability Review 可靠性审查

定位：判断 AI 回答是否可以被用户采纳。

页面内容：

- Latest Answer Summary：
  - 问题
  - 简短回答摘要
  - 回答时间
- Reliability Score：
  - 总分
  - 风险等级
- Checks：
  - citation coverage
  - fee claim support
  - missing facts
  - unsupported claims
  - policy freshness
- Unsupported Claims：
  - claim text
  - 原因
  - 建议如何修正
- Citation Coverage：
  - 每个关键结论对应哪些引用
- Actions：
  - 回到对话继续澄清
  - 重新生成回答
  - 导出审查结果

#### 5.3.8 Operations 系统运行监控

定位：开发者/演示时展示系统可靠性，不服务普通用户主流程。

页面内容：

- Request Summary：
  - total requests
  - total errors
  - error rate
  - avg duration
  - max duration
  - P95/P99
- Route Metrics：
  - method
  - path
  - count
  - error count
  - avg duration
  - max duration
- AI Stream Health：
  - active streams
  - cancelled streams
  - stream failures
  - fallback to HTTP count
- Recent Errors：
  - trace id
  - route
  - message
  - time
- Refresh Controls：
  - 手动刷新
  - 自动刷新间隔

### 5.4 导航设计

Sidebar 顺序建议：

```text
Overview
Assistant
Conversations
Case Profile
Materials
Policy Library
Reliability Review
Operations
```

排序原因：

- Overview 是入口。
- Assistant 是核心使用场景。
- Conversations 是 Assistant 的历史延展。
- Case Profile 是对话上下文来源。
- Materials 是行动落地。
- Policy Library 和 Reliability Review 是信任体系。
- Operations 是工程监控，放最后。

### 5.5 页面视觉方向

建议将视觉风格拆成两套但共享同一设计 token：门户页负责品牌冲击力，工作台负责专业效率。

设计关键词：

- Workbench
- Evidence-first
- Calm professional
- Bilingual clarity
- Dense but readable
- UK visa journey
- Trustworthy but vivid

主题色建议：

- 主色：`Deep Teal`，建议 `#0F766E` 或 `#0B6F6A`。它比纯蓝更有现代感，也比红蓝英国国旗配色更克制，适合“可信、冷静、证据工作台”的定位。
- 深色文字 / 深底：`Ink Navy`，建议 `#102033`。用于导航、标题、深色按钮和工作台侧栏。
- 强调色：`Visa Coral`，建议 `#F9735B`。用于主 CTA、关键进度、路线高亮，呼应签证章、提醒和行动感。
- 辅助色：`GOV.UK Blue`，建议 `#1D70B8`。仅用于政策引用、外链、官方来源提示，不作为全站主色。
- 背景色：`Mist`，建议 `#F6F8FA`；卡片背景 `#FFFFFF`；边框 `#D8DEE6`。

门户页视觉方向：

- 可以使用沉浸式 Hero，但第一屏必须同时出现品牌、核心价值、登录/注册入口和进入工作台的行动按钮。
- Hero 背景建议是英国签证旅程场景：护照与签证页作为前景，伦敦天际线或 UK map route 作为背景暗示，叠加 policy citation 和 materials checklist UI。
- 避免大面积英国国旗红蓝直给；可以把红色作为行动强调，把蓝色留给官方引用，主视觉以 deep teal + ink navy 建立产品自有品牌。
- 图形语言建议使用“路线、证据卡、时间线、印章、材料进度”而不是飞机、云朵等旅游订票元素。

工作台视觉方向：

具体要求：

- 登录后的 Overview 不要做大面积营销 hero，要直接进入工作台。
- 卡片只用于独立信息块，不要卡片套卡片。
- 顶部栏保持轻量。
- 侧边栏只做导航。
- 对话页要突出 Chat 和 Evidence Desk 的关系。
- 材料页要像任务管理工具，清晰显示状态。
- 可靠性页要像审查报告，而不是普通列表。
- Operations 页可以更偏 dashboard。

### 5.6 移动端结构

移动端不能强行保留三栏。

推荐结构：

- Sidebar 收为抽屉导航。
- Topbar 固定在顶部。
- Main Content 占满屏幕。
- Context Panel 变成底部 sheet 或 tab。
- Assistant 页面底部固定输入框。
- Evidence Desk 通过“Evidence”按钮打开。

移动端 Assistant：

```text
Topbar
Mode switch
Chat messages
Composer fixed bottom
Evidence button -> bottom sheet
```

### 5.7 设计落地优先级

第一优先级：

- 新增公开门户 Landing，并建立 PublicLayout / WorkspaceLayout 分离。
- 重做 Sidebar，只保留导航。
- Assistant 页面明确 Chat + Evidence Desk。
- Overview 做成真正 dashboard。
- Materials 做成 checklist。
- Case Profile 新增为结构化档案页。

第二优先级：

- Conversations 增加搜索和过滤。
- Reliability Review 做成审查报告。
- Policy Library 接入真实文档列表。
- Operations 增加 stream health。

第三优先级：

- 移动端 bottom sheet evidence panel。
- 双语材料说明。
- 导出报告。
- 引用定位。

## 6. 路由架构

使用 React Router 管理页面路由。

推荐路由：

```text
/
|-- /login
|-- /signup
|-- /workspace
|   |-- /workspace/overview
|   |-- /workspace/assistant
|   |-- /workspace/conversations
|   |-- /workspace/conversations/:conversationId
|   |-- /workspace/materials
|   |-- /workspace/policy-library
|   |-- /workspace/review
|   `-- /workspace/operations
```

旧的扁平工作台路由也可以短期保留 redirect，避免开发阶段链接失效：

```text
|-- /overview
|-- /assistant
|-- /conversations
|-- /conversations/:conversationId
|-- /materials
|-- /policy-library
|-- /review
`-- /operations
```

路由规范：

- 页面级组件放在 `views/`。
- 路由配置集中在 `app/router.tsx`。
- `conversationId`、`caseId`、过滤条件等可分享状态放在 URL 中。
- 纯 UI 状态，如侧边栏展开、当前选中的 citation，可以放 Zustand。
- 大模块使用 `lazy` 做路由级代码分割。

推荐路由结构：

```tsx
createBrowserRouter([
  {
    path: '/',
    element: <PublicLayout />,
    errorElement: <ErrorBoundary />,
    children: [
      { index: true, element: <LandingView /> },
      { path: 'login', element: <LoginView /> },
      { path: 'signup', element: <SignupView /> },
    ],
  },
  {
    path: '/workspace',
    element: <WorkspaceLayout />,
    errorElement: <ErrorBoundary />,
    children: [
      { index: true, element: <Navigate to="/workspace/overview" replace /> },
      { path: 'overview', element: <OverviewView /> },
      { path: 'assistant', element: <AssistantView /> },
      { path: 'conversations/:conversationId', element: <AssistantView /> },
      { path: 'materials', element: <MaterialsView /> },
      { path: 'policy-library', element: <PolicyLibraryView /> },
      { path: 'review', element: <ReliabilityReviewView /> },
      { path: 'operations', element: <OperationsView /> },
    ],
  },
])
```

## 7. Zustand 状态管理架构

项目明确使用 Zustand 作为全局状态管理方案。

### 6.1 Store 拆分原则

不要把所有状态放进一个大 store。按领域拆分：

```text
store/
|-- useAppStore.ts              # 应用级状态
|-- useLayoutStore.ts           # layout、sidebar、viewport 状态
|-- useChatStore.ts             # 当前 AI 对话状态
|-- useConversationStore.ts     # 聊天记录、会话列表、当前会话
`-- useUserPreferenceStore.ts   # 用户偏好、本地设置
```

### 6.2 状态分类

| 状态类型 | 示例 | 存放位置 |
| --- | --- | --- |
| 应用状态 | 当前环境、全局 loading、全局错误 | `useAppStore` |
| 布局状态 | sidebar collapsed、mobile menu open | `useLayoutStore` |
| 当前聊天状态 | streaming、currentInput、draftMessage、selectedCitation | `useChatStore` |
| 会话状态 | conversation list、currentConversationId、messages | `useConversationStore` |
| 用户偏好 | theme、fontSize、chat display mode | `useUserPreferenceStore` |

### 6.3 Store 设计规范

每个 store 推荐包含：

- `state`：当前状态。
- `actions`：修改状态的方法。
- `selectors`：必要时提供派生选择器。
- `reset`：重置当前 store。

示例：

```ts
type ChatState = {
  mode: 'agentic' | 'rag'
  input: string
  isStreaming: boolean
  selectedCitationId?: string
  setInput: (value: string) => void
  setStreaming: (value: boolean) => void
  selectCitation: (id?: string) => void
}
```

使用规范：

- 组件只订阅自己需要的字段，避免无意义重渲染。
- 高频变化数据，如 token buffer，可先放 `ref`，再节流写入 store。
- 会话持久化可以使用 Zustand `persist` middleware。
- 用户偏好可以持久化到 localStorage，但需要版本号。
- Store 只保存可序列化状态，复杂请求实例不要放入 store。

## 8. Axios 请求层架构

REST 请求统一使用 Axios。

推荐结构：

```text
api/
|-- index.ts
|-- axiosClient.ts
|-- errors.ts
`-- endpoints/
    |-- chat.api.ts
    |-- conversations.api.ts
    |-- materials.api.ts
    |-- policyLibrary.api.ts
    `-- metrics.api.ts
```

### 7.0 API 统一导出入口

`api/index.ts` 是整个请求层的唯一对外入口。其他模块不直接从 `api/endpoints/*`、`api/sse/*` 或 `axiosClient.ts` 导入，而是统一从 `api` 导入。

目标：

- 对外隐藏请求层内部目录结构。
- 降低后续重构成本。
- 让 view、feature、store 的导入路径保持稳定。
- 避免业务组件绕过统一请求封装直接使用底层 client。

推荐导出方式：

```ts
export * from './endpoints/chat.api'
export * from './endpoints/conversations.api'
export * from './endpoints/materials.api'
export * from './endpoints/policyLibrary.api'
export * from './endpoints/metrics.api'
export * from './sse/chatStreamClient'
export * from './errors'
```

使用规范：

```ts
import { getConversations, streamChatMessage } from '@/api'
```

禁止：

```ts
import { getConversations } from '@/api/endpoints/conversations.api'
import { axiosClient } from '@/api/axiosClient'
```

### 7.1 Axios Client

`axiosClient.ts` 职责：

- 配置 `baseURL`，读取 `VITE_BFF_URL`。
- 配置 `timeout`。
- 请求拦截器注入 token、request id。
- 响应拦截器统一解包 `data`。
- 统一转换错误为 `ApiError`。
- 支持 `AbortController` 取消请求。

错误类型建议：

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

### 7.2 Endpoint 规范

业务接口不允许在组件中直接写 URL。

推荐：

```ts
export function getConversations() {}
export function getConversation(id: string) {}
export function createConversation(input: CreateConversationInput) {}
export function getBffMetrics() {}
```

组件调用 hooks 或 feature action，不直接调用 axios。

## 9. SSE 流式 AI 对话架构

AI 对话基于 SSE 进行流式输出。

### 8.1 为什么使用 SSE

AI 对话场景通常是服务端持续推送 token，前端持续渲染。SSE 相比普通 HTTP 更适合：

- 服务端单向推送。
- 文本流式响应。
- 实现简单，浏览器支持成熟。
- 比 WebSocket 更轻量，适合问答流。

由于原生 `EventSource` 不支持 POST body 和自定义 header，实际项目建议采用以下成熟方案之一：

- 使用 `@microsoft/fetch-event-source`，支持 POST、headers、AbortController。
- 或者使用 `fetch` + `ReadableStream` 自行解析 SSE。

推荐方案：`@microsoft/fetch-event-source`。

### 8.2 SSE 客户端封装

推荐文件：

```text
api/sse/
|-- chatStreamClient.ts
`-- streamParser.ts
```

`chatStreamClient.ts` 负责：

- 发起流式请求。
- 注入 token 和 trace id。
- 支持中止生成。
- 处理 retry。
- 暴露事件回调。

`streamParser.ts` 负责：

- 解析 `message_delta`。
- 解析 `citation_delta`。
- 解析 `tool_call`。
- 解析 `reasoning`。
- 解析 `final`。
- 解析 `error`。

推荐事件类型：

```ts
type ChatStreamEvent =
  | { type: 'message_start'; messageId: string }
  | { type: 'message_delta'; delta: string }
  | { type: 'citation_delta'; citation: Citation }
  | { type: 'tool_call'; toolCall: ToolCall }
  | { type: 'reasoning_delta'; delta: string }
  | { type: 'final'; response: QueryResponse }
  | { type: 'error'; error: ApiError }
  | { type: 'done' }
```

### 8.3 AI 对话常见问题与技术方案

| 问题 | 表现 | 解决方案 |
| --- | --- | --- |
| Markdown 未闭合 | 流式过程中列表、代码块、表格闪烁 | 建立 streaming markdown normalizer，渲染前补齐临时闭合 |
| LaTeX 未闭合 | 公式半截输出导致渲染错误 | 对 `$`、`$$` 做临时闭合或等待完整片段再渲染 |
| 网络中断 | 回答生成一半停止 | 支持 retry、失败状态、保留 partial answer |
| 用户取消 | 用户想停止生成 | 使用 `AbortController` 中止 SSE |
| 重复消息 | 重连导致 token 重复 | 使用 message id、sequence number 去重 |
| 响应过长 | 页面卡顿、滚动不稳 | token buffer + requestAnimationFrame 批量提交 |
| 自动滚动冲突 | 用户向上看历史时被拉到底部 | 只在用户接近底部时自动滚动 |
| 引用后到达 | 回答先出现，citation 后出现 | 消息模型支持渐进式补充 citations |
| 工具调用展示 | Agent 调工具时 UI 单调 | Chat 组件支持 tool call block |
| 敏感错误 | 后端错误栈泄漏 | ApiError 做用户文案和 debug detail 分离 |

### 8.4 流式渲染策略

不要每收到一个 token 就 setState 一次。推荐：

1. SSE 收到 delta 后写入内存 buffer。
2. 使用 `requestAnimationFrame` 或 50ms interval 批量 flush。
3. flush 时更新当前 assistant message。
4. final 事件到达后，用完整 response 覆盖最终消息。

这样可以减少高频渲染，提高长回答流畅度。

## 10. AI 对话与聊天记录架构

聊天系统需要区分“当前对话状态”和“历史会话数据”。

### 9.1 消息模型

推荐消息结构：

```ts
type ChatMessage = {
  id: string
  conversationId: string
  role: 'user' | 'assistant' | 'system' | 'tool'
  content: string
  status: 'sending' | 'streaming' | 'completed' | 'failed' | 'cancelled'
  createdAt: string
  citations?: Citation[]
  agentState?: AgentState
  toolCalls?: ToolCall[]
  error?: ApiError
}
```

### 9.2 会话模型

```ts
type Conversation = {
  id: string
  title: string
  mode: 'agentic' | 'rag'
  caseId?: string
  messages: ChatMessage[]
  createdAt: string
  updatedAt: string
}
```

### 9.3 聊天记录规范

- 当前会话 ID 放在 URL：`/conversations/:conversationId`。
- 会话列表由 `useConversationStore` 管理。
- 本地草稿按 conversationId 保存。
- 会话历史可以先本地持久化，后续对接后端。
- 删除会话、重命名会话、清空消息需要二次确认。
- 支持从历史会话恢复 Agent context。

## 11. 自研 Chat 对话框组件

由于本项目的对话框不是普通聊天框，需要展示引用、工具调用、推理片段、可靠性检查、特殊高亮，因此需要自研可组合 Chat 组件。

推荐组件：

```text
components/chat/
|-- ChatWindow.tsx
|-- ChatMessage.tsx
|-- ChatMarkdown.tsx
|-- ChatComposer.tsx
|-- ChatCitationCard.tsx
|-- ChatToolCall.tsx
|-- ChatReasoningBlock.tsx
|-- ChatMessageActions.tsx
|-- ChatStreamingIndicator.tsx
`-- ChatEmptyState.tsx
```

组件设计原则：

- `ChatWindow` 负责整体布局、滚动、空状态。
- `ChatMessage` 负责不同 role 的消息展示。
- `ChatMarkdown` 负责渲染 LLM 返回的 Markdown 内容。
- `ChatComposer` 负责输入、快捷键、发送、停止生成。
- `ChatCitationCard` 负责引用展示和点击联动。
- `ChatToolCall` 负责 Agent 工具调用过程展示。
- `ChatReasoningBlock` 负责可折叠的过程信息。
- `ChatMessageActions` 负责复制、重试、删除、反馈。

组合方式建议：

```tsx
<ChatWindow>
  <ChatWindow.Messages />
  <ChatWindow.Composer />
</ChatWindow>
```

避免把组件设计成大量 boolean props，例如 `showCitation`、`showToolCall`、`showReasoning`。更推荐用组合组件或 slot，让特殊能力按需插入。

### 11.1 Markdown 渲染规范

LLM 返回的回答内容默认按 Markdown 渲染，不能只使用纯文本 `pre-wrap`。推荐封装独立的 `ChatMarkdown` 组件，所有 assistant message 的正文统一经过该组件渲染。

推荐技术：

- `react-markdown`：Markdown 到 React 组件渲染。
- `remark-gfm`：支持 GitHub Flavored Markdown，如表格、任务列表、删除线。
- `rehype-sanitize`：过滤潜在危险 HTML，避免 XSS。
- `rehype-highlight` 或 `shiki`：代码块高亮，可后续加入。
- `remark-math` + `rehype-katex`：如果后续需要渲染 LaTeX 公式再引入。

`ChatMarkdown` 职责：

- 渲染标题、段落、列表、表格、引用、链接、代码块。
- 将链接统一设置为新窗口打开，并加上 `rel="noreferrer"`。
- 对代码块提供复制按钮。
- 对长表格提供横向滚动容器。
- 对流式输出中的未闭合 Markdown 做容错。
- 对危险 HTML 做 sanitize，不直接信任 LLM 输出。

推荐结构：

```text
components/chat/
|-- ChatMarkdown.tsx
|-- markdown/
|   |-- markdownComponents.tsx
|   |-- normalizeStreamingMarkdown.ts
|   `-- markdownPlugins.ts
```

流式 Markdown 处理要求：

- SSE 正在输出时，内容可能出现未闭合代码块、未闭合表格、未闭合链接。
- 渲染前先通过 `normalizeStreamingMarkdown(content, { isStreaming })` 做轻量修正。
- 如果检测到代码块 fence 数量为奇数，可以临时补齐 closing fence。
- 如果检测到 LaTeX 未闭合，可以先按纯文本展示，等待完整后再渲染公式。
- final 事件到达后，使用最终完整内容重新渲染，避免临时补齐污染最终结果。

示例：

```tsx
<ChatMarkdown
  content={message.content}
  isStreaming={message.status === 'streaming'}
/>
```

安全要求：

- 默认不允许 LLM 输出的原始 HTML 直接进入 DOM。
- 不使用 `dangerouslySetInnerHTML` 渲染模型内容。
- 外链需要明确 target 和 rel。
- 代码块复制只复制文本，不执行任何内容。

样式要求：

- Markdown 样式通过 Tailwind prose 或自定义 `chat-markdown` class 控制。
- 表格、代码块、引用块需要适配深色/浅色主题。
- 长单词、长 URL、长代码行不能撑破消息容器。

## 12. Tailwind CSS 样式规范

整个项目样式使用 Tailwind CSS。

推荐文件：

```text
styles/
|-- globals.css
`-- tailwind.css
```

Tailwind 规范：

- 基础颜色、间距、圆角、阴影写入 `tailwind.config`。
- 页面布局优先使用 Tailwind class。
- 高频复用样式沉淀为组件，而不是复制长 class。
- 复杂状态样式可以使用 `clsx` + `tailwind-merge` 封装 `cn()`。
- 禁止在业务组件里随意写 magic number。
- 响应式断点统一使用 Tailwind breakpoint。
- 全局滚动、字体、背景等放在 `globals.css`。

推荐工具：

- `clsx`
- `tailwind-merge`
- `class-variance-authority`

组件变体可以这样管理：

```ts
const buttonVariants = cva('inline-flex items-center justify-center', {
  variants: {
    variant: {
      primary: 'bg-slate-900 text-white',
      secondary: 'bg-white text-slate-900 border',
    },
  },
})
```

## 13. View 与 Component 规范

### 13.1 View

`views/` 放页面级主体内容，但不能把一个页面的所有内容都堆在单个 TSX 文件里。每个 view 推荐使用文件夹组织，页面内部再拆成局部组件、sections、hooks 和工具函数。

View 的职责：

- 对应一个路由页面。
- 组合 feature 组件。
- 读取 URL 参数。
- 调用业务 hooks。
- 不沉淀通用 UI。

示例：

```text
views/
|-- overview/
|   |-- OverviewView.tsx
|   |-- components/
|   |   |-- CaseSnapshotCard.tsx
|   |   |-- AssistantActivityCard.tsx
|   |   |-- CommandBoard.tsx
|   |   `-- NextActionsPanel.tsx
|   |-- hooks/
|   |   `-- useOverviewMetrics.ts
|   `-- index.ts
|-- assistant/
|   |-- AssistantView.tsx
|   |-- components/
|   |   |-- AssistantHeader.tsx
|   |   |-- QuestionSuggestions.tsx
|   |   |-- EvidenceDock.tsx
|   |   `-- AgentStatePanel.tsx
|   |-- hooks/
|   |   `-- useAssistantPage.ts
|   `-- index.ts
`-- operations/
    |-- OperationsView.tsx
    |-- components/
    |   |-- MetricsSummary.tsx
    |   |-- RouteMetricsTable.tsx
    |   `-- ErrorRateCard.tsx
    `-- index.ts
```

View 文件夹规范：

- `XxxView.tsx` 只做页面编排，不写大量 JSX 细节。
- `components/` 放该 view 私有组件，只服务当前页面。
- `hooks/` 放该 view 私有 hooks，如读取 URL、组装页面数据。
- `index.ts` 作为该 view 的导出入口。
- 当某个组件被多个 view 复用时，从 view 私有目录上移到 `components/common` 或对应 `features`。
- 当某段逻辑具备完整业务能力，如聊天、材料管理、政策库管理，应放入 `features/`，view 只负责引用和编排。

判断标准：

| 场景 | 放置位置 |
| --- | --- |
| 只服务单个页面的展示组件 | `views/<view-name>/components/` |
| 只服务单个页面的数据组装 hook | `views/<view-name>/hooks/` |
| 多个页面复用的通用 UI | `components/common/` 或 `components/ui/` |
| 多个页面复用的业务组件 | `features/<feature-name>/components/` |
| 完整业务流程和领域逻辑 | `features/<feature-name>/` |

### 13.2 Component

`components/` 放更小、更通用的组件。

组件分类：

```text
components/
|-- ui/          # Button、Input、Dialog、Tabs
|-- common/      # StatusPill、KeyValue、EmptyState
`-- chat/        # 通用 AI 对话组件
```

组件规范：

- 通用组件不依赖业务 API 类型。
- 组件 props 保持清晰，不堆积大量 boolean。
- 复杂组件使用组合模式。
- 组件内部只管理局部交互状态。
- 跨组件状态放 Zustand 或父层 feature hook。

## 14. Feature 业务模块规范

`features/` 放具体业务能力。

推荐结构：

```text
features/assistant/
|-- hooks/
|-- components/
|-- services/
|-- types.ts
`-- utils.ts
```

业务模块职责：

- `assistant`：AI 问答、SSE 消费、Agent 状态展示。
- `conversations`：会话列表、历史记录、重命名、删除。
- `materials`：材料 checklist、上传、状态追踪。
- `policy-library`：政策 namespace、文档、导入任务。
- `reliability-review`：回答验证、unsupported claims、风险等级。
- `operations`：BFF metrics、错误率、延迟监控。

## 15. 国际化规范

英国移民辅助网站天然需要国际化。前端需要同时服务：

- 中文用户理解英国签证政策。
- 英文政策原文和 GOV.UK 引用。
- 中英双语材料准备说明。
- 后续可能扩展到更多语言用户。

当前实现策略：

- 使用 `i18n/dictionaries.ts` 维护基础中英文字典。
- 使用 `useTranslation()` 获取 `t()`、当前语言和切换方法。
- 使用 Zustand `useUserPreferenceStore` 持久化用户语言偏好。
- Topbar 提供语言切换入口。

推荐规范：

- 所有导航、按钮、空状态、错误提示、页面标题都不直接写死文案。
- 业务数据，如 GOV.UK 政策标题和引用原文，默认保留原文。
- AI 回答语言由用户问题和系统设置共同决定。
- 材料准备页面可以支持“英文材料名 + 中文解释”的双语结构。
- 当文案规模变大后迁移到 `i18next`，并按模块拆分语言包。

推荐字典结构：

```text
i18n/
|-- dictionaries.ts
|-- useTranslation.ts
`-- locales/
    |-- en.ts
    `-- zh-CN.ts
```

## 16. 错误处理规范

错误分层：

| 错误类型 | 示例 | UI 处理 |
| --- | --- | --- |
| 网络错误 | 断网、DNS、连接失败 | 可重试提示 |
| 超时错误 | 请求超过 timeout | 提示稍后重试 |
| 业务错误 | 参数缺失、材料状态非法 | 表单或局部错误 |
| 鉴权错误 | token 失效 | 跳转登录或刷新 token |
| SSE 错误 | 流中断、解析失败 | 保留部分回答，允许重试 |
| 渲染错误 | 组件异常 | ErrorBoundary fallback |

AI 对话错误要求：

- 生成失败时保留用户问题。
- 如果已有 partial answer，不直接清空。
- 显示“重新生成”按钮。
- 如果用户主动停止，状态显示为 `cancelled`，不是 `failed`。
- 记录 trace id，方便后端排查。

## 17. 性能规范

AI 对话性能重点：

- SSE token 批量 flush，避免 token 级 setState。
- 长会话使用虚拟列表或分页加载。
- Markdown 渲染结果可按 message memo。
- 大型 view 使用 React Router lazy loading。
- 组件订阅 Zustand store 时只选择需要字段。
- 不在 render 中做大对象转换或复杂 filter/sort。
- 频繁事件使用 passive listener 或节流。

## 18. 测试规范

测试分层：

| 层级 | 工具 | 覆盖内容 |
| --- | --- | --- |
| 单元测试 | Vitest | parser、utils、store actions、API adapter |
| 组件测试 | Testing Library | ChatWindow、ChatComposer、InsightPanel |
| Mock | MSW | REST API、SSE stream mock |
| E2E | Playwright | 登录后进入工作台、发送问题、流式回答、查看引用 |

SSE 必测场景：

- 正常 token 流。
- final 事件。
- error 事件。
- 用户取消。
- 网络中断。
- 重复 event 去重。
- Markdown 半截输出。

## 19. 当前阶段实施优先级

第一阶段：架构落地

- 安装并配置 React Router。
- 安装并配置 Zustand。
- 安装并配置 Axios 请求层。
- 安装并配置 Tailwind CSS。
- 新建 `layouts/`、`views/`、`components/chat/` 目录。
- 将当前工作台拆成 Layout + View 结构。

第二阶段：AI 对话升级

- 封装 `chatStreamClient`。
- 定义 `ChatStreamEvent`。
- 实现 `ChatWindow`、`ChatComposer`、`ChatMessage`。
- 支持停止生成、失败重试、partial answer 保留。
- 支持引用卡片、Agent 状态、工具调用块。

第三阶段：聊天记录与全局状态

- 建立 `useChatStore`。
- 建立 `useConversationStore`。
- 支持会话列表、当前会话、历史恢复。
- 使用 URL 管理 `conversationId`。
- 支持本地持久化。

第四阶段：工程质量

- 加入 MSW mock。
- 加入 Vitest 和组件测试。
- 加入 Playwright 主链路测试。
- 完成错误边界和统一错误模型。

## 20. 面试版架构总结

可以这样总结：

> Memora 前端采用 React + TypeScript + Vite 构建，整体是一个 AI 签证政策工作台。路由使用 React Router，页面结构拆成 layouts、views、components 三层；全局状态使用 Zustand，分别管理布局、AI 对话、聊天记录和用户偏好；请求层使用 Axios 统一封装 REST API；AI 对话使用 SSE 进行流式输出，并封装独立的 chat stream client 处理 token、引用、工具调用、错误、取消和重试。由于对话框需要支持引用、Agent 状态、工具调用、推理片段和特殊动效，所以不会直接使用普通聊天 UI，而是自研可组合 Chat 组件。样式层使用 Tailwind CSS，通过设计 token 和通用组件保证整体一致性。
