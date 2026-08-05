# 任务清单

| 状态 | 工作流 | 任务 | 验证方式 |
| --- | --- | --- | --- |
| Completed | 规划 | 检查既有 React Query、路由懒加载、Web Vitals 采集与产物体积。 | 已完成源码与构建记录检查。 |
| Pending | 基线 | 在修复后的采集链路上，按直接刷新收集关键路由的可比样本。 | 每路由不少于 10 个样本。 |
| Completed | 分析 | 用 bundle 可视化定位大 chunk 的依赖归属。 | `pnpm --filter ./apps/frontend analyze` 通过；报告已生成。 |
| Pending | 拆包 | 先将仅运维页面使用的 ECharts 与策略图依赖维持在独立异步 chunk，并评估 ECharts 按组件进一步缩减。 | 前端构建；比较产物体积。 |
| Completed | 首屏 | 改造政策库：图谱作为默认首屏优先加载，政策列表和分页转为低优先级。 | 已通过前端 build。 |
| Completed | 感知性能 | 实现可复用的 route/card-grid/list/document/graph 骨架屏，并先接入政策库。 | 已接入 policy graph/card-grid/list；ContentSkeleton 组件可复用。 |
| Pending | 渲染 | 对长列表和策略图实施虚拟化、视口裁剪或渐进渲染。 | 浏览器 Performance 录制；INP/LongTask 对比。 |
| Pending | 回归 | 比较优化前后每路由 P75 和请求数量，更新简历数据。 | 同条件 Web Vitals 与 API 聚合报告。 |
