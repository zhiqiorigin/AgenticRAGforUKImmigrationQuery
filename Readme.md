# UK Visa Helper

英国签证理解小助手

UK Visa Helper 是一个面向英国签证政策理解的小助手。它的目标不是替代专业法律建议，而是帮助用户更清楚地理解 GOV.UK 上的签证政策、费用、材料要求和申请流程。

当前项目重点是一个 Python FastAPI 后端，通过 Standard RAG 和 Agentic RAG 结合 GOV.UK 政策文件进行问答。系统会根据用户问题识别签证类别、判断意图、抽取必要事实，在信息不足时先澄清，在可以查结构化规则时优先查规则，并尽量返回带 citation 的回答。

仓库仍然保留 monorepo 结构。`apps/backend-python` 是核心 RAG / Agentic RAG 后端，`apps/backend` 现在作为 NestJS BFF 层，为前端提供稳定 API 并转发到 Python 后端。

## 当前重点

当前后端围绕英国签证理解场景设计：

- 基于 GOV.UK 政策内容的 Standard RAG。
- Agentic Router：识别签证类别、用户意图、缺失信息和下一步工具。
- 信息不足时先问澄清问题，而不是直接猜答案。
- 费用类问题优先使用结构化规则查询。
- 使用 namespace-aware retrieval 限定检索范围，减少相似签证路线混淆。
- 回答中尽量附带 GOV.UK citation。
- 使用离线 evaluation 对比 Standard RAG 和 Agentic RAG。

长期目标架构：

```text
User question
  -> Router Agent
       -> route = content_generation -> Content Generation Agent
       -> route = policy_qa -> Policy QA Agent
  -> candidate answer
  -> Evaluation Agent / reliability gate
  -> Final answer
```

## 项目结构

```text
UK-Visa-Helper/
├── apps/
│   ├── backend-python/      # 当前主要 FastAPI RAG / Agentic RAG 后端
│   ├── backend/             # NestJS BFF，代理到 Python 后端
│   └── frontend/            # 前端应用
├── packages/
│   └── doc-parser/          # 文档解析包
├── document/                # 项目笔记和流程文档
├── language/                # 早期翻译文档
├── docker-compose.yml       # 本地基础设施
├── package.json             # pnpm workspace 脚本
└── pnpm-workspace.yaml
```

## 后端快速启动

运行当前 Python 后端：

```powershell
cd apps/backend-python
python -m pip install -r requirements.txt
copy .env.example .env
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

API 文档：

```text
http://localhost:8000/docs
```

常用接口：

```text
GET  /api/health
POST /api/chat/rag
POST /api/chat/agentic
POST /api/chat/query
GET  /api/documents
GET  /api/knowledge-base
GET  /api/import-runs
```

## Evaluation

运行 Agentic RAG evaluation：

```powershell
cd apps/backend-python
python -m app.evaluation.run_agentic_rag_eval
```

输出目录：

```text
apps/backend-python/app/evaluation/results/<timestamp>/
```

当前 smoke evaluation 会检查 category detection、intent detection、clarification、tool selection、fee rule match、fact extraction、citations 和 selected namespace。

## 文档入口

建议从这里开始：

- `apps/backend-python/doc/00_INDEX.zh-CN.md` - backend documentation index.
- `apps/backend-python/doc/90_QUICKSTART.md` - quick backend startup guide.
- `apps/backend-python/doc/01_PROJECT_OVERVIEW.zh-CN.md` - current project overview.
- `apps/backend-python/doc/03_BACKEND_ARCHITECTURE.zh-CN.md` - backend architecture.
- `apps/backend-python/doc/04_BACKEND_TASKS.zh-CN.md` - task list and progress notes.

Agentic RAG documentation:

- `apps/backend-python/doc/05_AGENTIC_RAG_SYSTEM.zh-CN.md` - Agentic RAG entry point.
- `apps/backend-python/doc/05a_AGENTIC_RAG_OVERVIEW.zh-CN.md` - current Agentic RAG overview.
- `apps/backend-python/doc/05b_AGENTIC_RAG_ROUTER_AND_TOOLS.zh-CN.md` - router and tool design.
- `apps/backend-python/doc/05c_AGENTIC_RAG_TARGET_AND_EVALUATION.zh-CN.md` - target architecture and evaluation.
- `apps/backend-python/doc/05d_AGENTIC_RAG_ROADMAP.zh-CN.md` - roadmap.
- `apps/backend-python/doc/05e_AGENTIC_RAG_NEXT_TASK_NAMESPACE.zh-CN.md` - current namespace-aware retrieval task.

## 根目录 Workspace 命令

根目录仍然使用 pnpm 管理 TypeScript packages 和 apps：

```powershell
pnpm install
pnpm dev
pnpm build
```

当前后端开发优先进入 `apps/backend-python` 执行命令。

NestJS BFF 使用：

```powershell
cd apps/backend
pnpm dev
```

默认通过 `PYTHON_BACKEND_URL=http://localhost:8000` 连接 Python 后端。

## 测试

Python 后端测试：

```powershell
cd apps/backend-python
python -m pytest
```

## 当前状态

当前实现状态：

- FastAPI 后端已存在。
- NestJS BFF 层已存在，用于前端 API 聚合和代理。
- Standard RAG 路径已存在。
- Agentic RAG router 和 fee rule lookup 已存在。
- Namespace-aware retrieval 已接入 agent / RAG / retrieval 边界。
- Evaluation harness 已存在。
- Content Generation Agent 和 runtime Evaluation Agent 是后续规划。
- Graph retrieval / Policy Graph 暂时延后，等核心 Agentic RAG 稳定后再考虑。

## License

See `LICENSE`.
