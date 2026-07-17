# UKImmigrationCompass 任务阶段索引

本目录用于记录 UKImmigrationCompass 的阶段性需求、分析、计划、任务清单和验收记录。

## 阶段列表

| Stage | Directory | Status | Meaning |
| --- | --- | --- | --- |
| 01 | `stage-01-frontend-foundation` | Completed baseline | 前端 public/workspace shell 与 assistant 基础体验 |
| 02 | `stage-02-backend-rebuild` | Active backend quality work | Agentic RAG、检索、证据控制、评估与回答质量优化 |
| 03 | `stage-03-ai-chat-integration` | Implementation in progress | 前端 assistant、NestJS BFF 与 Python Agentic RAG 的产品对话链路 |
| 04 | `stage-04-bff-production-readiness` | Requirements drafted | BFF 真实认证、数据库持久化、持久审计和生产监控 |
| 05 | `stage-05-product-operations` | Draft direction | 产品运维 dashboard、管理工作流和商业化运营能力 |
| 06 | `stage-06-commercial-agentic-product-evolution` | Reserved future | 商业化 agentic 产品演进，例如 readiness、evidence hub、human review、orchestration |
| 07 | `stage-07-production-hardening` | Draft direction | Accessibility、browser QA、evals、docs 和部署准备 |
| 08 | `stage-08-agent-workflow-evaluation` | Planned | 独立评估 Query Planning Agent 与 Safety Reflection Agent，并生成论文 5.4 的可复现实验报告 |

## 当前重点

Stage 03 已经完成 BFF 模块化主链路的第一轮实现，后续需要继续完成前端对接和 Python streaming 能力。

Stage 04 已开始需求文档编写，用于规划 Stage 03 之后的 BFF 生产化能力：

- 真实认证与授权
- 数据库持久化
- 持久审计
- 生产监控

## 分支建议

- Stage 03：`stage-03-ai-chat-integration`
- Stage 04：`stage-04-bff-production-readiness`
- Stage 08：`stage/08-agent-workflow-evaluation`

## Next Active Stage

- Directory: `stage-08-agent-workflow-evaluation`
- Branch suggestion: `stage/08-agent-workflow-evaluation`
- Commit message suggestion: `feat(eval): add isolated agent workflow evaluation`

不要在 Stage kickoff 阶段自动 commit、push、merge 或 rebase，除非用户明确要求。
