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

---

## Development Workflow

Every non-trivial task follows six stages. Each stage uses either a **skill**
(repetitive process, runs interactively) or an **agent** (project role,
delegated work).

```
KICKOFF  →  PLAN  →  IMPLEMENT  →  VERIFY  →  CHECKPOINT  →  COMMIT
  │           │          │            │           │             │
  ▼           ▼          ▼            ▼           ▼             ▼
/stage-    project-   domain      /verification  /stage-    /preflight
kickoff    planner    agent(s)    or             checkpoint
(skill)    (agent)    (agents)    verify-agent   (skill)    (skill)
                                  (agent)
```

### Stage 1 — Kickoff: Scope & Initialize

**What**: Turn a broad ask into a scoped stage with task docs and a branch.

**Primary**: Invoke `/stage-kickoff` skill (interactive process). It will:
1. Clarify scope — restate goal, outcome, affected apps, assumptions.
2. Inspect current repo state and prior stage docs.
3. Create/prepare the stage branch (`stage-XX-short-slug`).
4. Create `docs/tasks/stage-XX-slug/` with `README.md` + `tasks.md`.
5. Optionally create `requirements.md`, `analysis.md`, `plan.md`.

**Output**: A stage directory with a task checklist ready for planning.

### Stage 2 — Plan: Design the Approach

**What**: Analyze current state and produce a concrete implementation plan.

**Primary**: Delegate to `project-planner-agent` (architect role). It produces:
- `requirements.md` — what must be true when done.
- `analysis.md` — current state, risks, existing patterns.
- `plan.md` — implementation approach, workstreams, file-level changes.
- `tasks.md` — small, checkable subtasks grouped by workstream.

**Skip when**: Single-file fix, well-understood pattern, or kickoff docs already
provide enough direction.

### Stage 3 — Implement: Write the Code

**What**: Execute the task checklist with the right domain expert.

Delegate to the appropriate **agent** (project role):

| Layer | Agent (role) | Use for |
|-------|-------------|---------|
| Python / RAG | `backend-rag-agent` | RAG, agent harness, retrieval, evals, prompts, tool schemas, policy rules |
| NestJS BFF | `backend-bff-agent` | Controllers, DTOs, SSE proxy, error mapping, API contracts |
| React Frontend | `frontend-ui-agent` | Screens, chat, stores, routing, citations, accessibility |

Each agent is a self-contained domain expert — it carries its engineering rules
inline and works independently. Delegate file-scoped work to agents; keep
cross-cutting orchestration in the main conversation.

**Implementation rules** (all layers):
- Read existing code before designing changes; follow local patterns.
- Keep edits scoped; no unrelated refactors.
- Typed interfaces > ad hoc string parsing.
- Don't silently swallow errors.
- No new dependencies without clear justification.
- Frontend: explicit variants + composition > many boolean mode props.
- Python: deterministic policy in code/structured data, not prompts.
- Sanitize model-generated Markdown/HTML in frontend.

### Stage 4 — Verify: Run Checks

**What**: Confirm the implementation works and doesn't break contracts.

| Tool | Type | When |
|------|------|------|
| `/verification` | Skill (process) | Interactive: discuss failures, fix inline |
| `verification-agent` | Agent (QA role) | Delegate: run all checks autonomously, report results |

| Area | Command |
|------|---------|
| Frontend | `pnpm --filter ./apps/frontend build` |
| BFF | `pnpm --filter ./apps/backend build && pnpm --filter ./apps/backend test` |
| Python | `cd apps/backend-python && python -m pytest` |
| RAG / evals | `cd apps/backend-python && python -m app.evaluation.run_agentic_rag_eval` |
| Cross-workspace | `pnpm build` |

If verification cannot run, report why and mark it as a future gate.

### Stage 5 — Checkpoint: Close & Document

**What**: Mark tasks complete, record review findings, prepare for commit/PR.

**Primary**: Invoke `/stage-checkpoint` skill (interactive process). It will:
1. Mark completed subtasks in `tasks.md`.
2. Update stage `README.md` status.
3. Record review findings in `review.md`.
4. Prepare `upload-notes.md` with branch, commit message, PR summary.
5. Report what changed, what ran, remaining risk, and next-stage recommendation.

**Git safety**: Never commit to `main` directly. Stage only intended files.
Request approval before destructive operations.

### Stage 6 — Commit: Final Quality Gate

**What**: Final pre-commit check before pushing.

**Primary**: Invoke `/preflight` skill (process). It runs:
scope → lint → build → test → verdict.

| Signal | Verdict |
|--------|---------|
| All checks pass | ✅ Ready to commit |
| Lint-only failures | ⚠️ Fix and re-run |
| Build or test failures | ❌ Blocked |

---

## Tool Reference

### Agents — Project Development Roles

Delegate via the Agent tool. Each agent is a self-contained domain expert.

| Agent | Role | Stage |
|-------|------|-------|
| `project-planner-agent` | Architect / Tech Lead | Plan |
| `backend-rag-agent` | Python/RAG Developer | Implement |
| `backend-bff-agent` | NestJS BFF Developer | Implement |
| `frontend-ui-agent` | React Frontend Developer | Implement |
| `verification-agent` | QA Engineer | Verify |
| `frontend-interview-agent` | Interview Coach | (special) |

### Skills — Repetitive Workflow Processes

Invoke via `/skill-name` or the Skill tool. Each skill is an interactive process.

| Skill | Process | Stage |
|-------|---------|-------|
| `/stage-kickoff` | Scope → branch → docs → task list | Kickoff |
| `/stage-checkpoint` | Update docs → verify → review → prepare git | Checkpoint |
| `/verification` | Select checks → run → analyze failures → report risk | Verify |
| `/preflight` | Scope → lint → build → test → verdict | Commit |
| `/frontend-interview` | Interview Q&A grounded in real code | (special) |

### Shared Reference Checklists

Agents read these from `.claude/references/` for detailed guidance:

| Reference | Domain |
|-----------|--------|
| `agent-engineering.md` | Prompt, tool, state, memory, cost, safety design |
| `rag-checklist.md` | RAG, citation, and policy QA checks |
| `evaluation.md` | Evaluation design and release gates |
| `bff-checklist.md` | NestJS BFF implementation and review |
| `ui-checklist.md` | Frontend UI implementation and review |
| `chat-ui.md` | Chat-specific interaction rules |
| `verification-checklist.md` | Area-specific verification checks |

---

## RAG & Policy Safety

- Prefer GOV.UK-backed answers with citations; mark source authority clearly.
- Ask clarifying questions when user facts are insufficient — never guess eligibility.
- Router, retrieval, citation, or fee-lookup changes → update evals when practical.
- The product is information assistance, not professional legal advice — state this.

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

## Safety

- Don't overwrite or revert user changes you didn't make.
- No destructive commands unless explicitly requested.
- No secrets, tokens, credentials, private data, or local datasets in commits.
- Don't change git remotes, branch history, or repo identity unless asked.
- Never commit directly to `main`; branch first.
