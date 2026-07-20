# UKImmigrationCompass 任务阶段索引

本目录用于记录 UKImmigrationCompass 的阶段性需求、分析、计划、任务清单和验收记录。

## 阶段列表

| Stage | Directory | Status | Meaning |
| --- | --- | --- | --- |
| 01 | `stage-01-frontend-foundation` | Completed baseline | 前端 public/workspace shell 与 assistant 基础体验 |
| 02 | `stage-02-backend-rebuild` | Active backend quality work | Agentic RAG、检索、证据控制、评估与回答质量优化 |
| 03 | `stage-03-ai-chat-integration` | Active frontend product definition | 概览、AI 助手、我的申请、政策导航四入口及申请流程闭环 |
| 04 | `stage-04-bff-production-readiness` | Requirements drafted | BFF 真实认证、数据库持久化、持久审计和生产监控 |
| 05 | `stage-05-product-operations` | Draft direction | 产品运维 dashboard、管理工作流和商业化运营能力 |
| 06 | `stage-06-commercial-agentic-product-evolution` | Reserved future | 商业化 agentic 产品演进，例如 readiness、evidence hub、human review、orchestration |
| 07 | `stage-07-production-hardening` | Draft direction | Accessibility、browser QA、evals、docs 和部署准备 |
| 08 | `stage-08-agent-workflow-evaluation` | Active evaluation consolidation | 统一实验入口，分离正式、诊断和历史实验，并重审 Reflection 评估有效性 |

## 当前重点

Stage 03 已经完成 BFF 模块化和部分前端接入基础；当前以 `stage-03-ai-chat-integration/prd.md` 为产品单一事实源，并以 `core-interface-spec.md` 约束四个核心入口的区域摆放、输入操作和跨页面流程。优先完成单一当前申请上下文、AI proposal 审核、流程编辑和政策层级导航。Python streaming 暂不作为前端产品定义的阻塞项。

2026-07-19 的下一项产品集成优先级是打通“前端当前申请 -> BFF Case -> AI 对话上下文”：先让固定开发用户的当前申请在 BFF 创建、恢复和更新，再由 conversation/chat 请求携带可信 `caseId`。完成真实端到端 smoke 后，再处理真实 streaming relay 和数据库持久化。

Stage 04 已开始需求文档编写，用于规划 Stage 03 之后的 BFF 生产化能力：

- 真实认证与授权
- 数据库持久化
- 持久审计
- 生产监控

## 分支建议

- Stage 03：`stage/03-ai-chat-integration`
- Stage 04：`stage-04-bff-production-readiness`
- Stage 08：`stage/08-agent-workflow-evaluation`

## Next Active Stage

- Directory: `stage-03-ai-chat-integration`
- Branch: `stage/03-ai-chat-integration`
- Commit message suggestion: `feat(chat): connect application context to AI`

## Stage 08 Objective Accuracy Extension

Stage 08 also owns the O1 objective factual-accuracy expansion. The active
target is a frozen 72-case set with six cases per official GOV.UK topic,
constructed before inspecting new four-system outputs.

Stage 08 已进入 Reflection Agent v3 升级：先修复 D2 clean draft 与 accepted evidence 不一致的问题，再引入分维度 evidence audit、非模板化危险样本和安全 near-miss。执行计划见 `stage-08-agent-workflow-evaluation/reflection-agent-v3-plan.md`。不得使用 test split 调参。

## Stage 08 Reflection Revision Loop

The next recorded Stage 08 task is to validate Reflection feedback before it is
sent to Agent 2. The production graph already performs one answer-revision loop;
the missing control is a typed, evidence-linked feedback contract and metrics
that distinguish successful correction from degradation of an already-correct
draft. See `stage-08-agent-workflow-evaluation/reflection-answer-revision-loop.md`.

## Stage 09 Corrective Agent Routing

- Directory: `stage-09-corrective-agent-routing`
- Status: Active implementation
- Current branch reused: `stage/03-ai-chat-integration`
- Objective: topic-scoped primary retrieval with a bounded global diagnostic
  fallback that attributes failures to Agent 1 routing or Agent 2 retrieval.

## Stage 10 Conditional Rewrite Retrieval

- Directory: `stage-10-conditional-rewrite-retrieval`
- Status: Active implementation
- Current branch reused: `stage/03-ai-chat-integration`
- Objective: conditional query rewriting, original + rewrite rank fusion,
  bounded PRF, and Recall@5/Hit@5/no-harm evaluation.
