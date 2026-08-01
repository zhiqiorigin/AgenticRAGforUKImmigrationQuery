# UKImmigrationCompass

[English](Readme.md) | **简体中文**

UKImmigrationCompass 是一个采用 **pnpm monorepo** 管理的英国签证与移民全栈助手，也是我的
学位论文工程实现。仓库在同一个版本化工作区中包含 React 产品前端、NestJS
Backend-for-Frontend（BFF）和 FastAPI Agentic RAG 服务。系统以 GOV.UK 资料为主要知识
来源，围绕政策检索、证据核验、引用回答和申请支持工作流展开。

> 本项目用于研究和一般信息辅助，不构成移民法律意见。政策具有时效性，重要决定应以最新
> GOV.UK 页面或具备资质的专业人士意见为准。

## Monorepo 概览

项目将产品、API、Agent、论文评测与工程工具放在同一仓库，同时保持明确的职责边界：

```text
apps/
  frontend/          React 19 + Vite 产品前端
  backend-bff/       NestJS BFF、公开 API、SSE 转发、鉴权边界、
                     申请与对话持久化
  backend-python/    FastAPI Agent Core、RAG、检索、GOV.UK 导入、
                     引用与论文评测
packages/
  utils/             共享 TypeScript 工具
  doc-parser/        共享文档解析包
docs/
  project/           长期项目文档
  research/          论文与研究记录
  tasks/             Stage 需求、计划、评审和 checkpoint
tools/               本地维护与评测辅助脚本
language/            其他语言相关项目说明
docker-compose.yml   本地 PostgreSQL + pgvector 服务
```

TypeScript workspace 由 `pnpm-workspace.yaml` 声明。Python 后端位于同一仓库，但独立使用
`requirements.txt`、pytest 和评测 CLI。PostgreSQL 是共享基础设施：BFF 负责产品数据，
Python 后端负责 GOV.UK 知识库与向量检索。

## 当前系统架构

生产兼容入口现在默认解析为 `AgentCoreService`。旧的细粒度 `agent_v2` graph 只保留作
characterization 与论文评测基线，不再是基础政策问答的主运行时。

```mermaid
flowchart LR
    UI["React 前端<br/>对话、申请、政策导航"] --> BFF["NestJS BFF<br/>稳定 API、SSE、ownership、持久化"]
    BFF --> CORE["FastAPI AgentCoreService"]
    BFF --> APPDB[("PostgreSQL<br/>申请、对话、材料")]
    CORE --> ROUTER["Route Agent"]
    ROUTER --> REGISTRY["Handler Registry"]
    REGISTRY --> REACT["有界政策问答 ReAct Handler"]
    REGISTRY -. "扩展边界" .-> WORKFLOW["固定 Workflow / Skills"]
    REACT --> HARNESS["Agent Harness<br/>Schema、授权、预算、重试、恢复"]
    HARNESS --> TOOL["knowledge_base_search"]
    TOOL --> DENSE["Dense Retrieval"]
    TOOL --> SPARSE["BM25 Sparse Retrieval"]
    DENSE --> RRF["确定性 RRF 融合"]
    SPARSE --> RRF
    RRF --> RERANK["Neural Top-N Rerank"]
    RERANK --> LEDGER["Evidence Ledger + Final Gate"]
    LEDGER --> REACT
    TOOL --> KB[("PostgreSQL + pgvector<br/>GOV.UK 语料")]
    CORE -. "Typed Public Events" .-> BFF
```

当前运行能力：

- provider-neutral 的 chat、embedding 和 rerank adapters；
- Dense 与 BM25 并行召回、确定性 RRF 融合和可替换神经重排；
- 集中的 Tool Catalog 与 Agent Harness，负责类型校验、授权模式、预算、幂等、
  有界重试和 checkpoint；
- 分离可信指令、有限对话记忆、已确认 case facts、working state 与检索证据；
- typed SSE 事件，分别传输安全思考摘要、工具/检索状态、答案 delta、引用、终态与重放；
- PostgreSQL 持久化申请、工作流版本、材料、导出、对话和最终回答；
- 为 route-specific handler、固定 workflow 和受控 Skills 保留扩展边界。

详细模块、兼容契约和剩余风险见
[Stage 04 Agent Core 实施记录](docs/tasks/stage-04-end-to-end-agentic-workflows/agent-architecture-refactor/implementation.md)。

## 论文研究与评测定位

论文重点研究普通 LLM、标准 RAG、混合检索 RAG 与 Agentic RAG 在英国移民政策任务上的差异，
并评估：

- 官方证据检索与事实回答准确性；
- Agent 的路由、查询改写和受限 ReAct 循环；
- 答案支持性、引用可靠性与安全反思；
- 工具调用契约、失败恢复和端到端延迟。

评测证据与运行时代码独立版本化。只有数据集、模型、prompt/output contract、检索索引和
运行时代码版本同时冻结时，结果才可以直接比较。

论文正式评测的是较早的三阶段工作流：

```text
Query Understanding → Policy Evidence → Reflection
```

下文论文结果属于这套冻结实验架构。当前 `AgentCoreService` 是后续产品与运行时演进，
尚未完整重跑论文的全部实验协议。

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

## 项目评测结果

以下数字汇总项目最终冻结的评测结果。本地中间 `results/` 目录不作为 README headline
数据的权威来源。

### 检索效果

Hybrid retrieval 在 GOV.UK evidence set 上取得最好的排序与覆盖结果：

| 方法 | Precision@5 | Recall@5 | MRR | NDCG@5 | Hit@5 |
| --- | ---: | ---: | ---: | ---: | ---: |
| BM25 | 0.1793 | 0.2426 | 0.2643 | 0.1842 | 0.2066 |
| Dense | 0.5164 | 0.7136 | 0.7022 | 0.5114 | 0.5739 |
| Hybrid | **0.5521** | **0.7606** | **0.7168** | **0.5451** | **0.6137** |

### 客观答案准确率

客观准确率评测使用经过审查的 O1-MC-150（`n = 150`）。它是从开发期证据构建的项目
数据集，不是独立公共 benchmark。

| 系统 | Llama 3.1:8B | Qwen 3.5:9B | Qwen 3:14B |
| --- | ---: | ---: | ---: |
| LLM-only | 55.33% | 42.00% | 50.67% |
| Standard RAG | 73.33% | 72.67% | 72.67% |
| Advanced RAG | 86.67% | 84.00% | 83.33% |
| Agentic RAG | **90.00%** | **84.00%** | **85.33%** |

检索带来了最大且最稳定的提升。与 Advanced RAG 相比，Agentic RAG 在 Llama 上提高
3.33 个百分点，在 Qwen 3.5:9B 上持平，在 Qwen 3:14B 上提高 2.00 个百分点。因此，
这些结果不表明最复杂的工作流总是最准确。

### Grounding、Agent 行为与成本

- Agentic RAG 提供最均衡的 RAGAS grounding profile：最高 Context Precision 为
  0.8379（Qwen 3:14B），最高 Context Recall 与 Faithfulness 分别为 0.8105 和 0.7631
  （Qwen 3.5:9B），最高 Answer Relevancy 为 0.8259（Llama 3.1:8B）。
- Query Planning 的 Route Accuracy 为 0.9625、Macro-F1 为 0.9619，但平均 rewrite
  MRR gain 只有 +0.0083，未显示统计上明确的平均提升。
- Guarded Reflection 将 Verdict Macro-F1 从 0.8260 提高到 0.9576，并在 94 条 defective
  fixtures 中观察到 0 次 false approval。
- Agentic RAG 平均耗时 8,910.59 ms、调用模型 2.77 次、使用 3,633.61 total tokens；
  Advanced RAG 分别为 4,771.17 ms、1 次和 802.14 tokens。

评测结论是条件性的：对于直接事实问题，Advanced RAG 提供较好的延迟—质量平衡；
对于歧义、多证据或安全敏感问题，完整 Agentic workflow 更有价值。

### 当前运行时评测状态

当前 Agent Core 已通过 514 个 Python tests、55 个 BFF tests、两端 production build 和
一条评测 smoke。这些属于工程门槛，不是新的质量 benchmark。若要公平比较当前架构，仍需在
同一个冻结 Git commit、dataset hash、GOV.UK/index snapshot、模型配置、prompts 和 scorer
version 下重新运行四个系统。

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
