# CLAUDE.md — UKImmigrationCompass (Memora)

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
.claude/             Claude Code: skills, agents (shared via git)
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

Prefer delegating substantive work to the right subagent. Each knows its domain
and reads AGENTS.md for context.

| Subagent | When to use |
|----------|-------------|
| `backend-rag-agent` | Python backend: RAG, agent harness, retrieval, eval, prompts, tool schemas |
| `backend-bff-agent` | NestJS BFF: controllers, DTOs, error mapping, SSE proxy |
| `frontend-ui-agent` | React UI: screens, chat, stores, routing, accessibility, visual QA |
| `verification-agent` | After implementation: select + run the right checks, report risk |
| `project-planner-agent` | Before large work: turn a broad ask into requirements → analysis → plan → tasks |
| `frontend-interview-agent` | Interview prep: answer questions grounded in real code, improve draft answers |

Skills provide detailed conventions; invoke via `/skill-name` or the Skill tool:

- `/frontend-ui` — React component patterns, chat UI, Markdown sanitization
- `/ai-expert` — Agent engineering contracts, RAG, eval design
- `/bff-expert` — NestJS module boundaries, DTO contracts, error mapping
- `/verification` — Command matrix and reporting templates
- `/stage-kickoff` — New task/milestone: scope → docs → branch → task checklist
- `/stage-checkpoint` — Close a stage: update progress, verify, prepare git/PR
- `/frontend-interview` — Interview methodology and quality checklist

## Workflow

For non-trivial work:
1. Clarify the ask — restate goal, scope, affected areas, verification
2. If the task is large, delegate to `project-planner-agent` to produce
   `docs/tasks/<slug>/requirements.md` → `analysis.md` → `plan.md` → `tasks.md`
3. Delegate implementation to the domain subagent
4. Verify with `verification-agent` or run the right command (see below)
5. Report what changed, what ran, remaining risk

Small fixes: read first, edit scoped, verify, report. Skip the task docs but
keep your reasoning clear.

## Coding Rules

- Read existing code before designing changes; follow local patterns
- Keep edits scoped; no unrelated refactors
- Typed interfaces > ad hoc string parsing
- Don't silently swallow errors
- No new dependencies without clear justification
- Frontend: explicit variants + composition > many boolean mode props
- Python: deterministic policy in code/structured data, not prompts
- Sanitize model-generated Markdown/HTML in frontend

## Verification Matrix

| Area | Command |
|------|---------|
| Frontend | `pnpm --filter ./apps/frontend build` |
| BFF | `pnpm --filter ./apps/backend build && pnpm --filter ./apps/backend test` |
| Python | `cd apps/backend-python && python -m pytest` |
| RAG / evals | `cd apps/backend-python && python -m app.evaluation.run_agentic_rag_eval` |
| Cross-workspace | `pnpm build` |

If verification can't run, say why.

## Common Commands

```bash
pnpm install
pnpm dev
pnpm build

# Scoped
pnpm --filter ./apps/frontend build
pnpm --filter ./apps/backend build
pnpm --filter ./apps/backend test

# Python
cd apps/backend-python
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
python -m pytest
```

## RAG & Policy Safety

- Prefer GOV.UK-backed answers with citations; mark source authority clearly
- Ask clarifying questions when user facts are insufficient — never guess eligibility
- Router, retrieval, citation, or fee-lookup changes → update evals when practical
- The product is information assistance, not professional legal advice — state this

## Safety

- Don't overwrite or revert user changes you didn't make
- No destructive commands unless explicitly requested
- No secrets, tokens, credentials, private data, or local datasets in commits
- Don't change git remotes, branch history, or repo identity unless asked
- Never commit directly to `main`; branch first
