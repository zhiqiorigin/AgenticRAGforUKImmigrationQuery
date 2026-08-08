# Development Workflow Guide

How to use skills and agents through a complete development stage, from idea to commit.

## The Six Stages

```
KICKOFF  →  PLAN  →  IMPLEMENT  →  VERIFY  →  CHECKPOINT  →  COMMIT
```

Each stage has a primary tool. Choose the form (skill or agent) based on how
you want to work.

## Stage-by-Stage Guide

### Stage 1 — Kickoff: Start the Work

**Goal**: Turn a broad ask into a scoped stage with a task checklist.

| Tool | Type | When to use |
|------|------|-------------|
| `/stage-kickoff` | Skill | Work interactively — discuss scope, get approval on branch name |
| `stage-kickoff-agent` | Agent | Delegate — agent inspects, creates branch, writes all docs autonomously |

**Deliverables**: `docs/tasks/stage-XX-slug/` with `README.md` + `tasks.md`

**Example prompts**:
- "Start a new stage for adding dark mode" → use `/stage-kickoff`
- "Kick off stage 06, scope is improving RAG retrieval latency" → delegate to `stage-kickoff-agent`

### Stage 2 — Plan: Design the Approach

**Goal**: Analyze current state and produce a concrete implementation plan.

| Tool | Type | When to use |
|------|------|-------------|
| `project-planner-agent` | Agent | Always — planning benefits from independent analysis |

**Deliverables**: `requirements.md`, `analysis.md`, `plan.md`, detailed `tasks.md`

**Skip when**: Single-file fix, well-understood pattern, or kickoff docs already
provide enough direction.

**Example prompt**: "Plan the dark mode implementation — analyze current theme
usage, propose approach, break into subtasks."

### Stage 3 — Implement: Write Code

**Goal**: Execute the task checklist, writing production-ready code.

| Layer | Skill (work directly) | Agent (delegate) |
|-------|----------------------|-----------------|
| Python / RAG | `/ai-expert` | `backend-rag-agent` |
| NestJS BFF | `/bff-expert` | `backend-bff-agent` |
| React Frontend | `/frontend-ui` | `frontend-ui-agent` |

**Skill**: Loads domain conventions into the current conversation. Best when you
want to discuss, iterate, and review inline.

**Agent**: Self-contained, works independently. Best for scoped, file-level
implementation tasks. Delegate multiple agents in parallel for independent
workstreams.

**Example prompts**:
- "Add a dark mode toggle to the settings — use the frontend conventions" → `/frontend-ui`
- "Implement the theme store and CSS variables for dark mode" → delegate to `frontend-ui-agent`

### Stage 4 — Verify: Run Checks

**Goal**: Confirm the implementation works and doesn't break existing contracts.

| Tool | Type | When to use |
|------|------|-------------|
| `/verification` | Skill | Interactive: run checks, discuss failures, fix inline |
| `verification-agent` | Agent | Delegate: agent selects and runs all relevant checks, reports results |

**Checks by area**:

| Area | Commands |
|------|----------|
| Frontend | `pnpm --filter ./apps/frontend build` |
| BFF | `pnpm --filter ./apps/backend build && pnpm --filter ./apps/backend test` |
| Python | `cd apps/backend-python && python -m pytest` |
| RAG/evals | `cd apps/backend-python && python -m app.evaluation.run_agentic_rag_eval` |

### Stage 5 — Checkpoint: Close & Document

**Goal**: Mark tasks complete, record review findings, prepare for commit/PR.

| Tool | Type | When to use |
|------|------|-------------|
| `/stage-checkpoint` | Skill | Interactive: review together, decide what's done, prepare git |
| `stage-checkpoint-agent` | Agent | Delegate: agent updates all docs, runs verification, prepares commit messages |

**Deliverables**: Updated `tasks.md`, `README.md` status, `review.md`, `upload-notes.md`

**Example prompt**: "Checkpoint stage 06 — dark mode is implemented and verified."

### Stage 6 — Commit: Quality Gate

**Goal**: Final pre-commit check before pushing.

| Tool | Type | When to use |
|------|------|-------------|
| `/preflight` | Skill | Interactive: run checks, fix issues inline |
| `preflight-agent` | Agent | Delegate: agent runs full harness, reports verdict |

**Verdicts**: ✅ Ready | ⚠️ Fix and re-run | ❌ Blocked

## Choosing Skill vs Agent

| Factor | Use Skill | Use Agent |
|--------|-----------|-----------|
| **Complexity** | Cross-cutting, needs discussion | Self-contained, file-scoped |
| **Interaction** | Want to review and iterate inline | Fire-and-forget, review results later |
| **Parallelism** | Single workstream | Multiple independent workstreams |
| **Approval** | Needs user decisions (git, deps, architecture) | Safe to run autonomously |
| **Context** | Benefits from full conversation history | Works from AGENTS.md + task description |

## Typical Session Flow

### For a medium feature (recommended):

```
User: "Start stage 07 for adding a document checklist feature"
→ /stage-kickoff (interactive scoping, creates docs)

User: "Plan the implementation"
→ project-planner-agent (analyzes, creates plan + detailed tasks)

User: "Implement the Python backend changes"
→ backend-rag-agent (implements RAG tool for document lookup)

User: "Implement the frontend checklist UI"
→ frontend-ui-agent (implements React component + store)

User: "Verify everything"
→ verification-agent (runs all checks, reports)

User: "Checkpoint the stage"
→ /stage-checkpoint (updates docs, prepares commit)

User: "Run preflight and commit"
→ /preflight → git commit
```

### For a small fix:

```
User: "Fix the citation link color in chat bubbles"
→ /frontend-ui → implement → /preflight → commit
```

(Skip kickoff/plan/checkpoint for trivial changes.)

## Tool Inventory

### Agents (delegate via Agent tool)

| Agent | File | Stage |
|-------|------|-------|
| `stage-kickoff-agent` | `.claude/agents/stage-kickoff-agent.md` | Kickoff |
| `project-planner-agent` | `.claude/agents/project-planner-agent.md` | Plan |
| `backend-rag-agent` | `.claude/agents/backend-rag-agent.md` | Implement |
| `backend-bff-agent` | `.claude/agents/backend-bff-agent.md` | Implement |
| `frontend-ui-agent` | `.claude/agents/frontend-ui-agent.md` | Implement |
| `verification-agent` | `.claude/agents/verification-agent.md` | Verify |
| `stage-checkpoint-agent` | `.claude/agents/stage-checkpoint-agent.md` | Checkpoint |
| `preflight-agent` | `.claude/agents/preflight-agent.md` | Commit |
| `frontend-interview-agent` | `.claude/agents/frontend-interview-agent.md` | (special) |

### Skills (invoke via `/skill-name`)

| Skill | Directory | Stage |
|-------|-----------|-------|
| `/stage-kickoff` | `.claude/skills/stage-kickoff/` | Kickoff |
| `/ai-expert` | `.claude/skills/ai-expert/` | Implement |
| `/bff-expert` | `.claude/skills/bff-expert/` | Implement |
| `/frontend-ui` | `.claude/skills/frontend-ui/` | Implement |
| `/verification` | `.claude/skills/verification/` | Verify |
| `/stage-checkpoint` | `.claude/skills/stage-checkpoint/` | Checkpoint |
| `/preflight` | `.claude/skills/preflight/` | Commit |
| `/frontend-interview` | `.claude/skills/frontend-interview/` | (special) |
