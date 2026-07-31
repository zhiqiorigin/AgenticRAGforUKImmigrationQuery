# UKImmigrationCompass 任务阶段索引

本目录用于记录 UKImmigrationCompass 的阶段性需求、分析、计划、任务清单和验收记录。

## 阶段列表

| Stage | Directory | Status | Meaning |
| --- | --- | --- | --- |
| 01 | `stage-01-frontend-foundation` | Completed baseline | 前端 public/workspace shell 与 assistant 基础体验 |
| 02 | `stage-02-backend-rebuild` | Active backend quality work | Agentic RAG、检索、证据控制、评估与回答质量优化 |
| 03 | `stage-03-ai-chat-integration` | Active frontend product definition | 概览、AI 助手、我的申请、政策导航四入口及申请流程闭环 |
| 04 | `stage-04-end-to-end-agentic-workflows` | Active | 真实 Agent 状态、对话记忆、申请流程生成、多签证流程与政策知识展示 |
| 05 | `stage-05-production-foundations` | Active | PostgreSQL 申请持久化先行，随后推进认证、持久审计和生产监控 |
| 06 | `stage-06-commercial-agentic-product-evolution` | Reserved future | 商业化 agentic 产品演进，例如 readiness、evidence hub、human review、orchestration |
| 07 | `stage-07-production-hardening` | Draft direction | Accessibility、browser QA、evals、docs 和部署准备 |

## 当前重点

Stage 03 已经完成 BFF 模块化和部分前端接入基础；当前以 `stage-03-ai-chat-integration/prd.md` 为产品单一事实源，并以 `core-interface-spec.md` 约束四个核心入口的区域摆放、输入操作和跨页面流程。优先完成单一当前申请上下文、AI proposal 审核、流程编辑和政策层级导航。Python streaming 暂不作为前端产品定义的阻塞项。

2026-07-19 的下一项产品集成优先级是打通“前端当前申请 -> BFF Case -> AI 对话上下文”：先让固定开发用户的当前申请在 BFF 创建、恢复和更新，再由 conversation/chat 请求携带可信 `caseId`。完成真实端到端 smoke 后，再处理真实 streaming relay 和数据库持久化。

Stage 04 已重新定义为端到端 Agentic 产品流程联通。在继续使用固定开发用户的前提下，
优先完成真实 Agent 执行状态、conversation memory、历史总结到申请流程、三种签证的
schema-driven 流程，以及 GOV.UK 数据库和政策知识展示。原 Stage 04 的认证、产品长期
持久化、持久审计和生产监控统一移动至 Stage 05。

## 分支建议

- Stage 03：`stage/03-ai-chat-integration`
- Stage 04：当前沿用 `stage/04-bff-production-readiness`，推荐后续改名为 `stage/04-end-to-end-agentic-workflows`
- Stage 05：`stage/05-production-foundations`

## Next Active Stage

- Directory: `stage-05-production-foundations`
- Branch: `stage/04-bff-production-readiness`
- Commit message suggestion: `feat(stage-05): persist applications in postgres`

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
- Status: Planned; architecture requirements complete, implementation not started.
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
