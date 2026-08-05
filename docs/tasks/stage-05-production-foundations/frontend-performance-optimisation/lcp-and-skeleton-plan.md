# LCP 与骨架屏实施方案

## 已确定的策略

采用“首屏关键路径优先 + 非关键功能按意图加载 + 结构化骨架屏”的策略，而不做
全站 SSR，也不以 `manualChunks` 作为第一手段。

首个落地页面是政策库。产品确认图谱是默认首页，因此图谱数据和图谱依赖属于
该路由的首屏关键路径；当前问题是 `loadPolicies()` 同时请求政策列表、完整图谱
和后续列表页，使非关键列表工作与图谱竞争网络和主线程。

## Phase 1：政策库 LCP 改造（P0）

### 目标路径

```text
进入 /workspace/policies
  -> 立即渲染政策库页面壳与固定高度 GraphSkeleton
  -> 并行启动 /policy/graph 请求与 Sigma/Graphology 下载
  -> 用固定高度 GraphSkeleton 占位
  -> 图谱准备完成后原位替换
  -> 低优先级加载第一页政策列表和余下分页

用户切换“层级”
  -> 复用已缓存列表；若列表尚未完成，则显示 ListSkeleton
```

### 具体修改

1. 保持默认 `graph` 视图和 `?view=graph` 直达行为，不改变产品导航。
2. 将 `loadPolicies` 拆为 `loadPolicyGraph`、`loadInitialPolicyPage` 与
   `loadRemainingPolicyPages`；图谱优先执行，列表不再与图谱以 `Promise.all`
   争抢首屏资源。
3. 将 `PolicyGraphCanvas` 的 import loader 提取为可提前调用的函数，并在路由进入
   时与 `fetchPolicyGraph()` 同时调用；不能等待 API 返回后才触发 `React.lazy`。
4. 图谱仍由 React Query 的 5 分钟缓存保证同一会话内不会重复请求；图谱加载失败
   不阻塞层级列表和搜索功能。
5. 图谱节点选择详情时直接按节点 ID 请求详情，不依赖尚未完成的列表缓存。
6. 首屏图谱显示后，第一页列表进入低优先级任务；其余分页再进入空闲期后台任务。
   不支持 `requestIdleCallback` 的浏览器使用低优先级 `setTimeout` 回退。

## Phase 2：统一骨架屏组件（P0）

新增 `components/feedback/ContentSkeleton.tsx` 和共享样式，提供以下结构变体：

- `route`：工作区标题、工具栏、两列内容区域；用于路由 lazy 等待。
- `card-grid`：工作台卡片、政策分类卡片。
- `list`：会话、材料和政策条目。
- `document`：政策详情正文行与侧栏。
- `graph`：固定高度画布占位。

当前 `App.tsx` 没有统一 route loading fallback。实施 `route` 变体前必须验证
React Router lazy 的真实等待边界，并在 RouterProvider 或相应布局中显式接入；
不能把图谱的局部 `Suspense` fallback 当作全局路由骨架。

约束：

- skeleton 必须使用和最终内容一致的网格、间距与最小高度，避免以视觉优化换取 CLS。
- `aria-busy="true"` 配合简短 `aria-live="polite"` 状态文本；视觉装饰块
  使用 `aria-hidden`。
- `prefers-reduced-motion: reduce` 关闭 shimmer 动画。
- 大面积 skeleton 保持纯 CSS 且轻量；它改善等待感受，但也可能成为 LCP 候选，
  因此不以动画或复杂资源替代真实内容。
- 数据刷新保留旧内容并显示局部刷新态；只在“首次无数据加载”时显示整页骨架，
  避免每次 React Query 后台重新获取造成闪烁。

## Phase 3：其他页面（P1）

| 页面 | 首屏优先内容 | 延后内容 | Skeleton |
| --- | --- | --- | --- |
| 工作台 | 标题、当前申请、关键进度 | 最近活动、使用趋势 | card-grid |
| 智能助手 | 输入区、最近会话、当前可视消息 | 非可视历史消息、Markdown 增强 | list/message |
| 申请流程 | 当前步骤和字段 | 其它步骤、材料预览、导出 | route/document |
| 监控页 | KPI 卡片、API 表格 | ECharts 图表（进入视口后） | 已有卡片骨架扩展为 chart |

## 资源优先级规则

- 只对真正的 LCP 图片或关键字体使用 `preload` / `fetchpriority="high"`；不对
  路由 JS、图谱和图表滥用高优先级。
- 图片均声明 `width` / `height` 或 `aspect-ratio`；非首屏图片使用 `loading="lazy"`。
- 下一路由的预取仅在 hover/focus 或链接进入视口时进行，并在
  `navigator.connection.saveData`、2G/slow-2g 网络下关闭。
- ECharts、Sigma 和图谱数据均不预取；它们等待明确用户意图。

## 验收

1. 政策库首次打开优先请求 `/policy/graph`；政策列表不阻塞图谱首次可见。
2. 页面加载和图谱加载均无空白区域，且骨架与最终区域无明显布局位移。
3. 前端 build 通过；Network 面板确认请求时机；同条件采集 P75 LCP/FCP/CLS。
