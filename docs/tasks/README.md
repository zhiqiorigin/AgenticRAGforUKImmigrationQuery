# Project Task Stages

This directory tracks implementation stages for UKVisaCompass.

## Stages

| Stage | Directory | Status | Meaning |
| --- | --- | --- | --- |
| 01 | `stage-01-frontend-foundation` | Completed baseline | Frontend foundation UI for public/workspace shell and assistant experience |
| 02 | `stage-02-backend-rebuild` | Planned / active next | Stabilize Python Agentic RAG backend, API contracts, ingestion, evaluation, and backend docs |
| 03 | `stage-03-frontend-backend-integration` | Planned | Connect frontend and NestJS BFF to stable Python backend, verify chat, citations, streaming, and errors |
| 04 | `stage-04-user-workspace-auth` | Draft direction | User/auth/workspace ownership mainly in NestJS BFF and frontend |
| 05 | `stage-05-production-hardening` | Draft direction | Accessibility, browser QA, evals, docs, deployment readiness |

## Current Upload Stage

Use Stage 01 for the current code checkpoint:

- Branch suggestion: `stage/01-frontend-foundation`
- Commit message suggestion: `feat(frontend): complete workspace assistant foundation`
- Tag suggestion after merge or checkpoint: `stage-01-frontend-foundation`

## Next Active Stage

Use Stage 02 for the next backend checkpoint:

- Directory: `stage-02-backend-rebuild`
- Branch suggestion: `stage-02-backend-rebuild`
- Commit message suggestion: `feat(backend-python): stabilize agentic rag backend`

## Later Direction Draft

This is only a rough direction, not a committed plan.

- Stage 03: wire NestJS BFF and frontend to the stable Python backend.
- Stage 04: add user/auth/workspace ownership in the BFF and frontend; Python
  only receives user/case context for RAG execution.
- Stage 05: harden production readiness, QA, evaluation, docs, and deployment.
