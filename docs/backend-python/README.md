# Backend Python 总览

`apps/backend-python` 是 UKImmigrationCompass 的政策回答后端，负责 GOV.UK 数据接入、向量检索、Agentic RAG、结构化规则查询、引用验证和离线评估。NestJS BFF 和前端应调用该服务，不应复制政策推理逻辑。

## 当前定位

论文阶段核心系统是：

```text
Policy Evidence Agentic RAG
```

目标是让英国移民政策回答更可靠：

- 用户事实不足时先澄清；
- 费用和明确规则优先走 structured rule lookup；
- 解释型问题使用 GOV.UK retrieval；
- 回答返回 citations；
- 返回前做 verification；
- 用 evaluation 比较 General LLM、Standard RAG 和 Agentic RAG。

商业化阶段可扩展为：

```text
Task Orchestrator
  -> Policy Evidence Agent
  -> Application Readiness Agent
  -> Evidence Hub
  -> Response Verification Gate
```

其中 `Application Readiness Agent` 用于材料清单、缺口分析和申请准备计划，不作为当前论文主线。

## 保留文档

| 文档 | 用途 |
| --- | --- |
| [AGENTIC_RAG_ARCHITECTURE.zh-CN.md](AGENTIC_RAG_ARCHITECTURE.zh-CN.md) | Agentic RAG 架构评估、推荐命名、论文阶段架构、商业化演进和 LangGraph/LangChain 取舍。 |
| [GOVUK_INGESTION.zh-CN.md](GOVUK_INGESTION.zh-CN.md) | GOV.UK extraction、HTML 转文本、import 和后续 ingestion 管线说明。 |
| [QUICKSTART.zh-CN.md](QUICKSTART.zh-CN.md) | 本地安装、环境变量、数据库、启动、测试和常用命令。 |

Stage 级任务记录放在 `docs/tasks/`，长期架构只保留在本目录。

## 代码入口

```text
apps/backend-python/app/
  api/chat.py                         chat, rag, agentic endpoints
  core/agent_v2/service.py            Agentic RAG API service
  core/agent_v2/graph/                LangGraph state, routes, and nodes
  core/agent_v2/tools/                typed retrieval and rule tools
  core/agent_v2/policies/             routing, evidence, retry, and fact policies
  core/agent_v2/runtime/              runtime context and trace collection
  core/rag/service.py                 retrieval-grounded answer generation
  core/retrieval/service.py           pgvector retrieval + title boost
  ingestion/govuk/                    GOV.UK extraction/import pipeline
  evaluation/                         offline evaluation utilities
```

## 常用命令

```powershell
cd apps/backend-python
python -m pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
python -m pytest
python -m app.evaluation.run_agent_system_eval
```

更多启动细节见 [QUICKSTART.zh-CN.md](QUICKSTART.zh-CN.md)。

## Stage 03 集成边界

- [AI_BFF_INTEGRATION_BOUNDARY.zh-CN.md](AI_BFF_INTEGRATION_BOUNDARY.zh-CN.md)：AI 服务与 BFF 集成边界、允许修改范围、禁止修改的 Agentic RAG 核心流程、状态字段报备规则。
