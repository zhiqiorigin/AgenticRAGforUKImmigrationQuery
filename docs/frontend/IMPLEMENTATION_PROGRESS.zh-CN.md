# Memora 前端实现阶段记录

## 当前目标

基于新的技术架构，将 Memora 前端从单页轻量 Demo 升级为一个更成熟的英国移民辅助网站雏形。重点包括：

- React Router 路由架构
- Zustand 全局状态
- Axios 请求层
- SSE AI 流式对话封装
- Markdown 渲染
- Chat 对话框组件化
- Layout / Views / Components 分层
- 国际化基础能力
- 聊天记录与会话恢复

## Phase 1：技术栈与基础设施

状态：已完成

完成内容：

- 安装 `react-router-dom`
- 安装 `zustand`
- 安装 `axios`
- 安装 `@microsoft/fetch-event-source`
- 安装 `react-markdown`、`remark-gfm`、`rehype-sanitize`
- 安装 `tailwindcss`、`@tailwindcss/vite`
- 安装 `clsx`、`tailwind-merge`
- 配置 Vite Tailwind 插件
- 在 `index.css` 引入 Tailwind

验证：

- `pnpm --filter ./apps/frontend build` 通过
- `pnpm --filter ./apps/frontend lint` 通过

## Phase 2：项目目录与 Layout 架构

状态：已完成

完成内容：

- 新增 `src/app`
- 新增 `src/layouts`
- 新增 `src/views`
- 新增 `src/components/chat`
- 新增 `src/store`
- 新增 `src/i18n`
- 新增 `WorkspaceLayout`
- 新增 `Topbar`
- 新增新版 `Sidebar`
- 使用 React Router 组织页面路由

当前路由：

```text
/overview
/assistant
/conversations
/conversations/:conversationId
/materials
/policy-library
/review
/operations
```

## Phase 3：状态管理

状态：已完成

完成内容：

- `useLayoutStore`：管理布局状态
- `useChatStore`：管理 AI 对话输入、模式、流式状态、错误、metrics
- `useConversationStore`：管理聊天记录、当前会话、消息、上下文
- `useUserPreferenceStore`：管理语言偏好

当前能力：

- 支持创建会话
- 支持会话持久化
- 支持当前会话恢复
- 支持 Agentic context 保存
- 支持中英文语言偏好持久化

## Phase 4：API 与 SSE

状态：已完成基础封装

完成内容：

- 新增 `api/index.ts` 统一导出入口
- 新增 `axiosClient.ts`
- 新增 `chat.api.ts`
- 新增 `metrics.api.ts`
- 新增 `chatStreamClient.ts`
- 新增 `streamParser.ts`

当前策略：

- 优先请求 `/chat/{mode}/stream` SSE 接口
- 如果 SSE 不可用且没有收到 token，则回退到普通 `/chat/{mode}` HTTP 接口
- 支持 `AbortController` 停止生成
- 支持 partial answer 保留

后续建议：

- 后端补齐正式 SSE endpoint
- SSE event 加入 sequence number，前端做去重
- BFF 返回 trace id，前端错误面板展示

## Phase 5：AI Chat 组件

状态：已完成基础版本

完成内容：

- `ChatWindow`
- `ChatMessage`
- `ChatComposer`
- `ChatMarkdown`
- `ChatMessageActions`
- `normalizeStreamingMarkdown`
- `markdownComponents`

当前能力：

- 支持发送问题
- 支持停止生成
- 支持复制回答
- 支持 assistant Markdown 渲染
- 支持表格横向滚动
- 支持链接安全打开
- 支持代码块与 inline code 样式
- 支持流式 Markdown 临时补齐代码块 fence

后续建议：

- 增加代码块复制按钮
- 增加 syntax highlight
- 增加 LaTeX 渲染
- 增加 tool call block
- 增加 reasoning block
- 增加消息反馈功能

## Phase 6：业务页面

状态：已完成可演示版本

完成页面：

- Overview
- Assistant
- Conversations
- Materials
- Policy Library
- Reliability Review
- Operations

改进点：

- `views` 使用文件夹结构，不再要求一个页面写在单个 TSX 文件里
- Overview 已拆为 `CommandBoard`、`CaseSnapshotCard`、`AssistantActivityCard`
- Assistant 已拆为 `QuestionSuggestions` 和 Chat 组件
- 右侧 Evidence Desk 绑定当前会话最新回答

## Phase 7：国际化

状态：已完成基础版本

完成内容：

- 新增 `i18n/dictionaries.ts`
- 新增 `useTranslation`
- 支持 `en` 和 `zh-CN`
- Topbar 提供语言切换
- 关键导航、概览、对话输入、证据面板支持中英文

后续建议：

- 如果文案继续增多，迁移到 `i18next`
- 按模块拆分语言包
- 支持浏览器默认语言检测
- 支持政策原文英文 + 用户解释中文的双语阅读模式

## 当前验证结果

已执行：

```bash
pnpm --filter ./apps/frontend build
pnpm --filter ./apps/frontend lint
```

结果：

- TypeScript 构建通过
- Vite 生产构建通过
- ESLint 通过
- Vite dev server 前台启动成功，输出本地地址 `http://127.0.0.1:5173/`

注意：

- Vite 构建提示主 chunk 超过 500KB。原因是 Router、Markdown 渲染等依赖进入主包。后续可以通过路由级 `lazy` 拆包优化。
- 当前 SSE endpoint 假设为 `/chat/{mode}/stream`，如果后端暂未实现，会自动回退到普通 HTTP 问答接口。

## 继续成熟化建议

最高优先级：

- 后端实现正式 SSE endpoint
- 给 Chat 组件补充 tool call、reasoning、citation inline marker
- 将 Overview、Materials、Operations 继续拆出更多 view 私有组件
- 加入 MSW mock，支持没有后端时演示完整聊天流程

中优先级：

- React Router route-level lazy loading
- Operations 展示 P95/P99、trace id、错误详情
- Materials 接入文件上传和任务状态
- Policy Library 接入真实 namespace/document/import runs
- Reliability Review 接入真实评估结果

长期目标：

- 双语政策阅读模式
- 申请材料智能 checklist
- 签证费用与 IHS 计算器
- 证据引用定位和可信度评分
- 导出申请准备报告

