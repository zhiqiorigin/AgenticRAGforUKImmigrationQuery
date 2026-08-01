---
name: ukvisacompass-verification
description: Use as the UKVisaCompass verification and release-readiness expert when validating changes, choosing build/test/evaluation commands, writing task verification gates, checking final readiness, or reporting residual risk after frontend, BFF, Python backend, RAG, documentation, or cross-workspace changes.
---

# UKVisaCompass Verification Expert

Use this skill as the execution expert for verification. Choose the narrowest
meaningful checks, run them when practical, interpret failures, and report
residual risk clearly.

## Workflow

1. Identify touched areas.
2. Select the narrowest meaningful verification command.
3. Run verification when practical.
4. If verification fails, inspect the failure and fix when in scope.
5. If verification cannot run, record the blocker, the risk, and the command
   that should be run later.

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
python -m app.evaluation.run_agent_system_eval

# Cross-workspace TypeScript
pnpm build
```

## Reporting

Final reports should state:

- what changed;
- what verification ran;
- whether it passed;
- warnings or residual risk.

## Delegated Agent Output

When acting as a delegated verification expert, return:

- touched areas inferred;
- commands run and results;
- failure analysis if any;
- commands not run and why;
- residual risk and next verification gate.

## References

- `references/verification-checklist.md`
