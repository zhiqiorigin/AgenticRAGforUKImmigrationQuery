# UKImmigrationCompass Agent Instructions

This file defines how Claude Code should work in this repository. Keep work
structured, documented when useful, and verified before reporting completion.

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
.claude/             Claude Code: skills, agents, references (shared via git)
tools/               Local scripts
```

## Architecture Boundaries

| Layer | Owns | Must NOT |
|-------|------|---------|
| `apps/backend-python` | RAG, retrieval, citations, agent harness, eval, GOV.UK ingestion, policy answers | — |
| `apps/backend` (BFF) | DTOs, auth, error mapping, proxying, metrics, API contract stability | Duplicate Python policy logic |
| `apps/frontend` | UI, routing, state, rendering, user flows | Direct Python calls; invent response fields |
| `packages/*` | Only genuinely shared code | — |

## Design Principle

- **Skills** = repetitive workflow processes (run interactively in the main conversation)
- **Agents** = project development roles (delegated, self-contained, work independently)

## Development Workflow

```
KICKOFF  →  PLAN  →  IMPLEMENT  →  VERIFY  →  CHECKPOINT  →  COMMIT
  │           │          │            │           │             │
  ▼           ▼          ▼            ▼           ▼             ▼
/stage-    project-   domain      /verification  /stage-    /preflight
kickoff    planner    agent(s)    or             checkpoint
(skill)    (agent)    (agents)    verify-agent   (skill)    (skill)
                                  (agent)
```

### Stage tools at a glance

| Stage | Primary Tool | Type | What it does |
|-------|-------------|------|-------------|
| Kickoff | `/stage-kickoff` | Skill (process) | Scope, branch, create task docs |
| Plan | `project-planner-agent` | Agent (architect) | Requirements → analysis → plan → tasks |
| Implement | Domain agent | Agent (developer) | Write code for specific layer |
| Verify | `/verification` or `verification-agent` | Skill or agent | Run builds, tests, evals |
| Checkpoint | `/stage-checkpoint` | Skill (process) | Update docs, review, prepare git/PR |
| Commit | `/preflight` | Skill (process) | Lint → build → test → verdict |

### Domain agents for Implementation

| Layer | Agent (role) |
|-------|-------------|
| Python / RAG | `backend-rag-agent` |
| NestJS BFF | `backend-bff-agent` |
| React Frontend | `frontend-ui-agent` |

### Small fixes

For single-file fixes or trivial changes, skip the stage docs but still:
read first → edit scoped → verify → report.

## Agent Inventory (`.claude/agents/`)

Project development roles — delegate via the Agent tool:

| Agent | Role | File |
|-------|------|------|
| `project-planner-agent` | Architect / Tech Lead | `project-planner-agent.md` |
| `backend-rag-agent` | Python/RAG Developer | `backend-rag-agent.md` |
| `backend-bff-agent` | NestJS BFF Developer | `backend-bff-agent.md` |
| `frontend-ui-agent` | React Frontend Developer | `frontend-ui-agent.md` |
| `verification-agent` | QA Engineer | `verification-agent.md` |
| `frontend-interview-agent` | Interview Coach | `frontend-interview-agent.md` |

## Skill Inventory (`.claude/skills/`)

Repetitive workflow processes — invoke via `/skill-name`:

| Skill | Process | Directory |
|-------|---------|-----------|
| `/stage-kickoff` | Stage initialization | `skills/stage-kickoff/` |
| `/stage-checkpoint` | Stage closure | `skills/stage-checkpoint/` |
| `/verification` | Verification workflow | `skills/verification/` |
| `/preflight` | Pre-commit quality gate | `skills/preflight/` |
| `/frontend-interview` | Interview preparation | `skills/frontend-interview/` |

## Shared References (`.claude/references/`)

Agents read these for detailed domain guidance:

| Reference | Domain |
|-----------|--------|
| `agent-engineering.md` | Prompt, tool, state, memory, cost, safety design |
| `rag-checklist.md` | RAG, citation, and policy QA checks |
| `evaluation.md` | Evaluation design and release gates |
| `bff-checklist.md` | NestJS BFF implementation and review |
| `ui-checklist.md` | Frontend UI implementation and review |
| `chat-ui.md` | Chat-specific interaction rules |
| `verification-checklist.md` | Area-specific verification checks |
| `workflow-guide.md` | Full workflow guide with examples |

## Documentation

- `docs/tasks/<stage-slug>/` — stage-specific requirements, analysis, plans, tasks.
- `docs/` — long-lived architecture, product, and setup docs.
- `.claude/references/` — shared domain checklists for agents.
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

## Safety

- The working tree may contain user changes. Do not overwrite or revert changes
  you did not make.
- Do not use destructive commands unless explicitly requested.
- Do not commit secrets, tokens, credentials, private data, or local generated
  datasets.
- Do not change Git remotes, branch history, or repository identity unless
  explicitly requested.
