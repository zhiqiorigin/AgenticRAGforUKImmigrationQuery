# UKImmigrationCompass 前端面试向项目规划

## 1. 项目定位

UKImmigrationCompass 前端不应该只被包装成一个“聊天页面”，而应该定位为一个面向英国签证场景的 **AI 政策证据工作台**：

- 用户可以围绕签证政策提问，并得到带 GOV.UK 证据来源的回答。
- 用户可以管理申请材料、查看政策知识库、追踪回答可信度。
- 面试时重点展示：复杂业务建模、AI 产品交互、前后端契约、可观测性、可靠性与工程化能力。

当前前端已经具备工作台雏形：

- `Overview`：案件概览、入口卡片、关键指标。
- `Assistant`：基于 Agentic RAG / RAG 的政策问答。
- `Materials`：材料规划占位视图。
- `Policy`：政策页面、政策结构关系和引用来源视图。
- `Review`：回答可靠性检查视图。
- `Operations`：BFF 监控、健康检查、错误率和路由延迟视图。
- `InsightPanel`：常驻证据面板，展示 Agent 状态、校验结果和引用来源。

面试向升级的核心目标是：把这些视图从“静态展示”推进成可演示、可解释、可扩展的业务闭环。

## 2. 面试官会关注什么

面试视角下，这个项目需要证明你不只是会写 React 页面，还能处理真实产品里的复杂度：

| 关注点 | 需要体现的能力 | 在本项目中的落点 |
| --- | --- | --- |
| 业务抽象 | 能把复杂签证流程拆成清晰模块 | Case、Assistant、Materials、Policy、Review、Operations |
| AI 产品能力 | 能处理模型不确定性和引用可信度 | Agent 状态、澄清问题、证据引用、unsupported claims |
| 前端架构 | 状态分层、API 分层、组件边界清晰 | API client、types、store hook、feature-sliced 目录 |
| 工程质量 | 类型安全、错误处理、测试、构建质量 | TypeScript、ESLint、单测、E2E、CI |
| 用户体验 | 加载、空状态、错误态、响应式和可访问性 | skeleton、toast、移动端布局、键盘操作 |
| 性能意识 | 避免无效渲染，合理缓存和懒加载 | TanStack Query、memo、路由级 code splitting |
| 可观测性 | 能解释线上问题如何发现和定位 | BFF monitoring、请求耗时、错误率、trace id |

## 3. 核心功能闭环

### 3.1 政策问答闭环

这是项目最适合面试展示的主线。

用户流程：

1. 用户选择 `Agentic` 或 `RAG` 模式。
2. 用户输入签证政策问题。
3. 前端把问题、已知事实、上一次意图、签证类别传给 BFF。
4. 后端返回答案、引用、Agent 状态、校验结果。
5. 前端在聊天区展示回答，在右侧证据面板展示来源和可信度。
6. 如果 Agent 判断信息不足，前端突出展示下一步澄清问题。

建议补强功能：

- 支持流式回答，体现真实 AI 助手体验。
- 消息级 loading、失败重试、复制回答、复制引用。
- 引用卡片点击后高亮来源，至少能跳转外部 GOV.UK 链接。
- 根据 `needs_clarification` 自动生成“继续补充信息”的交互。
- 保存会话历史，刷新页面不丢失当前上下文。

面试亮点：

- 可以解释为什么 Agentic 模式需要维护 `known_facts`、`prior_intent`、`category`。
- 可以解释为什么 AI 回答不能只展示文本，还必须展示证据链和校验状态。

### 3.2 材料准备闭环

材料准备视图目前更像静态规划卡片，面试向可以升级为“申请材料任务板”。

用户流程：

1. 用户选择签证类型和申请人情况。
2. 系统生成材料清单，如护照、资金证明、CAS、关系证明、住宿证明等。
3. 用户逐项标记状态：未准备、准备中、已上传、需补充、已确认。
4. 系统根据缺失材料生成下一步行动建议。

建议功能：

- 材料 checklist，可筛选 `missing`、`ready`、`needs review`。
- 文件上传入口，与后端 documents/import jobs 对接。
- 上传进度、解析状态、失败原因展示。
- 材料完整度进度条。
- 按签证类别切换材料模板。

面试亮点：

- 展示复杂表单/任务状态建模能力。
- 展示“AI 生成建议 + 用户确认”的产品边界意识。

### 3.3 政策查看闭环

政策页面和引用来源是 RAG 产品可信度的根基，前端需要能展示“模型到底依赖了哪些 GOV.UK 政策资料”，但普通用户不管理知识库或索引任务。

用户流程：

1. 用户进入政策页面。
2. 查看 GOV.UK 政策页面列表、分类和搜索结果。
3. 查看单个政策页面的父级、子级、相关页面和 GOV.UK 原文链接。
4. 从 AI 回答的 citation 跳转到对应政策页面。
5. 在图谱视图中查看政策页面之间的结构关系。

建议功能：

- 政策页面列表：标题、来源 URL、分类、更新时间。
- 页面关系：父级页面、子级页面、相关页面。
- 知识图谱：nodes、edges、category、relationshipType。
- 来源状态：只读显示 GOV.UK 数据最后同步时间和索引可用性。
- 搜索与过滤：按政策类别、关键词过滤。

面试亮点：

- 可以解释 RAG 系统为什么需要政策来源可视化。
- 可以解释如何让非技术用户判断回答来源是否可靠，同时不让用户管理内部知识库。

### 3.4 回答可靠性闭环

这个视图适合把项目从普通 AI Demo 拉开差距。

用户流程：

1. 用户查看最近一次回答的校验结果。
2. 系统展示引用覆盖率、unsupported claims、verification checks。
3. 用户可以跳转回 Assistant 修正问题或补充信息。

建议功能：

- 将校验结果拆成明确指标：引用充分性、事实一致性、是否需要澄清、风险等级。
- 对 unsupported claims 使用醒目的错误态。
- 支持“只看有风险的回答”。
- 回答质量评分和解释。

面试亮点：

- 体现你理解 AI 应用的可靠性问题。
- 能讲清楚“回答生成”和“回答验证”为什么应该拆开。

### 3.5 运维观测闭环

`Operations` 视图是很好的工程化加分项，建议做成轻量可观测 dashboard。

建议功能：

- 请求总量、错误率、平均响应时间、P95 响应时间。
- 按路由展示请求次数、错误次数、平均耗时。
- 请求失败时在 UI 中显示可追踪的 error id / trace id。
- 支持手动刷新和自动刷新。

面试亮点：

- 可以说明你不仅关注页面效果，也关注线上稳定性。
- 可以解释 BFF 层在前后端协作中的价值：协议聚合、鉴权、错误归一化、指标采集。

## 4. 技术要点要求

### 4.1 当前技术栈

当前项目使用：

- React 19
- Vite 7
- TypeScript 5
- 原生 `fetch` 封装 API client
- 轻量自定义状态 hook
- CSS modules 风格的普通 CSS 文件组织
- Monorepo：`apps/frontend`、`apps/backend-bff`、`apps/backend-python`、`packages/*`

当前策略是合理的：先用轻量架构跑通产品闭环，再按复杂度引入更重的库。

### 4.2 面试向建议技术栈

建议在功能复杂度上来后逐步引入：

| 方向 | 建议选型 | 原因 |
| --- | --- | --- |
| 路由 | React Router | 支持多页面、URL 状态、深链分享 |
| Server State | TanStack Query | 缓存、重试、刷新、请求去重、乐观更新 |
| UI State | Zustand | 管理 active view、会话上下文、偏好设置 |
| 表单 | React Hook Form + Zod | 复杂表单校验和类型推导 |
| API 类型 | OpenAPI codegen | 与 BFF DTO 保持类型同步 |
| 测试 | Vitest + Testing Library + Playwright | 覆盖单元、组件、关键 E2E 流程 |
| UI 基建 | 设计 token + 通用组件层 | 保证视觉一致性和可维护性 |
| 可观测性 | monitoring + trace id + error boundary | 让问题可发现、可定位 |

不要一次性为了“看起来高级”引入所有库。面试时更好的表达是：当前项目刻意保持轻量，当以下问题出现时再引入对应工具。

### 4.3 状态分层要求

建议按三类状态设计：

- Server State：从 BFF 获取的数据，如 monitoring、policy pages、conversation history。适合 TanStack Query。
- Client UI State：当前视图、侧栏展开、选中的 citation、用户偏好。适合 Zustand 或局部 state。
- URL State：当前 case id、conversation id、active tab、filter。适合 React Router search params。

这样可以避免把所有状态塞进一个全局 store，降低组件耦合。

### 4.4 API 层要求

API 层需要做到：

- 统一配置 `VITE_BFF_URL`。
- 统一处理 HTTP 错误、网络错误、后端业务错误。
- 返回类型由 TypeScript 明确定义。
- 关键请求支持 abort，避免切换页面后继续 setState。
- 未来支持 OpenAPI 自动生成类型。
- 所有业务组件不直接调用 `fetch`，只调用 domain API 方法。

### 4.5 组件架构要求

建议继续沿用 feature-sliced 思路：

```text
src/
|-- app/                  # Provider、Router、全局错误边界
|-- api/                  # BFF API client
|-- components/           # 通用低层组件
|-- features/
|   |-- visa-assistant/   # 政策问答
|   |-- materials/        # 材料准备
|   |-- policy-library/   # 政策页面与政策结构
|   |-- review/           # 可靠性审查
|   `-- operations/       # BFF 观测
|-- store/                # 客户端状态
|-- types/                # 共享类型
`-- utils/                # 纯函数工具
```

拆分原则：

- route 只负责组合页面，不写复杂业务逻辑。
- feature 组件内部可以拥有自己的 UI 细节。
- shared component 不依赖具体业务类型。
- API 类型和 UI 展示类型需要分开，避免后端字段变化污染 UI。

### 4.6 UX 与可访问性要求

面试项目很容易只重功能，忽略体验。建议至少完成：

- 空状态：无会话、无引用、无 monitoring 数据时有明确提示。
- 加载态：按钮禁用、局部 skeleton、消息发送中状态。
- 错误态：网络错误、后端错误、无引用风险。
- 响应式：桌面三栏、平板两栏、手机单栏。
- 键盘可用：输入框回车发送、按钮 focus 样式、语义化 landmark。
- 长文本处理：引用 snippet、回答内容、路由 path 不撑破布局。

### 4.7 测试要求

建议覆盖以下最小测试集：

- API client：成功响应、错误响应、异常 payload。
- Store hook：提交问题、更新上下文、失败后恢复 loading。
- Assistant：输入问题、点击 sample question、发送按钮 disabled 状态。
- InsightPanel：渲染 citations、unsupported claims、verification status。
- E2E：打开工作台、发送问题、展示回答和引用。

面试表达时可以强调测试不是追求覆盖率数字，而是保护核心业务链路。

## 5. 分阶段建设流程

### Phase 0：修正现有基础问题

目标：让当前项目稳定、干净、可演示。

任务：

- 修正页面中已出现的中文乱码文案。
- 补齐空状态、错误态、加载态。
- 调整 `README` 与实际 React 19 技术栈一致。
- 跑通 `pnpm --filter ./apps/frontend build` 和 `lint`。
- 为 API client 和核心 hook 添加基础测试。

验收标准：

- 本地启动后可以完整演示 Overview -> Assistant -> Review -> Operations。
- 即使后端不可用，也能展示友好的错误提示。

### Phase 1：完成政策问答 MVP

目标：打造面试主演示链路。

任务：

- 对接 `/chat/agentic` 和 `/chat/rag`。
- 支持会话历史、本地持久化、重置会话。
- 展示 citations、agent state、verification checks。
- 增加消息失败重试、复制回答、复制引用。
- 对 `needs_clarification` 做明确视觉提示。

验收标准：

- 能从一个签证问题开始，展示回答、证据、校验、下一步澄清。
- 能解释 Agentic RAG 和普通 RAG 在 UI 状态上的差异。

### Phase 2：材料准备与政策查看

目标：让工作台从“问答工具”变成“签证申请辅助系统”。

任务：

- 材料 checklist 数据模型与 UI。
- 文件上传和状态追踪。
- 政策页面列表、页面关系和图谱视图。
- 搜索、过滤、排序。
- 只读来源状态，不开放知识库管理操作。

验收标准：

- 用户能看到自己还缺什么材料。
- 用户能看到 RAG 依赖哪些政策资料。

### Phase 3：可靠性与可观测性

目标：体现 AI 工程化和线上系统意识。

任务：

- Review 页面展示回答风险等级。
- Operations 页面支持自动刷新、健康检查和路由级耗时排序。
- ErrorBoundary 捕获页面级异常。
- API 错误展示 trace id。
- 添加 Playwright E2E。

验收标准：

- 能展示“回答是否可信”和“系统是否健康”。
- 面试时可以从一次失败请求讲到错误定位流程。

### Phase 4：高级体验与性能优化

目标：做出差异化体验。

任务：

- 流式回答和 markdown 渲染。
- 引用定位与来源高亮。
- 长回答虚拟列表或懒渲染。
- 路由级代码分割。
- 性能分析与渲染优化。

验收标准：

- AI 回答体验接近真实产品。
- 大量消息、长引用、复杂 monitoring 数据下页面仍然流畅。

## 6. 面试讲述路线

建议用这条故事线讲项目：

1. 背景：签证政策变化频繁，用户需要可信、可追溯的政策解释。
2. 问题：普通 AI 聊天会产生幻觉，所以前端必须把答案、证据、校验状态同时展示。
3. 架构：前端采用工作台结构，左侧导航、中间业务区、右侧证据面板。
4. 状态：把 server state、UI state、URL state 分层，避免复杂页面失控。
5. 可靠性：回答不仅生成，还会经过 citation 和 unsupported claims 检查。
6. 工程化：通过 BFF monitoring、类型契约、测试和错误边界保证可维护性。
7. 取舍：当前先保持轻量，等数据缓存、路由和复杂表单成为真实痛点后再引入 TanStack Query、Router、Zod 等工具。

## 7. 简历可写亮点

- 基于 React、TypeScript、Vite 构建 AI 签证政策工作台，支持 Agentic RAG 与普通 RAG 两种问答模式。
- 设计三栏式 Evidence Desk 交互，将 AI 回答、Agent 状态、政策引用和可靠性校验同时呈现。
- 封装 BFF API client 和领域类型，统一处理问答请求、monitoring 获取和错误反馈。
- 设计材料准备、政策查看、可靠性审查、BFF 运维观测等模块，形成完整业务闭环。
- 引入状态分层思路，区分服务端数据、客户端 UI 状态和 URL 状态，降低复杂页面耦合。
- 规划测试与可观测体系，覆盖核心问答链路、引用展示、错误处理和关键 E2E 场景。

## 8. 优先级建议

最高优先级：

- 修复乱码和基础体验问题。
- 强化 Assistant + InsightPanel 主链路。
- 补齐错误态、加载态、空状态。
- 增加核心测试。

第二优先级：

- 材料 checklist。
- 政策页面列表和图谱视图。
- Operations 自动刷新。
- 会话历史持久化。

第三优先级：

- 流式输出。
- 引用定位。
- OpenAPI codegen。
- 更完整的设计系统和 Playwright E2E。

最终目标不是堆功能，而是让面试官看到：你能围绕一个复杂 AI 业务场景，做出结构清楚、体验完整、工程可信的前端系统。
