# Memora 前端架构设计 (Frontend Architecture)

> 本文档定义了 Memora 前端工程的核心规范。设计目标是支撑 **长文档深度研读** 与 **高频学术交互** 场景。

## 1. 核心技术栈 (Tech Stack)

| 领域 | 选型 | 核心理由 (Why?) |
| :--- | :--- | :--- |
| **框架** | **Vite + React 18 + TS** | 极致的 HMR 开发体验；类型安全是重构的保障。 |
| **样式** | **Tailwind + Shadcn + Framer Motion** | 引入动画库实现 C 端级微交互；Shadcn 支持深度定制设计风格。 |
| **网络** | **Ky (Fetch) + TanStack Query** | 将“服务端状态”与“UI状态”彻底分离，自动处理缓存与去重。 |
| **PDF** | **react-pdf** | 提供底层 Canvas 访问能力，便于实现自定义高亮图层。 |
| **Markdown** | **react-markdown + Katex** | 必须支持 LaTeX 公式渲染，这是学术场景的刚需。 |

---

## 2. 状态管理策略 (State Strategy)

为了避免“牵一发而动全身”的性能问题，我们采用严格的**分层管理**：

1.  **Server State (服务端数据)** -> `TanStack Query`
    *   *内容*: 用户信息、知识库列表、对话历史.
    *   *优势*: 自动缓存、后台更新、乐观更新，避免 useEffect 滥用.
2.  **UI State (交互状态)** -> `Zustand`
    *   *内容*: Sidebar 折叠、PDF 缩放比、**高亮坐标**、分屏比例.
    *   *优势*: 细粒度更新，缩放 PDF 不会导致 Chat 组件重绘.
3.  **URL State (路由状态)** -> `React Router`
    *   *内容*: 当前文档 ID (`?docId=123`)、搜索关键词.
    *   *优势*: 页面可分享，刷新不丢失上下文.

---

## 3. 关键架构设计 (Core Architecture)

针对“学术研读”场景的三大核心挑战，设计如下解决方案：

### 3.1 视觉定位系统 (Visual Grounding System)
*   **挑战**: 后端返回的引用坐标 (PDF Point) 与前端屏幕像素 (Screen Pixel) 不一致，导致高亮错位。
*   **架构**:
    1.  **Layered Rendering**: 底层 Canvas (原文) + 中层 SVG (高亮) + 顶层 (交互)。
    2.  **Coordinate Adapter**: 引入坐标转换层，实时计算 `PDF Space` <-> `Viewport Space` 映射，适配各种 DPI 屏幕。

### 3.2 健壮流式渲染 (Resilient Streaming)
*   **挑战**: LLM 打字机输出时，LaTeX 公式 ($$...$$) 经常未闭合，导致渲染器崩溃或页面抖动。
*   **架构**:
    *   **Stream Normalizer**: 在渲染前增加预处理层，自动补全缺失的 Markdown/LaTeX 闭合标签，确保渲染树稳定。

### 3.3 类型安全自动化 (Automated Type Safety)
*   **挑战**: 手写 API 类型定义容易出错且难以维护。
*   **架构**:
    *   **OpenAPI Codegen**: 编译期自动拉取后端 Swagger，生成 TS 类型与 Requests Hooks。后端改 DTO，前端直接报错提示。

---

## 4. 目录结构 (Directory Structure)

采用 **按业务功能切分 (Feature-Sliced)** 的模式，拒绝“大杂烩”文件夹。

```text
apps/frontend/src/
├── app/                  # 全局入口 (Providers, Router)
├── features/             # [核心] 业务功能模块
│   ├── chat/             # 负责 RAG 对话 (UI, Markdown渲染, 消息流状态)
│   ├── pdf-viewer/       # 负责 论文阅读 (Canvas, 坐标转换, 高亮图层)
│   ├── knowledge-base/   # 负责 文件管理 (上传, 列表, 状态轮询)
│   └── auth/             # 负责 登录注册
├── components/           # 通用原子组件
│   ├── ui/               # Shadcn 基础组件 (Button, Input)
│   └── common/           # ErrorBoundary, PageLoading
├── lib/                  # 基础设施 (Axios封装, Utils)
└── types/                # 全局共享类型
```

---

## 5. 开发规范 (Standards)

*   **Linting**: ESLint + Prettier + Husky (提交前自动检查)。
*   **CSS**: 优先使用 Tailwind Utility Classes；复杂逻辑使用 `cn()` 合并。
*   **Git Flow**: `feat/` (新功能), `fix/` (修补), `chore/` (配置)。

---

## 6. 视觉与体验升级 (Design & UX Goals)

为了满足 **C 端用户** 对美感和流畅度的高要求，我们将超越传统的 B 端管理后台风格：

### 6.1 设计语言：Modern Academic (现代学术风)
*   **排版**: 严格区分 "UI 字" 与 "阅读字"。界面使用系统级 Sans-serif (Inter/SF Pro)，论文正文使用印刷级 Serif (Merriweather/Noto Serif)，营造高智感的阅读氛围。
*   **质感**: 拒绝死板的实色背景。适当引入 **Glassmorphism (毛玻璃)**、柔和阴影与渐变 Border，打造轻量化、呼吸感的界面。

### 6.2 交互动效 (Micro-Interactions)
*   **技术**: 集成 **Framer Motion**。
*   **场景**:
    *   **Page Transition**: 路由切换时的丝滑渐变，拒绝白屏闪烁。
    *   **Layout Animation**: 侧边栏折叠/展开时，内容区使用 `layout` 属性自动平滑过渡，而非生硬跳变。
    *   **Stream typing**: AI 回答时模拟真实的打字机光标律动，而非简单的文字追加。

### 6.3 细节打磨 (Polishing)
*   **骨架屏 (Skeleton)**: 数据加载时不显示 Loading 转圈，而是显示内容轮廓，维持视觉稳定性。
*   **Toast 系统**: 使用 `Sonner` 替代传统 alert，提供堆叠式、可撤销的精美通知。
