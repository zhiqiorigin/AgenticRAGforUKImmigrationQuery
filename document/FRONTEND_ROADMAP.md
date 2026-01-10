# Memora Frontend Roadmap (前端开发计划)

进度状态: [🔴 Not Started] [🟡 In Progress] [🟢 Completed]

## Phase 1: 基础设施搭建 (Infrastructure)
**目标**: 完成前端项目脚手架搭建，配置统一的 UI 规范与网络请求层。

- [ ] **1.1 项目初始化**
  - [ ] 构建工具: Vite + React + TypeScript.
  - [ ] 样式方案: TailwindCSS + Shadcn/ui (Radix UI).
  - [ ] 状态管理: Zustand (全局状态) + TanStack Query (服务端状态).
  - [ ] 路由管理: React Router v6.

- [ ] **1.2 网络层封装**
  - [ ] Axios/Ky 封装: 统一处理 Authorization Header 和 响应拦截.
  - [ ] API 定义: 基于后端 Swagger 导出或手写 TypeScript Interface.

- [ ] **1.3 核心 Layout 开发**
  - [ ] Sidebar 布局: 左侧导航 (知识库/对话/设置)，右侧内容区。
  - [ ] 响应式适配: 移动端适配基础。

## Phase 2: 知识库管理后台 (Expert Admin)
**目标**: 实现对 KnowledgeBase, Files, Jobs 的可视化管理。

- [ ] **2.1 知识库 (KB) 管理**
  - [ ] 知识库列表页 (Grid/List View).
  - [ ] 创建向导: 输入名称 -> 选择 Embedding 模型 -> 设置切片参数.
  - [ ] 知识库详情页: 展示统计信息 (文件数、向量数).

- [ ] **2.2 文件资产管理**
  - [ ] 文件上传组件: 支持多文件拖拽、上传进度条显示.
  - [ ] 文件列表: 分页、排序、按状态过滤 (处理中/完成/失败).
  - [ ] 删除确认: 级联删除提示 (删除文件会级联删除向量).

- [ ] **2.3 任务监控**
  - [ ] 异步任务状态轮询/WebSocket 推送.
  - [ ] 失败任务日志展示与重试按钮.

## Phase 3: RAG 对话与溯源 (Chat & Citation)
**目标**: 实现类似 Perplexity/ChatGPT 的流式对话体验，核心攻坚 **PDF 高亮溯源**。

- [ ] **3.1 聊天界面**
  - [ ] 消息流渲染: 解析 SSE 数据，打字机效果.
  - [ ] Markdown 渲染: 代码高亮、Latex 公式支持 (`react-markdown`, `remark-math`).
  - [ ] 历史记录管理: Sidebar 历史会话列表.

- [ ] **3.2 PDF 预览与引用高亮 (核心难点)**
  - [ ] **PDF 阅读器**: 集成 `react-pdf` 或 `pdfjs-dist` 的 Viewer.
  - [ ] **引用组件**: 解析后端返回的 `citations` 数组，展示页码标签 `[1]`.
  - [ ] **定位算法**: 
    - 方案 A (纯前端计算): 根据引用文本，在当前 PDF 页遍历 TextLayer 查找匹配坐标.
    - 方案 B (后端坐标): 如果后端实现了坐标提取，直接根据 `bbox` 绘制高亮矩形 (HighlightOverlay).
  - [ ] **交互**: 点击引用标签 -> PDF 滚动到指定页 -> 高亮对应段落.
