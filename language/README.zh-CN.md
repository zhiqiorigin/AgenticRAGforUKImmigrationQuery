# Memora — 企业级知识管理与智能对话的模块化 AI 系统（RAG → Agents → Multi‑Agent）

[English](../Readme.md) | 简体中文

Memora 致力于构建一个模块化、可扩展、面向企业级知识管理与智能对话的 AI 系统。从基础的 RAG 语义检索问答起步，逐步演进到具备工具使用能力的 Agent（含 MCP），最终实现多 Agent 协作的知识运营与内容生产。

## 可行性评估与方案优化
- 整体路线可行：按阶段推进（RAG → Agent → Multi‑Agent）能有效降低风险与复用成果，建议先稳固 Monorepo 基础（里程碑 0）。
- 每个里程碑应以“可交付物 + 验收标准”为核心；同时关注延迟、准确率、可观测性与安全合规等非功能指标。
- 及早去风险：向量库采用可插拔方案（默认 pgvector，后续支持 Qdrant/Milvus），LLM 提供方抽象；从第一天开始加入离线评测基线与反馈采集。
- 企业治理前置：最小 RBAC、数据隔离、PII 清洗、审计日志与速率限制需从 MVP 起步涵盖。

## Monorepo 结构
```
Memora/
├── apps/
│   ├── backend/          # NestJS API 与服务
│   └── frontend/         # React + Vite 前端应用
├── packages/
│   └── utils/            # 共享 TypeScript 工具库
├── package.json          # 根工作区脚本（pnpm）
└── pnpm-workspace.yaml   # 工作区定义
```

## 快速开始（Windows / PowerShell）
前置：安装较新的 Node.js（建议 LTS）与 pnpm 10，并在仓库根目录安装依赖。

```powershell
pnpm install

# 同时启动后端与前端
pnpm dev

# 或分别启动
pnpm dev:backend
pnpm dev:frontend

# 构建所有项目
pnpm build
```

## 技术栈
- 后端：NestJS（TypeScript），按功能模块化（`rag`、`agent`、`mcp`、`multiagent`、`users`）。
- 前端：React + Vite（TypeScript）。
- 共享：`packages/utils` 提供通用工具。
- 检索：可插拔向量库（初期建议 pgvector；可扩展至 Qdrant/Milvus）。
- 重排：支持 BGE/Cohere 等重排模型（可插拔）。
- 知识图谱（里程碑 2+）：Neo4j 或基于 Postgres 的属性图实现。
- Agent 与工具：基于 MCP 的工具执行层；多 Agent 编排与工作流。

## 架构（高层）
- 采集与入库：上传 → 解析 → 切分 → 向量化 → 存储（向量库与文档库）。
- 检索与回答：混合检索（BM25 + 向量）→ 重排 → 基于证据的回答与引用。
- 知识图谱（可选）：实体/关系抽取 → 图存储 → 图感知检索回退。
- Agent 层（MCP）：工具调用（检索、CRUD、消息通知等），短期/长期记忆。
- 多 Agent：角色模板、分发/编排器、review 循环、审计追踪。

## 路线图与里程碑

### 里程碑 0 — Monorepo 基础建设
- 目标：pnpm 工作区、统一 tsconfig/eslint/prettier、共享 utils、环境变量管理。
- 交付物：`pnpm dev` 可并行启动前后端；`pnpm build` 可一次性构建；基础 CI（lint/build）。
- 验收：全新克隆后可顺利安装/开发/构建；apps 可引用 utils。

### 里程碑 1 — 内部 Wiki 的 RAG MVP
- 目标：支持文档上传与基于语义检索的问答助手。
- 交付物：
+ 上传 API（PDF/Markdown）与解析/切分；异步向量化任务。
+ 向量库与元数据（来源、路径、章节、时间、ACL 线索）。
+ 检索 + QA 接口与引用；最小管理界面（上传/管理）。
+ 最小 RBAC（viewer/uploader）、Q/A 审计日志。
- 验收：
+ 小规模语料下典型问答延迟 ~3s 内；针对标注集 top‑k 能包含正确片段。
+ 采集入库幂等；重传不重复，版本化更新。

### 里程碑 2 — RAG 优化与知识图谱
- 目标：提升搜索准确度，让系统更理解知识结构。
- 交付物：
+ 混合检索（BM25 + 向量）与重排；元数据过滤；文档间链接。
+ 实体/关系抽取流水线；接入图数据库；图感知检索回退方案。
+ 难例反馈采集与离线评测看板。
- 验收：
+ 离线评测相对 MVP 提升（如 NDCG@10 / Recall@5）；误差分析报告。
+ 管理端可浏览图谱节点/关系，并可溯源回答证据。

### 里程碑 3 — Agent + MCP 智能助理
- 目标：从被动问答升级为“能办事”的知识助理。
- 交付物：
+ 基于 MCP 的工具执行层（检索、记录、通知、简单 CRUD 等）。
+ Agent 记忆体系（短期上下文 + 面向 RAG/图谱的长期记忆）。
+ 对话 UI，展示工具调用轨迹与引用；安全护栏（白名单、限流）。
- 验收：
+ 面向一组模板化任务能端到端完成；关键操作受控可审计。

### 里程碑 4 — Multi‑Agent 协作系统
- 目标：多智能体协作，联合维护知识并生成内容。
- 交付物：
+ 分发/编排器与角色库（研究、撰写、审校、发布）。
+ 工作流模板（采集 → 草稿 → 评审 → 发布），支持人工介入。
+ 长任务与检查点机制，审计日志与回滚/补偿。
- 验收：
+ 端到端团队流程可稳定完成；失败场景可回滚并保留追踪。

## 国际化
本仓库提供双语 README。你可以在 [English](./Readme.md) 与本页之间切换。若需更多语言，复制本文件并在根 README 中添加对应链接。

## 贡献
- 使用 pnpm 工作区；在仓库根目录运行 `pnpm install`。
- 推荐 Conventional Commits；提交前请先 lint/build。
- 构建：`pnpm -r build` 与各子项目的 lint 脚本。

## 许可证
UNLICENSED
