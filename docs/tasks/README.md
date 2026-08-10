# UKImmigrationCompass 任务阶段索引

## Active Performance Slice

- Directory: `stage-05-production-foundations/route-level-code-splitting`
- Status: In progress
- Objective: reduce initial JavaScript executed for public and workspace routes
  by converting non-shell route components to React Router lazy modules.

## Active Deployment Simplification Slice

- Directory: `stage-05-production-foundations/docker-one-command-startup`
- Status: In progress
- Objective: make the complete local production-style stack start with one
  Docker Compose command and use a same-origin browser API path.

## Next Performance Optimisation Plan

- Directory: `stage-05-production-foundations/frontend-performance-optimisation`
- Status: Planned
- Objective: improve first-load and interaction performance with dependency
  splitting, route-specific data loading, and rendering containment before any
  SSR/SSG migration.

## Stage 05 Current Checkpoint

- Directory: `stage-05-production-foundations/observability-monitoring-center`
- Status: Round 1 completed; Round 2 observability completed baseline
- Current working branch: `codex/stage-05-application-optimization`
- Recommended Round 2 branch: `codex/stage-05-observability-monitoring`
- Objective: add end-to-end observability, durable Token/cost accounting,
  privacy-safe product telemetry, and a protected frontend monitoring centre.
- Round 1 completed: authoritative Application Agent proposal workflow.
- Round 2: production observability, Token/cost monitoring, product telemetry,
  and a protected frontend monitoring centre.
- Round 3 deferred: real users, OIDC/JWT authentication and tenant isolation.

本目录用于记录 UKImmigrationCompass 的阶段性需求、分析、计划、任务清单和验收记录。

## 阶段列表

| Stage | Directory | Status | Meaning |
| --- | --- | --- | --- |
| 01 | `stage-01-frontend-foundation` | Completed baseline | 前端 public/workspace shell 与 assistant 基础体验 |
| 02 | `stage-02-backend-rebuild` | Active backend quality work | Agentic RAG、检索、证据控制、评估与回答质量优化 |
| 03 | `stage-03-ai-chat-integration` | Active frontend product definition | 概览、AI 助手、我的申请、政策导航四入口及申请流程闭环 |
| 04 | `stage-04-end-to-end-agentic-workflows` | Checkpoint complete; follow-ups remain | Agent Core、真实 SSE、对话记忆、多签证申请与政策知识展示基线 |
| 05 | `stage-05-production-foundations` | Round 2 completed baseline | Application proposal 与可观测性、Token/流量监控和前端监控中心已完成基线，之后推进认证与租户隔离 |
| 06 | `stage-06-commercial-agentic-product-evolution` | Reserved future | 商业化 agentic 产品演进，例如 readiness、evidence hub、human review、orchestration |
| 07 | `stage-07-production-hardening` | Draft direction | Accessibility、browser QA、evals、docs 和部署准备 |

## 当前重点

Stage 03 已经完成 BFF 模块化和部分前端接入基础；当前以 `stage-03-ai-chat-integration/prd.md` 为产品单一事实源，并以 `core-interface-spec.md` 约束四个核心入口的区域摆放、输入操作和跨页面流程。优先完成单一当前申请上下文、AI proposal 审核、流程编辑和政策层级导航。Python streaming 暂不作为前端产品定义的阻塞项。

2026-07-19 的下一项产品集成优先级是打通“前端当前申请 -> BFF Case -> AI 对话上下文”：先让固定开发用户的当前申请在 BFF 创建、恢复和更新，再由 conversation/chat 请求携带可信 `caseId`。完成真实端到端 smoke 后，再处理真实 streaming relay 和数据库持久化。

2026-08-01 源码复核确认：Stage 04 已形成 Agent Core、真实 SSE、混合检索、conversation/case
持久化、多签证申请流程、材料处理和政策导航的统一 checkpoint。Stage 05 的申请与对话
PostgreSQL 持久化也已提前落地，但真实身份认证尚未实现；登录/注册页面仍为静态 UI，
BFF 仍依赖固定开发用户。Stage 05 已拆为三轮：Round 1 完成 Application Agent 的
服务端 proposal、用户确认和版本化 apply；Round 2 建设生产可观测性、Token/成本账本、
产品埋点和前端监控中心；Round 3 再替换固定开发用户并实现租户隔离。

Stage 04 尚有一个独立产品后续：把当前前端本地生成的 AI 申请建议升级为服务端权威的
conversation summary / workflow proposal contract。它不阻塞认证基础设施的开工，但应在
持久审计和完整生产监控之前完成，以稳定最终产品数据与审计边界。

## 分支建议

- Stage 03：`stage/03-ai-chat-integration`
- Stage 04：当前沿用 `stage/04-bff-production-readiness`，推荐后续改名为 `stage/04-end-to-end-agentic-workflows`
- Stage 05 Round 1：`codex/stage-05-application-optimization`
- Stage 05 Round 2：`codex/stage-05-observability-monitoring`
- Stage 05 Round 3：`codex/stage-05-auth-tenant-isolation`

## Next Active Stage

- Directory: `stage-05-production-foundations`
- Branch suggestion: `codex/stage-05-auth-tenant-isolation`
- Completed slice: observability, Token/cost monitoring, product telemetry, and
  the protected operations page
- Next slice: real users, authentication, roles, and tenant isolation
- Commit message suggestion for the current checkpoint:
  `feat(observability): add monitoring foundations`

## Stage 03 Objective Accuracy Extension

Stage 03 also owns the O1 objective factual-accuracy expansion. The active
target is a frozen 72-case set with six cases per official GOV.UK topic,
constructed before inspecting new four-system outputs.

Stage 03 已进入 Reflection Agent v3 升级：先修复 D2 clean draft 与 accepted evidence 不一致的问题，再引入分维度 evidence audit、非模板化危险样本和安全 near-miss。执行计划见 `stage-03-ai-chat-integration/agent-workflow-evaluation/reflection-agent-v3-plan.md`。不得使用 test split 调参。

## Stage 03 Reflection Revision Loop

The next recorded Stage 03 task is to validate Reflection feedback before it is
sent to Agent 2. The production graph already performs one answer-revision loop;
the missing control is a typed, evidence-linked feedback contract and metrics
that distinguish successful correction from degradation of an already-correct
draft. See `stage-03-ai-chat-integration/agent-workflow-evaluation/reflection-answer-revision-loop.md`.

## Stage 03 Corrective Agent Routing

- Directory: `stage-03-ai-chat-integration/corrective-agent-routing`
- Status: Active implementation
- Current branch reused: `stage/03-ai-chat-integration`
- Objective: topic-scoped primary retrieval with a bounded global diagnostic
  fallback that attributes failures to Agent 1 routing or Agent 2 retrieval.

## Stage 03 Conditional Rewrite Retrieval

- Directory: `stage-03-ai-chat-integration/conditional-rewrite-retrieval`
- Status: Active implementation
- Current branch reused: `stage/03-ai-chat-integration`
- Objective: conditional query rewriting, original + rewrite rank fusion,
  bounded PRF, and Recall@5/Hit@5/no-harm evaluation.

## Stage 03 Objective Factual Accuracy Improvement

- Directory: `stage-03-ai-chat-integration/agent-workflow-evaluation/objective-accuracy-improvement`
- Status: Active implementation
- Current branch reused: `stage/03-ai-chat-integration`
- Objective: make Agentic RAG at least match Standard RAG on frozen objective
  factual accuracy without test-answer leakage or weaker evidence grounding.

## Stage 03 Application Guided Workflow

- Directory: `stage-03-ai-chat-integration/application-guided-workflow`
- Status: Active implementation
- Current branch reused: `stage/03-ai-chat-integration`
- Objective: render the Student visa application as an ordered JSON-driven
  process with fields and materials embedded in each stage.

## Stage 04 Policy Knowledge Graph

- Design: `apps/frontend/src/features/policy-graph/IMPLEMENTATION_SPEC.md`
- Status: Active frontend WebGL implementation.
- Scope: Python graph read API, BFF contract, Obsidian-style lazy frontend graph, and accessible hierarchy fallback.
- Active slice: replace the prototype HTML/SVG renderer with Sigma.js, Graphology,
  and a ForceAtlas2 worker; add cinematic navigation, neighborhood focus, drag,
  reduced-motion, and performance fallbacks while preserving the hierarchy view.
- Active UI refactor: share the policy detail request contract, safe Markdown
  renderer, content states, and source actions across Graph and Hierarchy while
  keeping their drawer/page layouts explicit.

## Stage 04 Application Frontend Component Refactor

- Design: `stage-04-end-to-end-agentic-workflows/application-frontend-component-refactor.md`
- Status: Active implementation.
- Current branch reused: `stage/04-bff-production-readiness`.
- Scope: split the application page shell, header, tabs, proposals, history,
  and export UI into explicit components while preserving the existing
  schema-driven Student, Skilled Worker, and Family workflows.

## Stage 04 Application Portfolio Management

- Design: `stage-04-end-to-end-agentic-workflows/application-portfolio-management.md`
- Status: Active implementation.
- Current branch reused: `stage/04-bff-production-readiness`.
- Scope: conversation-style application list, switching, create-another flow,
  and recoverable archive-delete with per-case frontend workflow isolation.

## Stage 04 Application Material Pack Export

- Design: `stage-04-end-to-end-agentic-workflows/application-material-pack-export.md`
- Status: Active implementation.
- Current branch reused: `stage/04-bff-production-readiness`.
- Scope: durable material upload, individual file access, PDF preparation guide,
  ZIP handoff pack, export records, and frontend export workflow.

## Stage 04 Agent Core Runtime Refactor Substage

- Directory: `stage-04-end-to-end-agentic-workflows/agent-architecture-refactor`
- Status: Checkpoint complete; production runtime and verification landed, legacy baseline cleanup deferred.
- Branch: `codex/stage-04-agent-architecture-refactor`
- Objective: consolidate the fragmented Agent V2 Core behind one public service,
  introduce an extensible route-agent boundary, route basic policy
  questions through a bounded ReAct retrieval loop, and expose one
  `knowledge_base_search` tool backed by parallel dense/sparse retrieval, RRF
  fusion, and neural reranking. A centralized Tool Catalog and Agent Harness
  enforce constraints, authorization, validation, retry, and resumable recovery.
  The pasted reference project's tool-call/ToolMessage loop informs the concrete
  ReAct control flow, with deterministic evidence gating added before publish.
  Target ownership groups model providers, Agent design, and retrieval methods
  under `model_providers/`, `agent_core/`, and `retrieval/methods/`.
