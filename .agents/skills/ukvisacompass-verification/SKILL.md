---
name: ukvisacompass-verification
description: Use when verifying UKVisaCompass changes, choosing build/test/evaluation commands, writing task verification checklists, checking final readiness, or reporting residual risk after frontend, BFF, Python backend, RAG, documentation, or workspace changes.
---

# UKVisaCompass Verification

Use this skill to choose the right verification path before final reporting.

## Workflow

1. Identify touched areas.
2. Select the narrowest meaningful verification command.
3. Run verification when practical.
4. If verification fails, inspect the failure and fix when in scope.
5. If verification cannot run, report the reason and residual risk.

## Command Matrix

```powershell
# Frontend
pnpm --filter ./apps/frontend build

# NestJS BFF
pnpm --filter ./apps/backend build
pnpm --filter ./apps/backend test

# Python backend
cd apps/backend-python
python -m pytest

# RAG / Agentic RAG behavior
cd apps/backend-python
python -m app.evaluation.run_agentic_rag_eval

# Cross-workspace TypeScript
pnpm build
```

## Reporting

Final reports should state:

- what changed;
- what verification ran;
- whether it passed;
- warnings or residual risk.

## References

- `references/verification-checklist.md`

