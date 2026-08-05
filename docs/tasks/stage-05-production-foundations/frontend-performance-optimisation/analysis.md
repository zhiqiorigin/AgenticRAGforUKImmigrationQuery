# 构建产物分析（2026-08-03）

## 方法

新增开发期命令：

```powershell
pnpm --filter ./apps/frontend analyze
```

它以 Vite 的 `analyze` mode 运行 Rollup Visualizer，并写出
`apps/frontend/dist/stats.html`。该报告是本地构建产物，不应提交或部署。

## 结果

| Chunk | 产物大小 | gzip | 主要内容 | 结论 |
| --- | ---: | ---: | --- | --- |
| `index-BAX1lU57.js` | 550.23 kB | 185.16 kB | ECharts + zrender | 最大警告来源；仅由 Operations 监控图表使用。 |
| `index-D_ZX3KIV.js` | 193.17 kB | 49.15 kB | Sigma、Graphology、ForceAtlas2 | 策略图栈；已由 `PolicyGraphCanvas` 的 `React.lazy` 按需加载。 |
| `SafeMarkdown-*.js` | 161.95 kB | 49.25 kB | react-markdown、remark-gfm、rehype 生态 | 已独立于页面 chunk；保留，因为助手与政策内容需要安全 Markdown。 |
| `index-B2O5JgX2.js` | 440.41 kB | 140.69 kB | React/React DOM、Router、Axios、React Query、Zustand 和应用壳层 | 共享应用运行时；不能简单以 lazy 拆掉。 |

## 精确归因

- `OperationsCharts.tsx` 使用 `echarts/core`，并注册 Bar、Line、Grid、Tooltip
  和 CanvasRenderer；Rollup 仍产生 550 kB chunk，说明 ECharts/zrender 是第一
  优先级。
- `PolicyLibraryView.tsx` 已通过 `React.lazy` 加载 `PolicyGraphCanvas`，因此
  Sigma/Graphology 不进入普通政策列表的首屏。
- 当前路由级拆分是有效的；不应为了“chunk 数更多”把 React、Router、Axios 和
  React Query 拆为若干小包，这会增加首屏请求瀑布。

## 推荐改造顺序

1. Operations 页已是懒路由，因此 ECharts 不影响普通用户首屏；首先确认它是否
   使用了不必要的 ECharts 模块，必要时改为更细粒度的按需导入或轻量图表方案。
2. 保持策略图的组件级懒加载；在用户切换到“图谱”视图时再请求图数据和图谱库。
3. 不为共享运行时添加 `manualChunks` 规则，除非下一轮报告显示真实缓存或重复
   下载问题。
