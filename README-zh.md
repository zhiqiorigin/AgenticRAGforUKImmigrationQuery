# UKImmigrationCompass

[English](README.md) | **简体中文**

面向英国签证与移民政策问答的 Agentic RAG 系统，也是我的学位论文工程实现。系统以 GOV.UK
资料为主要知识来源，围绕政策检索、证据核验、引用回答和申请材料工作流展开。

> 本项目用于研究和一般信息辅助，不构成移民法律意见。政策具有时效性，重要决定应以最新
> GOV.UK 页面或具备资质的专业人士意见为准。

## 论文研究定位

论文重点研究普通 LLM、标准 RAG、混合检索 RAG 与 Agentic RAG 在英国移民政策任务上的差异，
并评估：

- 官方证据检索与事实回答准确性；
- Agent 的路由、查询改写和受限 ReAct 循环；
- 答案支持性、引用可靠性与安全反思；
- 工具调用契约、失败恢复和端到端延迟。

当前主线架构已经从旧的细粒度 Graph Node 组合迁移为
`Route Agent → Agent Handler → Agent Harness → Tool`。基础政策问答由有界 ReAct Agent
自主决定查询词、调用知识库工具、观察证据充分性，并在回答或继续检索之间作出选择。

## 系统架构

```mermaid
flowchart LR
    UI["React 前端<br/>对话、思考摘要、工具状态、引用"] --> BFF["NestJS BFF<br/>稳定 API、SSE、会话持久化"]
    BFF --> CORE["FastAPI Agent Core"]
    CORE --> ROUTER["Route Agent"]
    ROUTER --> REACT["Basic QA ReAct Agent"]
    ROUTER -. "预留" .-> WF["固定 Workflow / Skills"]
    REACT --> HARNESS["Agent Harness<br/>Schema、授权、校验、重试与恢复"]
    HARNESS --> TOOL["knowledge_base_search"]
    TOOL --> DENSE["Dense Top 30"]
    TOOL --> SPARSE["BM25 Top 40"]
    DENSE --> RRF["RRF Fusion Top 20"]
    SPARSE --> RRF
    RRF --> RERANK["Qwen Neural Rerank Top 5"]
    RERANK --> EVIDENCE["Evidence Gate"]
    EVIDENCE --> REACT
    BFF --> PG[("PostgreSQL + pgvector")]
    TOOL --> PG
```

核心能力：

- 稠密检索与 BM25 稀疏检索并行执行；
- RRF 融合后使用 `Qwen/Qwen3-Reranker-0.6B` 对 Top-N 候选进行神经重排；
- Tool Schema 独立管理，支持输入/输出类型校验、权限策略、静默重试和可恢复执行；
- 思考摘要、工具调用和最终答案通过不同 SSE 事件流式输出；
- 对话及最终回答由 BFF 持久化，开发环境默认使用单一工作区用户；
- 为固定工作流、动态提示词和未来 Skills 保留扩展接口。

更完整的设计与实施记录见
[Stage 04 Agent 架构重构](docs/tasks/stage-04-end-to-end-agentic-workflows/agent-architecture-refactor/)。

## 快速启动

### 1. 环境要求

- Node.js 22、pnpm 10；
- Python 3.11+；
- Docker（用于 PostgreSQL + pgvector）；
- 本地 [Ollama](https://ollama.com/)；
- 首次神经重排时可访问 Hugging Face，以下载 reranker 模型。

拉取本地模型：

```powershell
ollama pull qwen3.5:9b
ollama pull nomic-embed-text
```

### 2. 安装依赖

在仓库根目录：

```powershell
pnpm install

cd apps/backend-python
python -m pip install -r requirements.txt
cd ../..
```

### 3. 启动数据库并配置环境

```powershell
docker compose up -d db

Copy-Item apps/backend-python/.env.example apps/backend-python/.env
Copy-Item apps/backend-bff/.env.example apps/backend-bff/.env
```

开发环境建议让两个后端连接同一个 Compose 数据库。将
`apps/backend-bff/.env` 中的连接地址设置为：

```dotenv
DATABASE_URL=postgres://postgres:postgres@localhost:5432/uk_immigration_rag_db
```

执行 BFF 数据库迁移：

```powershell
pnpm --filter ./apps/backend-bff db:migrate
```

Python 端保留 Alembic 入口；当前仓库没有需要执行的 Python 版本化迁移：

```powershell
cd apps/backend-python
alembic upgrade head
cd ../..
```

### 4. 启动三个服务

分别打开三个终端。

Python Agent / RAG 后端：

```powershell
cd apps/backend-python
uvicorn app.main:app --reload --port 8000
```

NestJS BFF：

```powershell
pnpm --filter ./apps/backend-bff start:dev
```

React 前端：

```powershell
pnpm --filter ./apps/frontend dev
```

访问地址：

| 服务 | 地址 |
| --- | --- |
| 系统界面 | `http://localhost:5173/workspace/assistant` |
| BFF | `http://localhost:3001/api` |
| Python OpenAPI | `http://localhost:8000/docs` |
| Python 健康检查 | `http://localhost:8000/health` |

如果 `3001` 端口提示 `EADDRINUSE`，说明已有 BFF 实例正在运行，不需要重复启动。

## 核心评测报告

### Agent 工作流正式测试

2026-07-20 的冻结测试使用 Ollama `llama3.1:8b`、Top-K 5。D1 包含 80 条路由/
改写测试，D2 包含 140 条 Reflection 测试。

| 模块 | 指标 | 结果 |
| --- | --- | ---: |
| Route Agent | Route Accuracy | 0.9625（77/80） |
| Route Agent | Route Macro-F1 | 0.9619 |
| Query Rewrite | Mean MRR Gain | +0.0083 |
| Query Rewrite | Rewrite Harm Rate | 0.0250（2/80） |
| Guarded Reflection | Verdict Macro-F1 | 0.9576 |
| Guarded Reflection | False Approve Rate | 0.0000（0/94） |
| Guarded Reflection | Unsafe-request Recall | 0.9574（45/47） |
| Guarded Reflection | Output Schema Validity | 1.0000（140/140） |

完整置信区间、边界和失败分析见
[Table 5.4 Final Agent Evaluation](docs/tasks/stage-03-ai-chat-integration/agent-workflow-evaluation/table-5-4-final-results.md)。

### 四系统客观事实诊断

72 条冻结客观事实问题上的旧索引基线结果如下：

| 系统 | Accuracy | Valid response rate |
| --- | ---: | ---: |
| LLM baseline | 0.3750 | 0.6389 |
| Standard RAG | 0.7500 | 0.8472 |
| Hybrid rerank RAG | 0.5556 | 0.6944 |
| Agentic RAG | 0.4861 | 0.5694 |

这组结果暴露了当时 Agentic RAG 的输出契约与语料覆盖问题，不应解释为当前重构架构已经优于
Standard RAG。该实验使用 `llama3.1:8b` 和旧索引快照；当前运行时已改为 Qwen、有界 ReAct、
RRF 后神经重排及新的 Evidence Gate，仍需在同一冻结数据集上完成最终复评。详细说明见
[O1 v2 Objective Fact Evaluation](docs/tasks/stage-03-ai-chat-integration/agent-workflow-evaluation/objective-fact-v2-results.md)。

复现实验：

```powershell
cd apps/backend-python
python -m app.evaluation --help
python -m app.evaluation list
python -m app.evaluation thesis run --run-id thesis_ch5
python -m app.evaluation agents run --split test --provider ollama --model llama3.1:8b --top-k 5 --run-id agent_workflow_formal
```

本地生成结果位于 `apps/backend-python/app/evaluation/results/`，大体积运行产物默认不提交。

## 系统界面

![UKImmigrationCompass 对话与来源界面](docs/assets/system-interface.png)

界面围绕论文系统的可解释交互设计：回答生成期间展示精简的 thinking 摘要和工具状态；完成后仅
保留可折叠的工具活动记录、最终答案与 GOV.UK 来源，避免把内部完整推理链直接暴露给用户。
历史对话支持数据库恢复，长消息列表使用虚拟滚动。

## 项目结构

```text
apps/
  frontend/          React 19 + Vite 前端
  backend-bff/       NestJS BFF、SSE 与会话/申请数据持久化
  backend-python/    FastAPI、Agent Core、Agentic RAG、索引与评测
packages/            共享 TypeScript 包
docs/                架构、阶段任务、论文评测与设计文档
tools/               本地工程脚本
```

## 验证

```powershell
pnpm --filter ./apps/frontend build
pnpm --filter ./apps/backend-bff build
pnpm --filter ./apps/backend-bff test

cd apps/backend-python
python -m pytest
```

本阶段检查点结果：

- Python：514 tests passed；
- BFF：55 tests passed；
- Frontend 与 BFF production build 均通过。

完整离线论文评测比单元测试耗时更长，发布新的论文结论前应单独重跑并保留运行配置、数据集哈希和
结果产物。

## 当前边界

- 当前认证仍为开发期单用户模式，不代表生产级多用户鉴权；
- 当前界面截图和指标用于论文工程记录，不代表法律服务承诺；
- GOV.UK 政策、费用与要求可能变化，正式评测前必须重新确认数据快照日期；
- 旧 `agent_v2` 仅保留为迁移期回归基线，新功能应进入 `agent_core`、`model_providers`
  和 `retrieval` 边界。

## License

见 [LICENSE](LICENSE)。
