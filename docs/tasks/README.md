# Project Task Stages

This directory tracks implementation stages for UKVisaCompass.

## Stages

| Stage | Directory | Status | Meaning |
| --- | --- | --- | --- |
| 01 | `stage-01-frontend-foundation` | Completed baseline | Frontend foundation UI for public/workspace shell and assistant experience |
| 02 | `stage-02-backend-rebuild` | evaluation contract and shortTest quality correction active | Make answer-type evaluation valid, then reduce false refusal and improve scope, retrieval, and Reflection without losing grounding |
| 03 | `stage-03-python-bff-integration` | Planned | Build the NestJS BFF interface to the stable Python backend |
| 04 | `stage-04-frontend-bff-integration` | Draft direction | Connect frontend workflows to the NestJS BFF contract |
| 05 | `stage-05-user-workspace-auth` | Draft direction | User/auth/workspace ownership mainly in NestJS BFF and frontend |
| 06 | `stage-06-commercial-agentic-product-evolution` | Reserved future | Commercial agentic product expansion: Application Readiness, audit, monitoring, and optional LangGraph orchestration |
| 07 | `stage-07-production-hardening` | Draft direction | Accessibility, browser QA, evals, docs, deployment readiness |

## Current Upload Stage

Stage 01 is the completed frontend checkpoint:

- Branch suggestion: `stage/01-frontend-foundation`
- Commit message suggestion: `feat(frontend): complete workspace assistant foundation`
- Tag suggestion after merge or checkpoint: `stage-01-frontend-foundation`

## Active Stage

Use Stage 02 for the current backend checkpoint:

- Directory: `stage-02-backend-rebuild`
- Branch suggestion: `stage-02-backend-rebuild`
- Commit message suggestion: `docs(stage): checkpoint backend-python stage 02`

## Later Direction Draft

This is only a rough direction, not a committed plan.

- Stage 03: build the Python backend to NestJS BFF interface.
- Stage 04: wire frontend workflows to the NestJS BFF interface.
- Stage 05: add user/auth/workspace ownership in the BFF and frontend; Python
  only receives user/case context for RAG execution.
- Stage 06: reserve commercial agentic product evolution after the thesis-stage
  Policy Evidence Agentic RAG and BFF/frontend integration are stable. Expected
  direction: Task Orchestrator, Application Readiness Agent, Case Fact Store,
  Application Workspace, Evidence Hub hardening, Response Verification Gate,
  Human Review Escalation, audit logs, monitoring, and optional LangGraph
  orchestration.
- Stage 07: harden production readiness, QA, evaluation, docs, and deployment.

Stage 06 is intentionally a placeholder. It should not expand Stage 02 scope;
Stage 02 only needs to preserve compatibility through clear `agent_state`,
reflection verdict, citation, and evidence-pack semantics.
