# Policy Knowledge Graph 实施细则

状态：完整 bootstrap 与 WebGL 层级展开已实施  
所属阶段：Stage 04 — End-to-end Agentic Workflows  
影响范围：`apps/backend-python`、`apps/backend-bff`、`apps/frontend`

## 2026-07-30 实施状态

- Python 已实现 `GET /api/policy-graph/bootstrap`，读取 active knowledge
  base 的全部 source documents，不再受 100 页上限影响。
- Bootstrap 返回 corpus identity、全部 topic/page nodes、validated parent、
  child count、depth 和 contains edges。
- 历史 metadata 只有在 parent 唯一、属于 level 2 且与 child 同 topic 时
  才建立 page-to-page 关系；否则安全回退到 topic。
- BFF `GET /policy/graph` 现在只代理和规范化 Python graph，不再用前
  100 页生成展示占位图。
- 前端索引完整 bootstrap，初始仅显示 root/topics，选择 topic 或 branch
  page 后展示其 direct children，并显示已索引 GOV.UK 页面数。
- 后续 GOV.UK 转换在修正污染 topic 时保留原 navigation suffix，并同步
  修正 `parent_category_id`、`category_path` 和 `category_path_ids`。

真实 active corpus 验证结果：479 page nodes、12 topic nodes、479 contains
edges、0 missing edge endpoints、0 multiple parents、0 unparented pages。

## 1. 功能目标

把当前 Policy Navigator 升级为类似 Obsidian Knowledge Graph 的可探索政策知识图谱：

```text
UK immigration policy
└── 12 topics
    └── GOV.UK category / policy page
        └── page section
            └── content chunk（仅在一个 section 被拆成多个 chunk 时显示）
```

初始画面只显示一个中心节点和 12 个 topic 节点。接口可以一次返回不含正文的基础导航树骨架，但前端仍按用户操作逐层绘制，不在首次渲染时把全部节点放上画布。

用户点击最底层内容节点后，在站内打开内容卡片或侧边抽屉，直接阅读已爬取的具体内容；“Open on GOV.UK”只是次级操作，不应把用户直接带离网站。

## 2. 当前系统审计

### 2.1 已有数据

本地 v2 语料当前包含：

- 505 条爬虫 category 记录；
- 478 个 GOV.UK 页面；
- 12 个官方 immigration topics；
- 2,644 个语义 section；
- `category_id`、`parent_category_id`、`category_level`；
- `topic_id`、`topic_name`、`topic_slug`；
- `category_path`、`category_path_ids`；
- `sections[].level/title/path/text`。

数据文件：

- `apps/backend-python/data/extraction/raw/govuk_pages_v2_categories.jsonl`
- `apps/backend-python/data/extraction/text/govuk_pages_text_v2.jsonl`

导入阶段已经把 topic、category path 和 sections 放入 `SourceDocument.metadata_json`。向量化阶段又把 `section_title`、`section_path`、`section_level`、`section_split_index` 放入 `DocumentChunk.metadata_json`。

因此不需要重新爬取才能完成第一版知识图谱；需要补的是结构化读取 API 和前端图形交互。

### 2.2 当前 Python API 的缺口

当前 `/api/documents` 只返回页面摘要：

- 不返回 `metadata_json`；
- 不返回正文；
- 不返回 sections；
- 不返回 chunks；
- 不提供 parent/children 查询；
- 单次最多返回 100 个页面。

数据库里有层级信息，但 API 没有把它暴露给 BFF。

### 2.3 当前 BFF 的缺口

当前 `GET /policy/graph`：

- 最多读取前 100 个页面；
- 只生成 `category → page` 两层；
- 没有中心 root 节点；
- 没有真实 topic/category parent chain；
- 没有 section/content 节点；
- `getPageRelations()` 把同一 category 的其他页面临时当作 related；
- `children` 永远为空。

BFF 当前生成的是展示占位图，不是真正的数据关系图。新实现中，图谱结构应由 Python 根据数据库数据产生，BFF 只负责 DTO 校验、字段规范化、超时和错误映射。

### 2.4 当前前端的缺口

`PolicyLibraryView.tsx` 已经有：

- 12 topics；
- 页面搜索；
- category 列表；
- page detail；
- parent/children/related 的界面位置；
- Ask AI / Compare with application 动作。

但是 Relations 模式目前仍是中心卡片加按钮网格，没有图布局、缩放、拖拽、逐层展开和内容节点。

## 3. 产品结构

### 3.1 节点类型

| 节点类型 | 用途 | 是否可展开 | 点击行为 |
| --- | --- | --- | --- |
| `root` | UK immigration policy | 是 | 展开/收起 12 topics |
| `topic` | 12 个官方政策主题 | 是 | 加载直接子 category/page |
| `category` | GOV.UK 爬虫分类节点 | 是 | 加载直接子 category/page |
| `page` | GOV.UK 页面 | 是 | 加载页面 section |
| `section` | Markdown H2/H3 等语义章节 | 视情况 | 单 chunk 时直接打开内容；多 chunk 时展开 |
| `chunk` | 最小内容块 | 否 | 打开站内内容详情 |

一个 section 只有一个 chunk 时，不再额外绘制 chunk 节点，避免重复层级。此时 section 本身就是可阅读的叶子节点。

### 3.2 边类型

| 边类型 | 默认显示 | 含义 |
| --- | --- | --- |
| `contains` | 是 | root/topic/category/page/section 的父子关系 |
| `related` | 否 | 跨树关联页面 |
| `source` | 否 | section/chunk 到 GOV.UK page 的来源关系 |

默认只绘制 `contains`，保证图谱是一棵容易理解的树。`related` 必须由用户通过工具栏打开，否则大量交叉线会把界面变成不可读的“毛线团”。

### 3.3 节点视觉

- Root：最大节点，主题深蓝。
- Topic：中等节点，品牌蓝。
- Category：较小节点，淡蓝。
- Page：白底蓝边节点。
- Section：浅灰蓝节点。
- Chunk：最小实心点。
- 已展开节点显示轻量外环。
- 当前选中路径提高亮度，非相关节点降低透明度。
- 标签显示在节点下方，限制两行，完整名称通过 tooltip 或详情卡查看。
- 节点大小可以表达 `childCount`，但必须设置最小和最大值，不能让 Work topic 因 190 个页面而压倒其他节点。

## 4. 核心交互

### 4.1 首次进入

1. 请求 graph bootstrap，取得 root、12 topics 和 category/page 的轻量树骨架。
2. 显示中心 `UK immigration policy`。
3. 显示围绕中心的 12 个 topic。
4. 首包可以包含约 500 个导航节点的 `id/parentId/label/type/childCount`，但不包含 section、chunk、正文、URL 或大段 metadata。
5. 前端只把 root + topics 放入当前可见图；其他导航节点保存在索引中，展开时再加入画布。
6. 不请求 2,644 个 sections 和正文。
7. 画布自动执行一次 `fit`，之后不因后台数据更新强行改变用户视角。

### 4.2 展开节点

1. 用户单击可展开节点。
2. 前端先从 bootstrap tree index 读取 category/page children。
3. 如果点击的是 page，才显示节点级 loading ring，并请求该 page 的 section outline。
4. 新节点从父节点位置展开，执行局部布局。
5. 二次点击已展开节点时收起其 descendants，但不删除缓存。
6. 再次展开时直接使用已缓存的 outline，不发起第二次请求。
7. 收起不应改变其他已展开分支的位置。

Topic 的直接子节点数量可能很大，特别是 `work-visas`。即使这些轻量节点已经存在于 bootstrap 索引，前端也应分批放入可见图，用“Show more”虚拟节点控制画布密度，不能一次把 190 个页面全部画出来。

### 4.3 展开缓存契约

缓存 key 使用：

```text
corpusVersion + nodeId + resourceType
```

其中 `resourceType` 为 `outline` 或 `detail`。

前端必须区分：

- `loaded`：数据是否已经获取；
- `expanded`：节点当前是否展开；
- `visible`：节点当前是否在画布中。

收缩节点只修改 `expanded/visible`，不修改 `loaded`，也不删除 `nodesById`、`edgesById` 和 outline cache。

再次展开时：

1. cache hit：直接恢复子节点和边；
2. cache miss：请求 BFF；
3. 同一节点已有请求进行中：复用同一个 Promise，不创建重复请求；
4. 上次请求失败：不缓存失败结果，允许再次尝试。

缓存失效条件只有：

- bootstrap 返回新的 `corpus.versionLabel` 或 knowledge base ID；
- 用户主动执行“Refresh policy data”；
- 服务端返回资源已失效；
- 当前页面会话结束且没有启用 session cache。

普通收缩/展开、切换 focus、切换 Graph/Hierarchy 模式都不能使缓存失效。

### 4.4 点击叶子节点

点击 section/chunk 后在站内打开详情抽屉：

- title；
- topic 与 category breadcrumbs；
- page title；
- section path；
- 已爬取正文；
- GOV.UK 更新时间/抓取时间；
- 来源状态；
- “Ask AI about this”；
- “Compare with my application”；
- “Open on GOV.UK”。

正文按受约束的 Markdown 渲染，并继续使用 `rehype-sanitize`。不渲染爬取内容中的任意 HTML、脚本或 iframe。

桌面端使用右侧 drawer；窄屏使用 bottom sheet。点击节点不直接打开 GOV.UK。

### 4.5 搜索

基础搜索可以直接针对 bootstrap tree index 执行，范围包含：

- topic；
- category；
- page title。

搜索结果返回完整 ancestor path。用户选择结果后：

1. 自动加载缺失的 ancestor chain；
2. 展开该路径；
3. 视图聚焦目标节点；
4. 高亮目标；
5. 更新 URL，允许刷新后恢复。

section title 和正文不在 bootstrap 中。用户切换到“Search content”时才调用服务端搜索接口；结果只返回命中的节点和 ancestor path，不直接返回几百个 chunk 正文。

### 4.6 URL 状态

建议使用：

```text
/workspace/policy?mode=graph&focus=<nodeId>&path=<encodedAncestorIds>
```

URL 只保存当前 focus 与路径，不保存所有节点坐标。展开集合可以保存在 sessionStorage，避免生成过长 URL。

### 4.7 图模式与层级模式

Canvas 图不是理想的无障碍 DOM。因此保留两个等价入口：

- `Graph`：Obsidian 式可视化；
- `Hierarchy`：可键盘和屏幕阅读器完整操作的树形列表。

两个模式共享同一份 controller、API cache、focus 和 URL 状态。Hierarchy 不是简化版数据，而是同一图谱的无障碍表达。

## 5. API 契约

### 5.1 Graph node

```ts
type PolicyGraphNodeType =
  | 'root'
  | 'topic'
  | 'category'
  | 'page'
  | 'section'
  | 'chunk'

type PolicyGraphNode = {
  id: string
  type: PolicyGraphNodeType
  label: string
  parentId: string | null
  depth: number
  childCount: number
  expandable: boolean
  topicSlug?: string
  pageId?: string
  sourceUrl?: string
  sectionPath?: string[]
  updatedAt?: string
}
```

ID 必须是服务端生成的 opaque ID。前端不能根据 label 或 URL 自行推导节点关系。

建议 ID 命名仅作为服务端内部实现：

```text
root:immigration-policy
topic:<topic-id>
category:<category-id>
page:<source-document-uuid>
section:<document-uuid>:<stable-section-key>
chunk:<document-chunk-uuid>
```

### 5.2 Graph edge

```ts
type PolicyGraphEdge = {
  id: string
  source: string
  target: string
  relationshipType: 'contains' | 'related' | 'source'
}
```

### 5.3 Bootstrap response

```ts
type PolicyGraphBootstrapResponse = {
  root: PolicyGraphNode
  nodes: PolicyGraphNode[]
  edges: PolicyGraphEdge[]
  corpus: {
    knowledgeBaseId: string
    versionLabel: string | null
    generatedAt: string
  }
}
```

Bootstrap response 包含：

- root；
- 12 topics；
- category/page 导航节点；
- `contains` edges；
- corpus version。

Bootstrap response 明确不包含：

- section/chunk nodes；
- content；
- source URL；
-完整 metadata；
- related edges。

当前语料的导航层级约 500 个节点，适合作为一次性、可压缩、可 ETag 缓存的只读树索引。BFF 和浏览器应按 corpus version 缓存，未变化时返回 `304 Not Modified`。

### 5.4 Page outline response

```ts
type PolicyGraphOutlineResponse = {
  pageId: string
  nodes: PolicyGraphNode[]
  edges: PolicyGraphEdge[]
}
```

Outline 只在用户展开 page 时请求，返回该页面的 section nodes；一个 section 有多个 split 时，可以同时返回其 chunk leaf metadata。Outline 仍不返回正文。

### 5.5 Leaf detail

```ts
type PolicyGraphNodeDetail = {
  node: PolicyGraphNode
  ancestors: PolicyGraphNode[]
  content?: string
  pageTitle?: string
  pageType?: string
  sourceUrl?: string
  sourceUpdatedAt?: string
  lastCrawledAt?: string
}
```

只有 page、section、chunk detail 才返回正文或来源信息。Bootstrap 和 outline 响应不携带大段正文。

### 5.6 Search response

```ts
type PolicyGraphSearchItem = {
  node: PolicyGraphNode
  ancestors: PolicyGraphNode[]
  matchedField: 'label' | 'path'
}
```

## 6. Python backend 实施

Python 是图谱层级与内容的事实来源。

### 6.1 新模块

建议新增：

```text
apps/backend-python/app/
├── api/policy_graph.py
├── schemas/policy_graph.py
└── services/policy_graph_service.py
```

### 6.2 第一版索引策略

第一版不必重新爬取，也不必立即增加 graph 数据表。

`PolicyGraphService` 可以按 active knowledge base 构建只读索引：

1. 读取 `SourceDocument` 的 id、title、url、category 和 metadata；
2. 根据 `topic_id/topic_slug` 建立 12 topics；
3. 根据 `category_path_ids/category_path` 重建 category parent chain；
4. 建立 category 到 SourceDocument 的对应关系；
5. Bootstrap 一次返回 root/topic/category/page 的轻量树索引；
6. 用户展开 page 时再查询该 document 的 `DocumentChunk`；
7. 按 `section_path/section_level` 分组生成 section；
8. 单 section 多 split 时再生成 chunk leaves；
9. 用户点击 leaf 时才读取并返回正文。

索引按 `knowledge_base_id + corpus/import version` 缓存。新 import 完成后使缓存失效。服务重启后允许重新构建。

这套方案适合当前约 478 页的规模，也避免在 Stage 04 引入不必要的数据库迁移。

### 6.3 后续物化方案

当语料规模明显增长，或 graph API 构建耗时不满足指标时，再增加只读 graph projection：

```text
policy_graph_nodes
policy_graph_edges
```

projection 只存关系、label、排序和 source reference，不复制正文。正文仍来自 `SourceDocument` / `DocumentChunk`。

### 6.4 Python endpoints

```text
GET /api/policy-graph/bootstrap
GET /api/policy-graph/pages/{page_id}/outline
GET /api/policy-graph/nodes/{node_id}
GET /api/policy-graph/search?q=&limit=
```

错误约定：

- node 不存在：404 `policy_graph_node_not_found`
- cursor 无效：400 `invalid_policy_graph_cursor`
- active corpus 为空：200 root + 空 topics，并返回 corpus status
- 数据关系损坏：跳过坏节点、记录结构化告警，不返回 500 泄露内部 metadata

### 6.5 数据一致性检查

导入或测试时验证：

- 12 个 topic ID/slug 唯一；
- 每个非 root 节点最多一个 `contains` parent；
- parent 存在；
- 不存在环；
- category path id 与 label 长度一致；
- document 属于一个有效 topic；
- section path 层级连续；
- chunk split index 在同一 section 内唯一；
- URL 与正文不为空；
- 无法解析的孤儿节点进入 `Uncategorised`，同时记录 import warning。

## 7. BFF 实施

BFF 不重建图谱，不读取 JSONL，也不包含政策层级推理。

### 7.1 DTO

新增显式 DTO：

```text
apps/backend-bff/src/policy/dto/
├── policy-graph-node.dto.ts
├── policy-graph-bootstrap.dto.ts
├── policy-graph-outline.dto.ts
├── policy-graph-detail.dto.ts
└── policy-graph-search-query.dto.ts
```

DTO 负责：

- node type allowlist；
- edge type allowlist；
- limit/query/node ID 校验；
- snake_case → camelCase；
- 丢弃 Python 未公开字段；
- 保持稳定的错误 code。

### 7.2 BFF routes

```text
GET /policy/graph/bootstrap
GET /policy/graph/pages/:pageId/outline
GET /policy/graph/nodes/:nodeId
GET /policy/graph/search
```

旧的 `GET /policy/graph` 可以在迁移期继续存在；前端切换到 bootstrap 后删除旧的浅层 mapper。

### 7.3 超时与缓存

- Bootstrap/outline/search：使用现有 Python client timeout。
- Detail：与普通 document detail 使用相同 timeout。
- Bootstrap 必须支持 ETag/corpus version 缓存。
- Outline response 可按 `corpus version + pageId` 缓存。
- BFF 可以发送 `Cache-Control: private` 与 ETag，但前端仍必须拥有页面会话级缓存，不能依赖浏览器一定命中 HTTP cache。
- Python unavailable：映射为稳定的 503 `policy_graph_unavailable`。
- 不在 BFF 内静默返回假图或静态 12-topic 数据。

### 7.4 BFF 测试

- bootstrap DTO 映射与 ETag；
- page outline 映射；
- node ID URL encoding；
- detail content 映射；
- search query validation；
- Python 404/400/503 映射；
- malformed node/edge allowlist 拒绝；
- 不把 Python metadata_json 原样泄露给前端。

## 8. Frontend 实施

### 8.1 推荐组件目录

```text
apps/frontend/src/features/policy-graph/
├── IMPLEMENTATION_SPEC.md
├── components/
│   ├── PolicyGraphCanvas.tsx
│   ├── PolicyGraphToolbar.tsx
│   ├── PolicyGraphLegend.tsx
│   ├── PolicyGraphSearch.tsx
│   ├── PolicyGraphNodeDetail.tsx
│   ├── PolicyGraphLoadingState.tsx
│   └── PolicyHierarchyTree.tsx
├── hooks/
│   ├── usePolicyGraphController.ts
│   ├── usePolicyGraphData.ts
│   └── usePolicyGraphUrlState.ts
├── graph/
│   ├── graphAdapter.ts
│   ├── graphLayout.ts
│   └── graphTheme.ts
├── policyGraph.types.ts
└── policy-graph.css
```

`PolicyLibraryView.tsx` 只负责页面级编排，不再包含搜索、图、详情和层级列表的全部实现。

### 8.2 图形技术选择

推荐使用 Cytoscape.js：

- 适合关系图而不是流程编辑器；
- 支持 canvas、pan、zoom、drag、selection 和动态增量节点；
- 内置 `cose` force-directed layout；
- 可按 node/edge type 设置样式；
- React 19 下可以通过一个小型 imperative adapter 管理生命周期。

不建议第一版手写 Canvas/D3 force simulation；交互、命中测试、缩放和增量布局的维护成本过高。React Flow 更适合流程编辑器，不适合 Obsidian 式自由知识图谱。

引入依赖前先做一个只包含 root + 12 topics + 一个 topic 分支的小型 spike，验证 React 19、打包体积和销毁逻辑。

### 8.3 状态所有权

页面级 controller 保存：

- `nodesById`
- `edgesById`
- `navigationChildrenByParentId`
- `outlineCacheByPageId`
- `detailCacheByNodeId`
- `inFlightRequestsByCacheKey`
- `expandedNodeIds`
- `loadingNodeIds`
- `selectedNodeId`
- `focusedPath`
- `graphError`
- `detail`

无需把图节点放入全局 Zustand。图状态属于 Policy 页面会话；URL 与 sessionStorage 足够恢复。

`usePolicyGraphData` 负责缓存和请求去重：

```ts
type CachedGraphResource<T> = {
  corpusVersion: string
  value: T
  loadedAt: number
}
```

第一版先使用页面生命周期内的 `Map` 缓存。需要在同一浏览器标签页刷新后恢复时，再把 bootstrap 和 outline 写入 sessionStorage；不要把正文长期写入 localStorage。

### 8.4 性能边界

- 首次网络响应：约 500 个轻量 navigation nodes，不含正文。
- 首屏可见图：13 个节点、12 条边。
- 单次加入画布的同级节点建议不超过 50。
- visible node soft limit：250。
- visible node hard limit：500。
- 达到 soft limit 时提示用户收起分支或进入 Focus mode。
- 不允许 bootstrap 下载 section/chunk 或正文。
- Bootstrap/outline response 不含 content。
- Detail 请求使用 AbortController，切换节点时取消旧请求。
- 搜索输入 debounce 250–300ms。
- 布局动画遵守 `prefers-reduced-motion`。
- 局部展开只重排新节点与父节点附近，不每次重新布局全图。

### 8.5 响应式

桌面：

- 图占主体区域；
- 搜索和工具栏悬浮在图上方；
- node detail 在右侧 drawer；
- legend 可收起。

移动端：

- 默认可以选择 Hierarchy 模式；
- Graph 模式使用全宽固定高度画布；
- detail 使用 bottom sheet；
- 工具栏只保留 search、fit、back、mode；
- 不依赖 hover。

### 8.6 无障碍

- Graph/Hierarchy 模式切换必须可键盘操作。
- Hierarchy 使用语义化 tree/treeitem 或嵌套 list。
- 展开、收起、加载、选中状态通过 `aria-expanded`、`aria-current` 表达。
- 新分支加载完成使用简短 `aria-live` 通知。
- 不用颜色作为唯一节点类型标识；同时使用大小、边框或图例。
- Detail drawer 打开后管理焦点，关闭时回到原节点/树项。
- Canvas 本身不作为唯一可访问入口。

## 9. 视觉布局建议

初始图：

```text
                         [Visit]
             [What to do]       [Work]

       [Arriving]      (Immigration Policy)      [Study]

          [Appeals]                           [Family]

             [Asylum]   [Settle]   [EU/EEA] ...
```

展开某个 topic 后，其他 topic 保持在中心周围，当前 topic 向外形成一条局部树枝。不要把所有子节点平均铺满整个画布。

建议布局规则：

- root 固定在中心；
- topics 初始 radial layout；
- topic 子树使用 constrained force layout；
- 当前 focus path 尽量朝画布空白方向展开；
- 用户拖动后的节点设置为临时 pinned；
- “Reset layout”才清除 pinned positions。

## 10. 分阶段实施顺序

### Phase 1：真实层级 API

- Python graph schema/service/endpoints；
- bootstrap 返回 root + 12 topics + category/page 轻量树骨架；
- page outline 按需返回 sections/chunk metadata；
- section/chunk detail；
- Python 单元测试。

完成标准：通过 API 可以从 root 一直遍历到可阅读 content。

### Phase 2：BFF 稳定契约

- 新 DTO 和 routes；
- Python client 映射；
- 错误与 timeout；
- BFF contract tests；
- 保留旧接口兼容期。

完成标准：前端不需要知道 Python metadata 和数据库结构。

### Phase 3：前端 Graph MVP

- 安装并验证 Cytoscape.js；
- root/topics 初始图；
- lazy expand/collapse；
- pan/zoom/fit；
- node label/legend/loading/error；
- URL focus；
- node detail drawer。

完成标准：用户可以从中心逐层点击到一个具体 section/chunk，并在站内阅读内容。

### Phase 4：可用性与无障碍

- Hierarchy 等价视图；
- search + path focus；
- mobile bottom sheet；
- keyboard/focus；
- reduced motion；
- empty/unavailable/partial states。

### Phase 5：关系增强

- related edge 计算与开关；
- 与 Application 对比；
- Ask AI 携带可信 node/page/chunk ID，而不是只拼接标题；
- corpus version 和 source freshness 展示。

## 11. 验收场景

1. Bootstrap 返回完整基础导航树，但不返回 section/chunk 正文。
2. 首屏可见图只显示中心节点和 12 topics。
3. 展开 `Study in the UK` 能从本地 tree index 看到真实 category/page 子节点。
4. 第一次展开 Student visa page 时单独请求 outline。
5. 点击叶子内容节点时才单独请求真实爬取正文。
6. 详情中能看到 page、section path、GOV.UK source 和更新时间。
7. 点击 GOV.UK 链接才打开新标签页。
8. 展开 Work topic 不冻结 UI，也不一次渲染全部 descendants。
9. 收起分支后重新展开不重复请求已缓存数据。
10. 快速连续点击同一未加载节点只产生一个网络请求。
11. corpus version 不变时 Graph/Hierarchy 切换继续复用同一缓存。
12. corpus version 改变时旧 outline/detail 缓存被清空。
13. 搜索 Student visa 能通过 bootstrap 索引定位并展开对应路径。
14. 搜索正文使用独立服务端请求，不下载全量正文。
15. 刷新带 focus URL 的页面能恢复目标路径。
16. Python unavailable 时显示可重试状态，不显示假数据。
17. Graph 和 Hierarchy 可以访问同一节点和同一内容。
18. 键盘可以完成搜索、展开、选择、打开和关闭 detail。
19. 手机端不出现横向页面溢出，detail 使用 bottom sheet。

## 12. 验证命令

Python：

```powershell
cd apps/backend-python
python -m pytest tests/test_policy_graph_service.py tests/test_policy_graph_api.py
```

BFF：

```powershell
pnpm --filter ./apps/backend-bff build
pnpm --filter ./apps/backend-bff test -- policy
```

Frontend：

```powershell
pnpm --filter ./apps/frontend lint
pnpm --filter ./apps/frontend build
```

另外执行桌面、平板、手机浏览器 smoke，并记录：

- 首屏节点数和请求体积；
- Work topic 展开耗时；
- page → section 展开耗时；
- visible 250 节点时的交互流畅度；
- keyboard 和 screen-reader hierarchy flow。

## 13. 明确不在第一版做的内容

- 一次性渲染全部 3,000+ 潜在节点；
- 在 BFF 读取 JSONL 或重新推断政策层级；
- 使用 embedding 相似度自动产生大量 related edges；
- 让用户编辑 GOV.UK graph；
- 以图谱节点位置作为持久业务数据；
- 点击节点直接离开本站；
- 把图谱当作法律结论或资格判断；
- 用 LLM 决定 parent/child 结构。

## 14. 推荐的第一个开发任务

先实现 Python `PolicyGraphService` 和四个只读 API，并用现有 v2 corpus 验证：

```text
root
→ Study in the UK
→ Student visa page
→ 单独请求 page outline
→ Money you need section
→ 单独请求 leaf content
```

只有真实层级 API 稳定后再接 Cytoscape。否则前端只能继续根据 page label/category 猜关系，最终还会重写。
