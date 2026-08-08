---
name: preflight
description: Pre-commit quality harness. Runs lint, build, and tests for changed areas. Use before committing to catch issues early. Follows Implement → Verify → Review → Close → Retro.
---

# UKVisaCompass Preflight — Pre-Commit Quality Harness

Use this skill before every commit to run the quality gate. It identifies what
changed, runs the narrowest meaningful checks, and tells you whether you're
clear to commit.

## Flow: Implement → Verify → Review → Close → Retro

### Phase 1 — Scope (Identify)

Run these first to understand the surface area:

```bash
git status -sb
git diff --stat
git diff --stat --cached   # if staging is relevant
```

Map changed paths to the areas below. Skip areas with zero changes.

### Phase 2 — Verify (Lint → Build → Test)

Run checks only for touched areas. Run each step; if a step fails, report it
and continue to collect all failures before stopping.

#### `apps/frontend/**`

```bash
pnpm --filter ./apps/frontend lint
pnpm --filter ./apps/frontend build
```

#### `apps/backend/**` (NestJS BFF)

```bash
pnpm --filter ./apps/backend-bff lint
pnpm --filter ./apps/backend-bff build
pnpm --filter ./apps/backend-bff test
```

#### `apps/backend-python/**` (Python RAG)

```bash
cd apps/backend-python
ruff check .                          # lint
black --check .                       # format check
python -m pytest                      # unit tests
```

#### `packages/**` or root workspace files

```bash
pnpm build                            # cross-workspace TS
```

#### Docs or config only (`docs/**`, `.claude/**`, `*.md`)

No build required. Note it and skip to Phase 4.

### Phase 3 — Review (Analyze Failures)

For each failure:

- Read the error output and classify: lint violation, type error, test
  assertion, import/dependency issue.
- If a fix is obvious and scoped (e.g. unused import, formatting), offer to fix
  it inline before closing.
- If the fix requires design decisions, surface it to the user with the
  relevant file path and line number.

### Phase 4 — Close (Decision)

Report a clear verdict:

| Signal | Verdict |
|--------|---------|
| All checks pass | ✅ **Ready to commit** |
| Lint-only failures, auto-fixable | ⚠️ **Fix and re-run** (offer `--fix`) |
| Build or test failures | ❌ **Blocked** — must resolve before commit |

### Phase 5 — Retro (One-Liner)

Summarize in a single sentence what ran and the outcome. Example:

> Lint + build passed for frontend and BFF; 0 tests broken. Ready to commit.

> Frontend lint passed, BFF test `AuthService` failed — blocked.

## Delegated Agent Output

When invoked via the preflight agent, return:

- changed files summary (per area);
- commands run and exit codes;
- failure details with file:line references;
- verdict (ready / fix-then-commit / blocked);
- retro one-liner.

## References

- `../verification/SKILL.md` — full command matrix and verification philosophy
- `../verification/references/verification-checklist.md` — area-specific checks
- Root `CLAUDE.md` — project architecture boundaries