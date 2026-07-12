# UKImmigrationCompass Agent Instructions

This file defines how Codex should work in this repository. Keep work
structured, documented when useful, and verified before reporting completion.

## Project Context

UKImmigrationCompass is an AI assistant for UK visa and immigration policy. It helps
users understand GOV.UK guidance, fees, document requirements, eligibility,
application workflows, and supporting evidence. It is not a replacement for
professional legal advice.

Repository structure:

```text
apps/frontend        Vite + React 19 frontend
apps/backend         NestJS Backend-for-Frontend
apps/backend-python  FastAPI RAG / Agentic RAG backend
packages/*           Shared workspace packages
docs/                Project documentation
.agents/skills       Reusable agent skills and workflows
tools/               Local scripts
```

## Architecture Boundaries

- `apps/backend-python` owns RAG, Agentic RAG, retrieval, GOV.UK ingestion,
  citations, evaluation, and policy-answer behavior.
- `apps/backend` is the BFF. It should expose stable frontend APIs and proxy or
  normalize Python backend behavior, not duplicate policy reasoning.
- `apps/frontend` owns UI, routing, client state, rendering, and user flows.
- `packages/*` is only for code genuinely shared across apps.

## Default Workflow

For non-trivial work, follow this sequence before coding:

1. **Clarify requirement**: restate the goal, outcome, scope, affected areas,
   assumptions, and likely verification.
2. **Write requirements** when useful:
   `docs/tasks/<task-slug>/requirements.md`.
3. **Analyze current project**:
   `docs/tasks/<task-slug>/analysis.md`.
   Cover existing files, data/UI flow, risks, conventions, and tests.
4. **Propose the plan**:
   `docs/tasks/<task-slug>/plan.md`.
   Include approach, alternatives, file-level changes, and verification.
5. **Break down tasks**:
   `docs/tasks/<task-slug>/tasks.md`.
   Track one overall task plus small subtasks.
6. **Implement** with scoped edits.
7. **Verify and report** what changed, what ran, and remaining risk.

Small obvious fixes do not need all four task documents. Use judgment, but keep
the reasoning clear enough that the next coding step is easier.

## Documentation Rules

- Use `docs/tasks/<task-slug>/` for task-specific requirements, analysis, plans,
  and task breakdowns.
- Use `docs/` for long-lived architecture, product, and setup docs.
- Use `.agents/skills/` only for reusable agent workflows, not one-off notes.
- If changing setup, commands, architecture, API behavior, or RAG behavior,
  update the relevant docs.

## Coding Rules

- Read existing code before designing changes.
- Prefer local patterns, helpers, components, services, and folder structure.
- Keep edits scoped to the user request.
- Avoid unrelated refactors and generated-file churn.
- Use typed interfaces and structured data over ad hoc string parsing.
- Do not silently swallow errors.
- Do not introduce dependencies unless clearly justified.

## RAG And Policy Rules

- Prefer GOV.UK-backed answers with citations where supported.
- Ask clarifying questions when user facts are insufficient.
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

```powershell
pnpm install
pnpm dev
pnpm build
pnpm --filter ./apps/frontend build
pnpm --filter ./apps/backend build
pnpm --filter ./apps/backend test
```

Python backend:

```powershell
cd apps/backend-python
python -m pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
python -m pytest
python -m app.evaluation.run_agentic_rag_eval
```

## Verification

- Frontend changes: run `pnpm --filter ./apps/frontend build`.
- BFF changes: run `pnpm --filter ./apps/backend build` and relevant tests.
- Python backend changes: run `python -m pytest` from `apps/backend-python`.
- RAG/policy behavior changes: run the relevant evaluation when practical.
- Cross-workspace changes: run `pnpm build`.

If verification cannot be run, say why.

## Safety

- The working tree may contain user changes. Do not overwrite or revert changes
  you did not make.
- Do not use destructive commands unless explicitly requested.
- Do not commit secrets, tokens, credentials, private data, or local generated
  datasets.
- Do not change Git remotes, branch history, or repository identity unless
  explicitly requested.
