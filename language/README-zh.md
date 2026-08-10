# UK Immigration Compass

**简体中文** | [English](../Readme.md)

UK Immigration Compass 是一个帮助用户理解英国签证与移民信息的 AI 助手。它将签证路线、资格条件、费用、材料和申请流程等问题，转化为基于 GOV.UK 官方资料的清晰回答。

## 本地启动

使用 Docker Compose 是启动完整本地环境的最快方式：

```powershell
Copy-Item .env.docker .env
# 在 .env 中配置可用的 LLM 与 Embedding Provider。
docker compose up -d --build
```

服务就绪后访问 `http://localhost:3001`。

如需本地开发，请安装 Node.js 22+、pnpm 10+、Python 3.11+ 和 Docker；各服务的具体配置见 `apps/` 下对应的 README。

## Agentic RAG：英国移民政策问答

英国移民信息分散在许多篇幅较长、且会持续更新的页面中。直接使用大语言模型回答，容易遗漏适用规则，也难以确认回答是否有可靠来源。

本项目使用 **Agentic RAG（智能体检索增强生成）**，将用户问题转化为可追溯的证据回答：

```text
用户问题 → 规划与工具选择 → 检索 GOV.UK 证据 → 证据核验 → 带引用的回答
```

Agentic RAG 后端负责智能体编排、混合检索、证据核验与引用生成；NestJS BFF 提供稳定的产品 API；React 前端将回答、来源和个案上下文呈现给用户。

## 报告

项目的架构、实现和评测报告已统一整理到 [docs/reports/](../docs/reports/README.md)。评估结果见 [评估报告](../docs/reports/evaluation-report.md)。

## 前端界面

产品提供四个相互衔接的工作区：

| 概览 | 政策助手 |
| --- | --- |
| ![申请概览界面](../docs/assets/screenshots/workspace-overview.png) | ![带 GOV.UK 来源的政策助手界面](../docs/assets/screenshots/assistant-with-sources.png) |
| 管理申请进度、待办事项和最近动态。 | 在对话中查看回答与可核验的 GOV.UK 来源。 |

| Policy Navigator | Operations |
| --- | --- |
| ![政策导航图谱界面](../docs/assets/screenshots/policy-navigator.png) | ![运营监控界面](../docs/assets/screenshots/operations-overview.png) |
| 通过关系图探索英国移民政策结构。 | 查看前端遥测、API 健康度与流式响应状态。 |

## 技术栈

- React 19 + Vite
- NestJS Backend-for-Frontend
- FastAPI + Agentic RAG
- PostgreSQL + pgvector
- 以 GOV.UK 为主的政策知识来源

## License

见 [LICENSE](../LICENSE)。
