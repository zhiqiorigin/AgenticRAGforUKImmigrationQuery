# UKImmigrationCompass Agent Instructions

This file defines how Codex should work in this repository. Keep work structured,
documented when useful, and verified before reporting completion.

## Project

UKImmigrationCompass is an AI assistant for UK visa & immigration policy powered
by Agentic RAG. It helps users understand GOV.UK guidance, fees, eligibility,
document requirements, and application workflows. **It is not legal advice.**

```text
apps/frontend        Vite + React 19 + TypeScript + Tailwind CSS 4 + Zustand
apps/backend         NestJS BFF (proxies Python, stable frontend APIs)
apps/backend-python  FastAPI RAG / Agentic RAG (owns policy reasoning)
packages/*           Shared workspace packages
docs/                Architecture, product docs, tasks
.agents/             Codex: skills, subagents, references (shared via git)
tools/               Local scripts
```

## Architecture Boundaries

| Layer | Owns | Must NOT |
|-------|------|---------|
| `apps/backend-python` | RAG, retrieval, citations, agent harness, eval, GOV.UK ingestion, policy answers | — |
| `apps/backend` (BFF) | DTOs, auth, error mapping, proxying, metrics, API contract stability | Duplicate Python policy logic |
| `apps/frontend` | UI, routing, state, rendering, user flows | Direct Python calls; invent response fields |
| `packages/*` | Only genuinely shared code | — |

## Subagents & Skills

Prefer delegating substantive work to the right subagent profile. Each profile
is in `.agents/subagents/` and references the relevant skill from `.agents/skills/`.

| Subagent profile | When to use |
|------------------|-------------|
| `backend-rag-agent` | Python backend: RAG, agent harness, retrieval, eval, prompts, tool schemas, policy rules |
| `frontend-ui-agent` | React UI: screens, chat, stores, routing, citations, accessibility, visual QA |
| `verification-agent` | After implementation: select + run the right checks, report residual risk |
| `project-planner-agent` | Before large work: turn a broad ask into requirements → analysis → plan → tasks |

Skills provide detailed conventions per domain (`ukvisacompass-*` prefix):

| Skill | Domain |
|-------|--------|
| `ukvisacompass-ai-expert` | Agent engineering contracts, RAG, eval design, prompts, tool schemas |
| `ukvisacompass-bff-expert` | NestJS modules, DTOs, error mapping, SSE proxy |
| `ukvisacompass-frontend-ui` | React patterns, chat UI, Markdown sanitization, citations |
| `ukvisacompass-verification` | Command matrix, verification gates, reporting templates |
| `ukvisacompass-stage-kickoff` | New task: scope → docs → branch → task checklist |
| `ukvisacompass-stage-checkpoint` | Close stage: update progress, verify, prepare git/PR |

## Default Workflow

For non-trivial work, follow this sequence before coding:

1. **Clarify requirement**: restate the goal, outcome, scope, affected areas,
   assumptions, and likely verification.
2. **Write requirements** when useful: `docs/tasks/<task-slug>/requirements.md`.
3. **Analyze current project**: `docs/tasks/<task-slug>/analysis.md`. Cover
   existing files, data/UI flow, risks, conventions, and tests.
4. **Propose the plan**: `docs/tasks/<task-slug>/plan.md`. Include approach,
   alternatives, file-level changes, and verification.
5. **Break down tasks**: `docs/tasks/<task-slug>/tasks.md`. One overall task
   plus small subtasks.
6. **Implement** with scoped edits.
7. **Verify and report** what changed, what ran, and remaining risk.

Small obvious fixes do not need all four task documents. Use judgment, but keep
the reasoning clear enough that the next coding step is easier.

## Documentation

- `docs/tasks/<task-slug>/`  for task-specific requirements, analysis, plans,
  and task breakdowns.
- `docs/` for long-lived architecture, product, and setup docs.
- `.agents/skills/` only for reusable agent workflows, not one-off notes.
- If changing setup, commands, architecture, API behavior, or RAG behavior,
  update the relevant docs.

## Coding Rules

- Read existing code before designing changes.
- Prefer local patterns, helpers, components, services, and folder structure.
- Keep edits scoped to the user request; avoid unrelated refactors.
- Use typed interfaces and structured data over ad hoc string parsing.
- Do not silently swallow errors.
- Do not introduce dependencies unless clearly justified.

## RAG & Policy Rules

- Prefer GOV.UK-backed answers with citations where supported.
- Ask clarifying questions when user facts are insufficient — never guess
  eligibility or fees.
- For fees, eligibility, routes, documents, and policy rules, prefer structured
  data or existing retrieval/tooling paths before fragile string matching.
- Changes to router, retrieval, citations, fee lookup, or answer generation
  should update or run evaluation when practical.

## Frontend Rules

- The frontend uses React 19, Vite, TypeScript, Tailwind CSS 4, Zustand, React
  Router, and React Markdown.
- Build actual product screens, not marketing pages, unless requested.
- Keep UI task-oriented: answers, citations, reliability, case context, and next
  actions matter more than decoration.
- For complex UI, prefer explicit variants and composition over many boolean
  mode props.
- Sanitize or constrain model-generated Markdown/HTML.

## Common Commands

```bash
pnpm install
pnpm dev
pnpm build
pnpm --filter ./apps/frontend build
pnpm --filter ./apps/backend build
pnpm --filter ./apps/backend test
```

Python backend:

```bash
cd apps/backend-python
python -m pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
python -m pytest
python -m app.evaluation.run_agentic_rag_eval
```

## Verification

| Area | Command |
|------|---------|
| Frontend | `pnpm --filter ./apps/frontend build` |
| BFF | `pnpm --filter ./apps/backend build && pnpm --filter ./apps/backend test` |
| Python backend | `cd apps/backend-python && python -m pytest` |
| RAG / policy | `cd apps/backend-python && python -m app.evaluation.run_agentic_rag_eval` |
| Cross-workspace | `pnpm build` |

If verification cannot be run, say why.

## Safety

- The working tree may contain user changes. Do not overwrite or revert changes
  you did not make.
- Do not use destructive commands unless explicitly requested.
- Do not commit secrets, tokens, credentials, private data, or local generated
  datasets.
- Do not change Git remotes, branch history, or repository identity unless
  explicitly requested.
